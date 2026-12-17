from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .availability_services import (
    copy_branch_previous_week_availability,
    copy_previous_week_availability,
    save_weekly_availability,
    slots_for_work_intervals,
)
from .models import (
    Assignment, Branch, Employee, EmployeeAvailability, EmployeeBranch, ManagerBranch, Position, ScheduleGate, Shift, ShiftEvent,
)
from .services import AssignmentRejected, assign_employee, evaluate_assignment, publish_shift, set_planned_breaks


BERLIN = ZoneInfo("Europe/Berlin")
LOT = EmployeeAvailability.Slot
MONDAY = date(2027, 2, 1)
SUNDAY = MONDAY + timedelta(days=6)


def berlin(day, hour, minute=0, *, fold=0):
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=BERLIN, fold=fold)


def availability_issue_codes(employee, shift):
    return {issue.code for issue in evaluate_assignment(employee, shift).issues
            if issue.code.startswith("AVAILABILITY_")}


class BerlinSlotTests(SimpleTestCase):
    def test_spring_forward_ends_exactly_at_morning(self):
        day = date(2027, 3, 28)
        start, end = berlin(day, 1, 30), berlin(day, 5)
        self.assertEqual(end.astimezone(UTC) - start.astimezone(UTC), timedelta(hours=2, minutes=30))
        self.assertEqual(slots_for_work_intervals([(start, end)]), ((day, LOT.EVENING),))

    def test_fall_back_counts_both_repeated_hours_as_same_slot(self):
        day = date(2027, 10, 31)
        start, end = berlin(day, 2, 30, fold=0), berlin(day, 2, 30, fold=1)
        self.assertEqual(end.astimezone(UTC) - start.astimezone(UTC), timedelta(hours=1))
        self.assertEqual(slots_for_work_intervals([(start, end)]), ((day, LOT.EVENING),))


class AvailabilityIntervalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(id=1)
        cls.branch = Branch.objects.create(code="AV", name="Chi nhánh thử", federal_state="BE")
        cls.position = Position.objects.create(code="AV", name="Phục vụ")
        users = get_user_model().objects
        cls.manager = users.create_user(username="av_manager")
        cls.worker = users.create_user(username="av_employee")
        cls.employee = Employee.objects.create(
            code="AV-01", display_name="Nhân viên thử", home_branch=cls.branch,
            user=cls.worker, started_on=date(2026, 1, 1), date_of_birth=date(1995, 5, 10),
        )
        EmployeeBranch.objects.create(employee=cls.employee, branch=cls.branch)
        ManagerBranch.objects.create(user=cls.manager, branch=cls.branch, role=ManagerBranch.Role.MANAGER)

    def shift(self, code, start, end):
        return Shift.objects.create(
            code=code, branch=self.branch, position=self.position,
            start_at=start, end_at=end, required_count=1,
        )

    def test_work_across_noon_checks_both_but_exact_boundary_does_not(self):
        save_weekly_availability(self.worker, MONDAY, {(MONDAY, LOT.AFTERNOON)})
        ending_at_noon = self.shift("AV-1", berlin(MONDAY, 11), berlin(MONDAY, 12))
        crossing_noon = self.shift("AV-2", berlin(MONDAY, 11), berlin(MONDAY, 15))
        self.assertEqual(availability_issue_codes(self.employee, ending_at_noon), set())
        self.assertEqual(availability_issue_codes(self.employee, crossing_noon), {"AVAILABILITY_UNAVAILABLE"})
        with self.assertRaises(AssignmentRejected):
            assign_employee(self.manager, crossing_noon.code, self.employee.code)
        self.assertFalse(crossing_noon.assignment_set.exists())

    def test_busy_slot_containing_only_internal_break_does_not_block(self):
        save_weekly_availability(self.worker, MONDAY, {(MONDAY, LOT.AFTERNOON)})
        shift = self.shift("AV-3", berlin(MONDAY, 10), berlin(MONDAY, 20))
        set_planned_breaks(shift, [(berlin(MONDAY, 12), berlin(MONDAY, 17))])
        shift.save()
        self.assertEqual(availability_issue_codes(self.employee, shift), set())

    def test_night_shift_checks_sunday_and_monday_of_next_week(self):
        following_monday = SUNDAY + timedelta(days=1)
        shift = self.shift("AV-4", berlin(SUNDAY, 22), berlin(following_monday, 4))
        end_at_midnight = self.shift("AV-5", berlin(SUNDAY, 22), berlin(following_monday, 0))
        # Preserve compatibility for an employee who has never used availability.
        self.assertEqual(availability_issue_codes(self.employee, shift), set())
        save_weekly_availability(self.worker, MONDAY, set())
        self.assertEqual(availability_issue_codes(self.employee, end_at_midnight), set())
        self.assertEqual(availability_issue_codes(self.employee, shift), {"AVAILABILITY_MISSING"})
        save_weekly_availability(self.worker, following_monday, {(following_monday, LOT.EVENING)})
        self.assertEqual(availability_issue_codes(self.employee, shift), {"AVAILABILITY_UNAVAILABLE"})
        save_weekly_availability(self.worker, following_monday, set())
        self.assertEqual(availability_issue_codes(self.employee, shift), set())

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_self_save_blocks_published_assignment_and_can_restore_before_start(self, _now):
        shift = self.shift("AV-6", berlin(MONDAY, 11), berlin(MONDAY, 15))
        assign_employee(self.manager, shift.code, self.employee.code)
        publish_shift(self.manager, shift.code)
        assignment = shift.assignment_set.get()
        save_weekly_availability(self.worker, MONDAY, {(MONDAY, LOT.AFTERNOON)})
        save_weekly_availability(self.worker, MONDAY, {(MONDAY, LOT.AFTERNOON)})
        assignment.refresh_from_db()
        self.assertEqual(assignment.state, Assignment.State.ACTION_REQUIRED)
        self.assertEqual(shift.events.filter(kind=ShiftEvent.Kind.BLOCKED, actor=self.worker).count(), 1)
        save_weekly_availability(self.worker, MONDAY, set())
        assignment.refresh_from_db()
        self.assertEqual(assignment.state, Assignment.State.ACTIVE)
        self.assertEqual(shift.events.filter(kind=ShiftEvent.Kind.RESTORED, actor=self.worker).count(), 1)

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_copy_cannot_overwrite_a_manually_confirmed_week(self, _now):
        previous = MONDAY - timedelta(days=7)
        save_weekly_availability(self.worker, previous, {(previous, LOT.AFTERNOON)})
        save_weekly_availability(self.worker, MONDAY, set())
        with self.assertRaises(ValidationError):
            copy_previous_week_availability(self.manager, self.employee.pk, MONDAY)
        self.assertEqual(copy_branch_previous_week_availability(self.manager, self.branch.pk, MONDAY), 0)
        slot = EmployeeAvailability.objects.get(employee=self.employee, work_date=MONDAY, slot=LOT.AFTERNOON)
        self.assertTrue(slot.available)
        self.assertEqual(slot.source, EmployeeAvailability.Source.SELF)

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_batch_preview_flags_busy_work_and_does_not_create_shift(self, _now):
        save_weekly_availability(self.worker, MONDAY, {(MONDAY, LOT.AFTERNOON)})
        self.client.force_login(self.manager)
        form = {
            "branch": self.branch.pk, "day": MONDAY.isoformat(), "start_time": "11:00",
            "end_time": "15:00", f"count_{self.position.pk}": "1",
            f"emps_{self.position.pk}": self.employee.code,
        }
        page = self.client.post(reverse("lichca:shift_batch"), {**form, "action": "preview"})
        self.assertContains(page, "Đã báo bận trong khoảng làm việc của ca")
        self.assertEqual(Shift.objects.count(), 0)
        self.client.post(reverse("lichca:shift_batch"), form)
        self.assertEqual(Shift.objects.count(), 0)
