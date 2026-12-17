from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from .availability_services import save_weekly_availability
from .leave_services import decide_leave_request, submit_leave_request
from .models import Assignment, Branch, Employee, EmployeeBranch, LeaveRequest, ManagerBranch, Position, ScheduleGate, Shift, ShiftEvent, SwapRequest
from .services import AssignmentRejected, assign_employee, create_shift, decide_swap, publish_shift, request_swap, respond_swap, share_assignment


class LeaveIntegrityTests(TestCase):
    def setUp(self):
        self.now = datetime(2030, 1, 7, 8, tzinfo=ZoneInfo("Europe/Berlin"))
        clock = patch("django.utils.timezone.now", return_value=self.now)
        clock.start()
        self.addCleanup(clock.stop)
        ScheduleGate.objects.get_or_create(id=1)

        branch = Branch.objects.create(code="B1", name="Chi nhánh 1", federal_state="BE")
        position = Position.objects.create(code="P1", name="Phục vụ")
        users = get_user_model().objects
        self.manager = users.create_user(username="manager")
        ManagerBranch.objects.create(user=self.manager, branch=branch, role=ManagerBranch.Role.MANAGER)

        def assign(code, day):
            employee = Employee.objects.create(
                user=users.create_user(username=code),
                code=code,
                display_name=code,
                home_branch=branch,
                started_on=self.now.date() - timedelta(days=365),
                date_of_birth=self.now.date() - timedelta(days=365 * 25),
            )
            EmployeeBranch.objects.create(employee=employee, branch=branch)
            save_weekly_availability(employee.user, self.now.date(), ())
            start = self.now.replace(day=day, hour=11)
            shift = create_shift(
                self.manager,
                code=f"CA-{code}",
                branch=branch,
                position=position,
                start_at=start,
                end_at=start + timedelta(hours=4),
                required_count=1,
            )
            assignment, _ = assign_employee(self.manager, shift.code, employee.code)
            publish_shift(self.manager, shift.code)
            return assignment, employee

        self.a, self.alice = assign("NV-A", 7)
        self.b, self.bob = assign("NV-B", 8)
        self.c, self.cara = assign("NV-C", 9)

    def _consented_swap(self):
        share_assignment(self.bob.user, self.b.public_code, available=True)
        swap = request_swap(self.alice.user, self.a.public_code, self.b.public_code)
        return respond_swap(self.bob.user, swap.pk, accept=True)

    def _assert_assignment(self, assignment, employee, state, shift_status):
        assignment.refresh_from_db()
        self.assertEqual(assignment.employee_id, employee.pk)
        self.assertEqual(assignment.state, state)
        self.assertEqual(assignment.shift.status, shift_status)

    def test_swap_first_cancels_only_involved_leaves_and_blocks_old_approval(self):
        first = submit_leave_request(self.alice.user, self.a.public_code, "Việc riêng A")
        second = submit_leave_request(self.bob.user, self.b.public_code, "Việc riêng B")
        unaffected = submit_leave_request(self.cara.user, self.c.public_code, "Việc riêng C")
        swap = self._consented_swap()

        self.assertEqual(decide_swap(self.manager, swap.pk, approve=True).status, SwapRequest.Status.APPROVED)
        for leave, employee in ((first, self.alice), (second, self.bob)):
            leave.refresh_from_db()
            self.assertEqual(leave.employee_id, employee.pk)
            self.assertEqual(leave.status, LeaveRequest.Status.CANCELLED)
            self.assertEqual(leave.decided_by_id, self.manager.pk)
            self.assertEqual(leave.decided_at, self.now)
            self.assertIn("đổi người", leave.decision_reason)
            with self.assertRaises(ValidationError):
                decide_leave_request(self.manager, leave.pk, "approve")
        unaffected.refresh_from_db()
        self.assertEqual(unaffected.status, LeaveRequest.Status.PENDING)

        self._assert_assignment(self.a, self.bob, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)
        self._assert_assignment(self.b, self.alice, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)
        self.assertFalse(ShiftEvent.objects.filter(kind=ShiftEvent.Kind.REMOVED).exists())
        new_leave = submit_leave_request(self.bob.user, self.a.public_code, "Xin nghỉ ca mới")
        decide_swap(self.manager, swap.pk, approve=True)
        new_leave.refresh_from_db()
        self.assertEqual(new_leave.status, LeaveRequest.Status.PENDING)

    def test_leave_first_closes_pending_and_waiting_swaps_without_moving_partner(self):
        leave = submit_leave_request(self.alice.user, self.a.public_code, "Không chia sẻ lý do")
        swap = self._consented_swap()
        share_assignment(self.cara.user, self.c.public_code, available=True)
        waiting = request_swap(self.alice.user, self.a.public_code, self.c.public_code)

        decide_leave_request(self.manager, leave.pk, "approve")

        # A manager with an old page open must not resurrect the exchange.
        self.assertEqual(decide_swap(self.manager, swap.pk, approve=True).status, SwapRequest.Status.REJECTED)
        self.assertEqual(respond_swap(self.cara.user, waiting.pk, accept=True).status, SwapRequest.Status.REJECTED)
        self._assert_assignment(self.a, self.alice, Assignment.State.REMOVED, Shift.Status.OPEN)
        self._assert_assignment(self.b, self.bob, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)
        self._assert_assignment(self.c, self.cara, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)
        for request in (swap, waiting):
            request.refresh_from_db()
            self.assertEqual(request.decided_by_id, self.manager.pk)
            self.assertEqual(request.decided_at, self.now)
            self.assertNotIn(leave.reason, request.reason)

    def test_old_pending_leave_with_different_current_assignee_is_not_approved(self):
        leave = submit_leave_request(self.alice.user, self.a.public_code, "Việc riêng")
        Assignment.objects.filter(pk=self.a.pk).update(employee=self.bob)

        with self.assertRaisesMessage(ValidationError, "Phân công đã thay đổi"):
            decide_leave_request(self.manager, leave.pk, "approve")
        self._assert_assignment(self.a, self.bob, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)
        leave.refresh_from_db()
        self.assertEqual(leave.status, LeaveRequest.Status.PENDING)

    def test_non_active_assignment_or_cancelled_shift_is_not_removed_or_reopened(self):
        leave = submit_leave_request(self.alice.user, self.a.public_code, "Việc riêng")
        for state, shift_status in (
            (Assignment.State.ACTION_REQUIRED, Shift.Status.PUBLISHED),
            (Assignment.State.PENDING, Shift.Status.OPEN),
            (Assignment.State.REMOVED, Shift.Status.OPEN),
            (Assignment.State.ACTIVE, Shift.Status.CANCELLED),
        ):
            with self.subTest(state=state, shift_status=shift_status):
                removed_at = self.now if state == Assignment.State.REMOVED else None
                Assignment.objects.filter(pk=self.a.pk).update(state=state, removed_at=removed_at)
                Shift.objects.filter(pk=self.a.shift_id).update(status=shift_status)

                with self.assertRaisesMessage(ValidationError, "Phân công đã thay đổi"):
                    decide_leave_request(self.manager, leave.pk, "approve")
                self._assert_assignment(self.a, self.alice, state, shift_status)
                self.assertFalse(ShiftEvent.objects.filter(kind=ShiftEvent.Kind.REMOVED).exists())
                leave.refresh_from_db()
                self.assertEqual(leave.status, LeaveRequest.Status.PENDING)

    def test_failed_swap_does_not_cancel_leave(self):
        leave = submit_leave_request(self.alice.user, self.a.public_code, "Việc riêng")
        swap = self._consented_swap()
        Assignment.objects.filter(pk=self.b.pk).update(state=Assignment.State.ACTION_REQUIRED)
        with self.assertRaises(AssignmentRejected):
            decide_swap(self.manager, swap.pk, approve=True)
        leave.refresh_from_db()
        self.assertEqual(leave.status, LeaveRequest.Status.PENDING)

    def test_swap_write_failure_rolls_back_pending_leave_cancellation(self):
        leave = submit_leave_request(self.alice.user, self.a.public_code, "Việc riêng")
        swap = self._consented_swap()
        original_save = Assignment.save

        def fail_second_assignment(assignment, *args, **kwargs):
            if assignment.pk == self.b.pk:
                raise RuntimeError("Lỗi giả lập ghi phân công thứ hai")
            return original_save(assignment, *args, **kwargs)

        with patch.object(Assignment, "save", fail_second_assignment):
            with self.assertRaisesMessage(RuntimeError, "Lỗi giả lập"):
                decide_swap(self.manager, swap.pk, approve=True)

        leave.refresh_from_db()
        swap.refresh_from_db()
        self.assertEqual(leave.status, LeaveRequest.Status.PENDING)
        self.assertEqual(swap.status, SwapRequest.Status.PENDING)
        self._assert_assignment(self.a, self.alice, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)
        self._assert_assignment(self.b, self.bob, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)

    def test_long_private_reason_stays_on_leave_not_shift_event(self):
        reason = "a" * 500
        leave = submit_leave_request(self.alice.user, self.a.public_code, reason)

        with self.assertRaisesMessage(ValidationError, "không được quá 500"):
            decide_leave_request(self.manager, leave.pk, "approve", reason + "b")
        self._assert_assignment(self.a, self.alice, Assignment.State.ACTIVE, Shift.Status.PUBLISHED)
        result = decide_leave_request(self.manager, leave.pk, "approve")

        self.assertEqual(result.status, LeaveRequest.Status.APPROVED)
        self.assertEqual(result.reason, reason)
        event = ShiftEvent.objects.get(assignment=self.a, kind=ShiftEvent.Kind.REMOVED)
        self.assertEqual(event.reason, "Duyệt đơn nghỉ ca.")
