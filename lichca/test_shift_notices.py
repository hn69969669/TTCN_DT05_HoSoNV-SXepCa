from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .leave_services import decide_leave_request, submit_leave_request
from .models import Assignment, Branch, Employee, EmployeeBranch, EmployeeNotification, ManagerBranch, Position, Shift, ShiftEvent
from .services import AssignmentRejected, adjust_published_shift, recheck_published_shifts, request_swap
from .shift_notices import record_shift_change
from .state_tokens import shift_adjustment_token


NOW = datetime(2026, 11, 23, 8, tzinfo=UTC)
START = NOW + timedelta(days=8)


class ShiftNoticeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.branch = Branch.objects.create(code="ALERT-1", name="Chi nhánh báo ca", federal_state="BE")
        outside = Branch.objects.create(code="ALERT-2", name="Chi nhánh khác", federal_state="BE")
        cls.position = Position.objects.create(code="ALERT-POS", name="Phục vụ")
        cls.manager = users.create_user("notice-manager")
        cls.outside_manager = users.create_user("notice-outsider")
        ManagerBranch.objects.create(user=cls.manager, branch=cls.branch, role=ManagerBranch.Role.MANAGER)
        ManagerBranch.objects.create(user=cls.outside_manager, branch=outside, role=ManagerBranch.Role.MANAGER)
        cls.employee_user = users.create_user("notice-employee")
        cls.partner_user = users.create_user("notice-partner")
        values = {"home_branch": cls.branch, "started_on": date(2020, 1, 1), "date_of_birth": date(1990, 1, 1)}
        cls.employee = Employee.objects.create(code="ALERT-NV1", display_name="Nhân viên nhận tin", user=cls.employee_user, **values)
        cls.partner = Employee.objects.create(code="ALERT-NV2", display_name="Đồng nghiệp khác", user=cls.partner_user, **values)
        for employee in (cls.employee, cls.partner):
            EmployeeBranch.objects.create(employee=employee, branch=cls.branch)
        cls.shift, cls.assignment = cls.create_published("ALERT-CA1", cls.employee, START)

    @classmethod
    def create_published(cls, code, employee, start):
        shift = Shift.objects.create(
            code=code, branch=cls.branch, position=cls.position, start_at=start, end_at=start + timedelta(hours=3),
            required_count=1, status=Shift.Status.PUBLISHED, published_by=cls.manager, published_at=NOW,
        )
        assignment = Assignment.objects.create(shift=shift, employee=employee, state=Assignment.State.ACTIVE)
        return shift, assignment

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)

    def notices(self):
        return EmployeeNotification.objects.filter(kind=EmployeeNotification.SHIFT_CHANGE)

    def cancel(self):
        return adjust_published_shift(
            self.manager, self.shift.code, action="cancel",
            expected_state=shift_adjustment_token(self.shift, [self.assignment], None),
            reason="Lý do vận hành nội bộ",
        )

    def test_future_cancellation_shows_on_home_and_needs_owner_post_ack(self):
        self.cancel()
        notice = self.notices().get()
        self.assertEqual(notice.employee, self.employee)
        self.assertEqual(notice.shift_event.kind, ShiftEvent.Kind.CANCELLED)
        self.assertEqual(notice.week_start, date(2026, 11, 30))
        self.assertNotIn("Lý do vận hành nội bộ", notice.message)

        home = reverse("lichca:home")
        inbox = reverse("lichca:my_shift_notices")
        ack = reverse("lichca:ack_shift_notice", args=[notice.pk])
        detail = reverse("lichca:shift_detail", args=[self.shift.pk])
        self.client.force_login(self.employee_user)
        content = self.client.get(home)
        self.assertContains(content, "Thay đổi ca chưa đọc")
        self.assertContains(content, "?tuan=2026-11-30")
        self.assertNotContains(content, "Lý do vận hành nội bộ")
        self.assertContains(self.client.get(inbox), self.shift.code)
        self.assertEqual(self.client.get(ack).status_code, 405)
        self.assertFalse(self.notices().get().is_read)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.employee_user)
        self.assertEqual(csrf.post(ack).status_code, 403)

        self.client.force_login(self.partner_user)
        self.assertNotContains(self.client.get(inbox), self.shift.code)
        self.assertEqual(self.client.post(ack).status_code, 404)
        self.client.force_login(self.outside_manager)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.client.force_login(self.manager)
        self.assertContains(self.client.get(detail), "Chưa đọc")

        self.client.force_login(self.employee_user)
        self.assertRedirects(self.client.post(ack), inbox)
        acknowledged = self.notices().get()
        self.assertTrue(acknowledged.is_read)
        self.assertEqual(acknowledged.read_at, NOW)
        with patch("django.utils.timezone.now", return_value=NOW + timedelta(minutes=1)):
            self.assertRedirects(self.client.post(ack), inbox)
        self.assertEqual(self.notices().get().read_at, NOW)
        self.assertNotContains(self.client.get(home), "Thay đổi ca chưa đọc")
        self.client.force_login(self.manager)
        self.assertContains(self.client.get(detail), "Đã đọc")

    def test_removal_and_block_each_link_one_event_and_scope_future_only(self):
        leave = submit_leave_request(self.employee_user, self.assignment.public_code, "Việc riêng")
        decide_leave_request(self.manager, leave.pk, "approve")
        removed = self.notices().get()
        self.assertEqual(removed.shift_event.kind, ShiftEvent.Kind.REMOVED)

        __, blocked_assignment = self.create_published("ALERT-BLOCK", self.partner, START + timedelta(days=1))
        self.partner.active = False
        self.partner.save(update_fields=["active"])
        recheck_published_shifts()
        recheck_published_shifts()
        blocked = self.notices().get(employee=self.partner)
        self.assertEqual(blocked.shift_event.kind, ShiftEvent.Kind.BLOCKED)
        self.assertEqual(blocked.shift_event.assignment, blocked_assignment)
        record_shift_change(blocked.shift_event, [self.partner.pk, self.partner.pk])
        self.assertEqual(self.notices().count(), 2)
        past = ShiftEvent.objects.create(
            shift=blocked_assignment.shift, kind=ShiftEvent.Kind.BLOCKED,
            assignment=blocked_assignment, occurred_at=blocked_assignment.shift.start_at,
        )
        record_shift_change(past, [self.partner.pk])
        self.assertEqual(self.notices().count(), 2)

    def test_cancel_and_event_roll_back_when_notice_write_fails(self):
        with patch("lichca.shift_notices.EmployeeNotification.objects.get_or_create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.cancel()
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.PUBLISHED)
        self.assertFalse(self.shift.events.exists())
        self.assertFalse(self.notices().exists())

    def test_recipient_unshares_and_cannot_receive_new_swap_but_retry_stays_duplicate(self):
        _, candidate = self.create_published("ALERT-OPTION", self.partner, START + timedelta(days=1))
        with self.assertRaises(AssignmentRejected) as exc:
            request_swap(self.employee_user, self.assignment.public_code, candidate.public_code)
        self.assertEqual(exc.exception.evaluation.issues[0].code, "SWAP_NOT_SHARED")
        candidate.swap_available = True
        candidate.save(update_fields=["swap_available"])
        request_swap(self.employee_user, self.assignment.public_code, candidate.public_code)
        candidate.swap_available = False
        candidate.save(update_fields=["swap_available"])
        with self.assertRaises(AssignmentRejected) as exc:
            request_swap(self.employee_user, self.assignment.public_code, candidate.public_code)
        self.assertEqual(exc.exception.evaluation.issues[0].code, "SWAP_DUPLICATE")
