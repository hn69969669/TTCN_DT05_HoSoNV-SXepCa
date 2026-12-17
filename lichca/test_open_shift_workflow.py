from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, EmployeeBranch, ManagerBranch, OpenShiftClaim, Position, ScheduleGate, Shift


NOW = datetime(2026, 12, 14, 9, tzinfo=UTC)


class OpenShiftWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        ScheduleGate.objects.get_or_create(id=1)
        cls.branch = Branch.objects.create(code="BR-CLAIM", name="Chi nhánh nhận ca", federal_state="BE")
        foreign_branch = Branch.objects.create(code="BR-FOREIGN", name="Chi nhánh khác", federal_state="BE")
        cls.manager = users.create_user("claim-manager")
        cls.foreign_manager = users.create_user("claim-foreign")
        ManagerBranch.objects.create(user=cls.manager, branch=cls.branch, role=ManagerBranch.Role.MANAGER)
        ManagerBranch.objects.create(user=cls.foreign_manager, branch=foreign_branch, role=ManagerBranch.Role.MANAGER)
        cls.who = users.create_user("claim-employee")
        cls.colleague = users.create_user("claim-colleague")
        cls.employee = Employee.objects.create(
            code="EV-CLAIM", display_name="Người được chọn", home_branch=cls.branch,
            started_on=date(2025, 1, 1), date_of_birth=date(1995, 1, 1), user=cls.who,
        )
        other = Employee.objects.create(
            code="EV-ELSE", display_name="Người xem lịch cùng cơ sở", home_branch=cls.branch,
            started_on=date(2025, 1, 1), user=cls.colleague,
        )
        EmployeeBranch.objects.bulk_create([
            EmployeeBranch(employee=cls.employee, branch=cls.branch),
            EmployeeBranch(employee=other, branch=cls.branch),
        ])
        position = Position.objects.create(code="POS-CLAIM", name="Phục vụ")
        start = NOW + timedelta(days=1)
        shift_values = dict(position=position, start_at=start, end_at=start + timedelta(hours=3),
                            required_count=1, status=Shift.Status.OPEN, published_at=NOW - timedelta(days=1))
        cls.shift = Shift.objects.create(code="CLAIM-OPEN", branch=cls.branch, published_by=cls.manager, **shift_values)
        cls.foreign_shift = Shift.objects.create(code="FOREIGN-OPEN", branch=foreign_branch, published_by=cls.foreign_manager, **shift_values)

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)
        self.apply_url = reverse("lichca:open_shifts")
        self.review_url = reverse("lichca:open_claims")
        self.calendar_url = reverse("lichca:timetable")
        self.personal_url = reverse("lichca:personal_schedule")

    def timetable(self):
        return self.client.get(self.calendar_url, {"chi_nhanh": self.branch.pk, "tuan": "2026-12-15"})

    def test_staff_claim_manager_select_publish_then_confirm_both_calendars(self):
        self.client.force_login(self.who)
        self.assertContains(self.client.get(self.personal_url), f'href="{self.apply_url}"')
        self.assertContains(self.client.get(self.apply_url), self.shift.code)
        self.assertNotContains(self.client.get(self.apply_url), self.foreign_shift.code)
        self.assertContains(self.timetable(), "Còn thiếu 1 người")
        self.assertRedirects(self.client.post(self.apply_url, {"shift": self.shift.pk}), self.apply_url)
        claim = OpenShiftClaim.objects.get(shift=self.shift, employee=self.employee)
        self.assertEqual(claim.status, "PENDING")
        self.assertContains(self.client.get(self.apply_url), "Đã đăng ký · Chờ quản lý")
        self.assertNotContains(self.client.get(self.apply_url), "Đăng ký nhận ca</button>")

        decision = {"claim": claim.pk, "action": "approve"}
        self.client.force_login(self.manager)
        queue = self.client.get(self.review_url)
        self.assertContains(queue, f'href="{self.review_url}"')
        self.assertContains(queue, self.employee.display_name)
        self.assertRedirects(self.client.post(self.review_url, decision), self.review_url)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "APPROVED")
        assignment = Assignment.objects.get(shift=self.shift, employee=self.employee)
        self.assertEqual(assignment.state, Assignment.State.PENDING)
        manager_calendar = self.timetable()
        self.assertContains(manager_calendar, f"{self.employee.display_name} · Chờ công bố")
        self.assertContains(manager_calendar, "Chờ công bố cập nhật")
        self.assertNotContains(manager_calendar, "Còn thiếu")

        self.client.force_login(self.who)
        my_calendar = self.timetable()
        self.assertContains(my_calendar, "Chờ công bố. Chưa nhận ca")
        self.assertNotContains(my_calendar, 'class="tt-item is-mine"')
        self.assertContains(self.client.get(self.personal_url), "Chờ công bố. Chưa nhận ca")
        self.assertContains(self.client.get(self.apply_url), "Đã được chọn · Chờ công bố cập nhật")
        self.client.force_login(self.colleague)
        colleague_calendar = self.timetable()
        self.assertNotContains(colleague_calendar, self.employee.display_name)
        self.assertNotContains(colleague_calendar, "Chờ công bố. Chưa nhận ca")

        self.client.force_login(self.manager)
        detail_url = reverse("lichca:shift_detail", args=[self.shift.pk])
        token = self.client.get(detail_url).context["adjustment_token"]
        publish_url = reverse("lichca:shift_publish", args=[self.shift.pk])
        self.assertRedirects(self.client.post(publish_url, {"expected_state": token}), detail_url)
        assignment.refresh_from_db()
        self.shift.refresh_from_db()
        self.assertEqual(assignment.state, Assignment.State.ACTIVE)
        self.assertEqual(self.shift.status, Shift.Status.PUBLISHED)

        self.client.force_login(self.who)
        self.assertContains(self.timetable(), 'class="tt-item is-mine"')
        self.assertContains(self.timetable(), self.employee.display_name)
        self.assertNotContains(self.timetable(), "Chờ công bố. Chưa nhận ca")
        self.assertContains(self.client.get(self.personal_url), self.shift.code)
        self.assertContains(self.client.get(self.apply_url), "Xem lịch đã công bố")

    def test_role_scope_and_csrf_for_open_shift_routes(self):
        self.assertEqual(self.client.get(self.apply_url).status_code, 302)
        self.client.force_login(self.who)
        self.assertEqual(self.client.get(self.review_url).status_code, 403)
        self.assertEqual(self.client.post(self.apply_url, {"shift": self.foreign_shift.pk}).status_code, 403)
        self.assertFalse(OpenShiftClaim.objects.exists())
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.who)
        self.assertEqual(csrf_client.post(self.apply_url, {"shift": self.shift.pk}).status_code, 403)

        self.client.post(self.apply_url, {"shift": self.shift.pk})
        claim = OpenShiftClaim.objects.get()
        post_data = {"claim": claim.pk, "action": "reject", "reason": "Đã tìm được người khác"}
        self.client.force_login(self.foreign_manager)
        self.assertNotContains(self.client.get(self.review_url), self.shift.code)
        self.assertEqual(self.client.post(self.review_url, post_data).status_code, 404)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(self.apply_url).status_code, 403)
        self.assertRedirects(self.client.post(self.review_url, {**post_data, "reason": ""}), self.review_url)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "PENDING")
        self.assertRedirects(self.client.post(self.review_url, post_data), self.review_url)
        claim.refresh_from_db()
        self.assertEqual(claim.status, "REJECTED")
        self.assertEqual(claim.reason, post_data["reason"])
