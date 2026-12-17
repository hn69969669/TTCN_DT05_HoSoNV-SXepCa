"""Synthetic integration check for the coverage → roster → staff receipt workflow."""

from datetime import UTC, date, datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import (
    Assignment, Branch, Employee, EmployeeBranch, EmployeeNotification, LeaveRequest,
    ManagerBranch, Position, ScheduleGate, Shift, ShiftEvent, StaffingFloor,
)
from .services import set_planned_breaks


PILOT_DAY = date(2027, 2, 1)
BERLIN = ZoneInfo("Europe/Berlin")


def local(hour, minute=0):
    return datetime(2027, 2, 1, hour, minute, tzinfo=BERLIN)


class RestaurantPilotFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(pk=1)
        users = get_user_model().objects
        cls.branch = Branch.objects.create(code="PILOT", name="Nhà hàng thử nghiệm", federal_state="BE")
        other_branch = Branch.objects.create(code="PILOT-OUT", name="Chi nhánh khác", federal_state="BE")
        cls.position = Position.objects.create(code="PILOT-POS", name="Bếp thử nghiệm")
        cls.manager = users.create_user("pilot-manager")
        cls.outside_manager = users.create_user("pilot-outside-manager")
        ManagerBranch.objects.create(user=cls.manager, branch=cls.branch, role=ManagerBranch.Role.MANAGER)
        ManagerBranch.objects.create(
            user=cls.outside_manager, branch=other_branch, role=ManagerBranch.Role.MANAGER,
        )

        cls.workers = []
        for i in range(4):
            user = users.create_user(f"pilot-worker-{i}")
            employee = Employee.objects.create(
                user=user, home_branch=cls.branch, code=f"PILOT-W{i}",
                display_name=f"Nhân viên thử nghiệm {i}", started_on=date(2025, 1, 1),
                date_of_birth=date(1990, 1, 1),
            )
            EmployeeBranch.objects.create(employee=employee, branch=cls.branch)
            cls.workers.append(employee)

        cls.main = Shift(
            branch=cls.branch, position=cls.position, code="PILOT-MAIN",
            start_at=local(9), end_at=local(15), required_count=2,
        )
        set_planned_breaks(cls.main, [(local(12), local(12, 30))])
        cls.main.save()
        cls.relief = Shift.objects.create(
            branch=cls.branch, position=cls.position, code="PILOT-RELIEF",
            start_at=local(12), end_at=local(12, 30), required_count=1,
        )

    def signed_client(self, user):
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        self.assertEqual(client.get(reverse("lichca:home")).status_code, 200)
        self.assertIn("csrftoken", client.cookies)
        return client

    def post(self, client, url, **data):
        return client.post(url, {"csrfmiddlewaretoken": client.cookies["csrftoken"].value, **data})

    def shift_url(self, name, shift):
        return reverse(f"lichca:{name}", args=[shift.pk])

    def assign(self, client, shift, worker, *, state):
        response = self.post(client, self.shift_url("shift_assign", shift), employee=worker.code)
        self.assertEqual(response.status_code, 302)
        assignment = Assignment.objects.get(shift=shift, employee=worker, removed_at__isnull=True)
        self.assertEqual(assignment.state, state)
        return assignment

    def publish(self, manager, shift, *, token_key):
        review = manager.get(self.shift_url("shift_detail", shift))
        self.assertEqual(review.status_code, 200)
        token = review.context[token_key]
        self.assertTrue(token)
        return self.post(manager, self.shift_url("shift_publish", shift), expected_state=token)

    def staffing_response(self, manager):
        return manager.get(reverse("lichca:staffing_dashboard"), {
            "chi_nhanh": self.branch.pk, "tu": PILOT_DAY.isoformat(), "den": PILOT_DAY.isoformat(),
        })

    def staffing_gaps(self, manager):
        response = self.staffing_response(manager)
        self.assertEqual(response.status_code, 200)
        return [
            (gap.start_at, gap.end_at, gap.on_duty, gap.minimum, gap.missing)
            for gap in response.context["report"].gaps
        ]

    def notices(self, employee):
        return EmployeeNotification.objects.filter(
            employee=employee, kind=EmployeeNotification.SHIFT_CHANGE,
            shift_event__shift=self.relief,
        )

    @patch("django.utils.timezone.now", return_value=local(8).astimezone(UTC))
    def test_leave_creates_only_the_break_gap_and_republish_notifies_the_replacement(self, _now):
        manager = self.signed_client(self.manager)
        outsider = self.signed_client(self.outside_manager)
        first, second, relief_worker, replacement = self.workers
        relief_client = self.signed_client(relief_worker.user)
        replacement_client = self.signed_client(replacement.user)

        floor_url = self.shift_url("shift_staffing_floor", self.main)
        self.assertEqual(self.post(manager, floor_url, minimum_on_duty=1).status_code, 302)
        self.assertEqual(
            StaffingFloor.objects.get(branch=self.branch, position=self.position).minimum_on_duty, 1,
        )
        self.assign(manager, self.main, first, state=Assignment.State.ACTIVE)
        self.assign(manager, self.main, second, state=Assignment.State.ACTIVE)
        old_cover = self.assign(manager, self.relief, relief_worker, state=Assignment.State.ACTIVE)
        blocked = self.publish(manager, self.main, token_key="publication_token")
        self.assertEqual(blocked.status_code, 200)
        self.assertEqual([issue.code for issue in blocked.context["publication_issues"]], ["STAFFING_COVERAGE_GAP"])
        self.assertFalse(self.main.events.filter(kind=ShiftEvent.Kind.PUBLISHED).exists())
        self.assertEqual(self.publish(manager, self.relief, token_key="publication_token").status_code, 302)
        self.assertEqual(self.publish(manager, self.main, token_key="publication_token").status_code, 302)
        self.assertEqual(self.staffing_gaps(manager), [])
        self.assertIn(self.staffing_response(outsider).status_code, (403, 404))

        submit = reverse("lichca:leave_submit", args=[old_cover.public_code])
        self.assertRedirects(self.post(relief_client, submit, reason="Việc riêng"), reverse("lichca:my_leaves"))
        leave = LeaveRequest.objects.get(assignment=old_cover, employee=relief_worker)
        decide = reverse("lichca:leave_decide", args=[leave.pk])
        self.assertIn(self.post(outsider, decide, decision="approve").status_code, (403, 404))
        leave.refresh_from_db()
        self.assertEqual(leave.status, LeaveRequest.Status.PENDING)
        self.assertRedirects(self.post(manager, decide, decision="approve"), reverse("lichca:manage_leaves"))
        leave.refresh_from_db()
        self.relief.refresh_from_db()
        old_cover.refresh_from_db()
        self.assertEqual(leave.status, LeaveRequest.Status.APPROVED)
        self.assertEqual(old_cover.state, Assignment.State.REMOVED)
        self.assertEqual(self.relief.status, Shift.Status.OPEN)

        expected_gap = [(local(12).astimezone(UTC), local(12, 30).astimezone(UTC), 0, 1, 1)]
        self.assertEqual(self.staffing_gaps(manager), expected_gap)
        list_url = reverse("lichca:shift_list")
        self.assertContains(self.staffing_response(manager),
                            f'{list_url}?chi_nhanh=PILOT&amp;tuan=2027-02-01&amp;view=list')
        week = manager.get(list_url, {"chi_nhanh": self.branch.code, "tuan": PILOT_DAY.isoformat(), "view": "list"})
        self.assertTrue(week.context["form"].is_valid())
        self.assertIn(self.main.pk, [shift.pk for shift in week.context["shifts"]])
        removal = self.notices(relief_worker).get(shift_event__kind=ShiftEvent.Kind.REMOVED)
        self.assertFalse(removal.is_read)
        queue_url = reverse("lichca:managed_shift_notice_queue")
        queue_args = {"chi_nhanh": self.branch.pk}
        queue = manager.get(queue_url, queue_args)
        self.assertEqual(queue.status_code, 200)
        self.assertIn(removal.pk, [row.pk for row in queue.context["other_page"]])
        self.assertIn(outsider.get(queue_url, queue_args).status_code, (403, 404))

        pending = self.assign(manager, self.relief, replacement, state=Assignment.State.PENDING)
        self.assertEqual(self.staffing_gaps(manager), expected_gap)
        self.assertFalse(self.notices(replacement).exists())
        queue = manager.get(queue_url, queue_args)
        self.assertNotIn(replacement.pk, [row.employee_id for row in queue.context["replacement_page"]])

        self.assertEqual(self.publish(manager, self.relief, token_key="adjustment_token").status_code, 302)
        self.relief.refresh_from_db()
        pending.refresh_from_db()
        self.assertEqual(self.relief.status, Shift.Status.PUBLISHED)
        self.assertEqual(pending.state, Assignment.State.ACTIVE)
        self.assertEqual(self.staffing_gaps(manager), [])
        notice = self.notices(replacement).get(shift_event__kind=ShiftEvent.Kind.ASSIGNED)
        self.assertEqual(notice.shift_event.assignment_id, pending.pk)
        self.assertFalse(notice.is_read)
        queue = manager.get(queue_url, queue_args)
        self.assertIn(notice.pk, [row.pk for row in queue.context["replacement_page"]])

        inbox = reverse("lichca:my_shift_notices")
        endpoint = reverse("lichca:ack_shift_notice", args=[notice.pk])
        self.assertContains(replacement_client.get(inbox), self.relief.code)
        self.assertEqual(replacement_client.get(endpoint).status_code, 405)
        self.assertEqual(self.post(relief_client, endpoint).status_code, 404)
        notice.refresh_from_db()
        self.assertFalse(notice.is_read)
        self.assertRedirects(self.post(replacement_client, endpoint), inbox)
        notice.refresh_from_db()
        removal.refresh_from_db()
        self.assertTrue(notice.is_read)
        self.assertEqual(notice.read_at, local(8).astimezone(UTC))
        self.assertFalse(removal.is_read, "Reading the replacement's notice must not read the former worker's.")
        queue = manager.get(queue_url, queue_args)
        self.assertNotIn(notice.pk, [row.pk for row in queue.context["replacement_page"]])
