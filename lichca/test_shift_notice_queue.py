from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, EmployeeBranch, EmployeeNotification, ManagerBranch, Position, ScheduleGate, Shift, ShiftEvent
from .shift_notices import managed_unread_shift_changes, record_shift_change


NOW = datetime(2030, 1, 7, 8, tzinfo=UTC)


class ShiftNoticeQueueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(pk=1)
        cls.branch = Branch.objects.create(code="QUEUE-A", name="Chi nhánh A", federal_state="BE")
        cls.outside = Branch.objects.create(code="QUEUE-B", name="Chi nhánh B", federal_state="BE")
        cls.position = Position.objects.create(code="QUEUE-POS", name="Phục vụ")
        users = get_user_model().objects
        cls.manager = users.create_user("queue-manager")
        cls.outside_manager = users.create_user("queue-other-manager")
        ManagerBranch.objects.create(user=cls.manager, branch=cls.branch, role=ManagerBranch.Role.MANAGER)
        ManagerBranch.objects.create(user=cls.outside_manager, branch=cls.outside, role=ManagerBranch.Role.MANAGER)
        cls.original = cls.employee("ORIGINAL")
        cls.replacement = cls.employee("REPLACEMENT")

    @classmethod
    def employee(cls, code):
        worker = Employee.objects.create(
            code=code, display_name=code, home_branch=cls.branch, date_of_birth=date(1990, 1, 1),
            started_on=date(2020, 1, 1), user=get_user_model().objects.create_user(f"queue-{code.lower()}"),
        )
        EmployeeBranch.objects.create(employee=worker, branch=cls.branch)
        return worker

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)
        self.queue = reverse("lichca:managed_shift_notice_queue")

    def shift(self, code, *, when=NOW + timedelta(hours=2), branch=None, status=Shift.Status.PUBLISHED):
        return Shift.objects.create(
            code=code, branch=branch or self.branch, position=self.position, start_at=when,
            end_at=when + timedelta(hours=3), status=status, required_count=1,
            published_at=NOW - timedelta(hours=1), published_by=self.manager,
        )

    def notice(self, shift, employee, kind, *, assignment=None, when=NOW - timedelta(hours=1)):
        action = ShiftEvent.objects.create(shift=shift, assignment=assignment, kind=kind, occurred_at=when)
        record_shift_change(action, [employee.pk])
        return EmployeeNotification.objects.get(employee=employee, shift_event=action)

    def prepare_replacement(self):
        shift = self.shift("QUEUE-REOPEN")
        slot = Assignment.objects.create(shift=shift, employee=self.original, state=Assignment.State.ACTIVE)
        self.client.force_login(self.original.user)
        self.assertEqual(self.client.post(
            reverse("lichca:leave_submit", args=[slot.public_code]), {"reason": "Nội dung riêng tư"},
        ).status_code, 302)
        leave = slot.leave_requests.get()
        self.client.force_login(self.manager)
        self.assertEqual(self.client.post(
            reverse("lichca:leave_decide", args=[leave.pk]), {"decision": "approve"},
        ).status_code, 302)
        self.assertEqual(self.client.post(
            reverse("lichca:shift_assign", args=[shift.pk]), {"employee": self.replacement.code},
        ).status_code, 302)
        pending = Assignment.objects.get(shift=shift, state=Assignment.State.PENDING)
        self.assertEqual(pending.employee_id, self.replacement.pk)
        token = self.client.get(reverse("lichca:shift_detail", args=[shift.pk])).context["adjustment_token"]
        return shift, pending, token

    def test_republish_emits_one_receipt_and_ack_does_not_clear_other_employee(self):
        shift, pending, token = self.prepare_replacement()
        removed = EmployeeNotification.objects.get(employee=self.original, shift_event__kind=ShiftEvent.Kind.REMOVED)
        self.assertFalse(EmployeeNotification.objects.filter(employee=self.replacement).exists())
        page = self.client.get(self.queue)
        self.assertEqual(list(page.context["replacement_page"]), [])
        self.assertEqual(list(page.context["other_page"]), [removed])
        self.assertNotContains(page, "Nội dung riêng tư")
        publish = reverse("lichca:shift_publish", args=[shift.pk])
        for _ in range(2):
            self.assertEqual(self.client.post(publish, {"expected_state": token}).status_code, 302)

        receipt = EmployeeNotification.objects.get(employee=self.replacement, shift_event__kind=ShiftEvent.Kind.ASSIGNED)
        self.assertEqual(receipt.shift_event.assignment_id, pending.pk)
        self.assertFalse(receipt.is_read)
        pending.refresh_from_db()
        self.assertEqual(pending.state, Assignment.State.ACTIVE)
        page = self.client.get(self.queue)
        self.assertEqual(list(page.context["replacement_page"]), [receipt])
        self.assertEqual(list(page.context["other_page"]), [removed])
        self.assertContains(page, "Đã công bố người thay")
        self.assertContains(page, "Đã gỡ phân công")
        self.assertNotContains(page, "Nội dung riêng tư")

        self.client.force_login(self.original.user)
        self.assertEqual(self.client.post(reverse("lichca:ack_shift_notice", args=[receipt.pk])).status_code, 404)
        self.assertEqual(self.client.get(self.queue).status_code, 403)
        self.client.force_login(self.replacement.user)
        self.assertContains(self.client.get(reverse("lichca:my_shift_notices")), shift.code)
        self.assertEqual(self.client.post(reverse("lichca:ack_shift_notice", args=[receipt.pk])).status_code, 302)
        self.client.force_login(self.manager)
        page = self.client.get(self.queue)
        self.assertEqual(list(page.context["replacement_page"]), [])
        self.assertEqual(list(page.context["other_page"]), [removed])
        removed.refresh_from_db()
        self.assertFalse(removed.is_read)

    def test_queue_checks_horizon_branch_and_current_change(self):
        exact = self.shift("QUEUE-24H", when=NOW + timedelta(hours=24), status=Shift.Status.CANCELLED)
        at_start = self.shift("QUEUE-START", when=NOW, status=Shift.Status.CANCELLED)
        later = self.shift("QUEUE-LATER", when=NOW + timedelta(hours=24, seconds=1), status=Shift.Status.CANCELLED)
        outside = self.shift("QUEUE-OUT", branch=self.outside, status=Shift.Status.CANCELLED)
        eligible = self.notice(exact, self.original, ShiftEvent.Kind.CANCELLED)
        self.notice(at_start, self.original, ShiftEvent.Kind.CANCELLED)
        self.notice(later, self.original, ShiftEvent.Kind.CANCELLED)
        self.notice(outside, self.original, ShiftEvent.Kind.CANCELLED)
        self.client.force_login(self.manager)
        page = self.client.get(self.queue, {"chi_nhanh": self.branch.pk})
        self.assertEqual(list(page.context["other_page"]), [eligible])
        self.assertEqual(self.client.get(self.queue, {"chi_nhanh": self.outside.pk}).status_code, 404)
        self.assertEqual(self.client.post(self.queue).status_code, 405)
        eligible.refresh_from_db()
        self.assertFalse(eligible.is_read)

        self.client.force_login(self.outside_manager)
        page = self.client.get(self.queue)
        self.assertContains(page, "QUEUE-OUT")
        self.assertNotContains(page, "QUEUE-24H")

    def test_restored_block_and_removed_then_reassigned_are_not_stale_followups(self):
        shift = self.shift("QUEUE-STALE")
        assignment = Assignment.objects.create(shift=shift, employee=self.original, state=Assignment.State.ACTION_REQUIRED)
        block = self.notice(shift, self.original, ShiftEvent.Kind.BLOCKED, assignment=assignment)
        self.assertEqual(list(managed_unread_shift_changes(self.manager)), [block])

        ShiftEvent.objects.create(shift=shift, assignment=assignment, kind=ShiftEvent.Kind.RESTORED, occurred_at=NOW)
        self.assertFalse(managed_unread_shift_changes(self.manager).exists())
        later_block = self.notice(shift, self.original, ShiftEvent.Kind.BLOCKED, assignment=assignment, when=NOW)
        self.assertEqual(list(managed_unread_shift_changes(self.manager)), [later_block])
        assignment.state = Assignment.State.ACTIVE
        assignment.save(update_fields=["state"])
        self.assertFalse(managed_unread_shift_changes(self.manager).exists())

        assignment.state, assignment.removed_at = Assignment.State.REMOVED, NOW
        assignment.save(update_fields=["state", "removed_at"])
        removed = self.notice(shift, self.original, ShiftEvent.Kind.REMOVED, assignment=assignment)
        self.assertEqual(list(managed_unread_shift_changes(self.manager)), [removed])
        Assignment.objects.create(shift=shift, employee=self.original, state=Assignment.State.ACTIVE)
        self.assertFalse(managed_unread_shift_changes(self.manager).exists())

    def test_notice_write_failure_rolls_back_republication(self):
        shift, pending, token = self.prepare_replacement()
        with patch("lichca.shift_notices.EmployeeNotification.objects.get_or_create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(reverse("lichca:shift_publish", args=[shift.pk]), {"expected_state": token})
        shift.refresh_from_db()
        pending.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.OPEN)
        self.assertEqual(pending.state, Assignment.State.PENDING)
        self.assertFalse(shift.events.filter(kind__in=[ShiftEvent.Kind.ASSIGNED, ShiftEvent.Kind.REPUBLISHED]).exists())
        self.assertFalse(EmployeeNotification.objects.filter(employee=self.replacement).exists())
