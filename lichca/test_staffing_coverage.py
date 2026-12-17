from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, EmployeeBranch, ManagerBranch, Position, ScheduleGate, Shift, ShiftEvent, StaffingFloor
from .services import AssignmentRejected, assign_employee, publish_shift, set_planned_breaks
from .staffing_services import _staffing_gaps, planned_coverage_report, save_staffing_floor, staffing_publication_issues


def local(hour, minute=0):
    return datetime(2027, 2, 1, hour, minute, tzinfo=ZoneInfo("Europe/Berlin"))


class StaffingSweepTests(SimpleTestCase):
    def test_duplicate_employee_and_exact_handoff(self):
        start, middle, end = (local(h).astimezone(UTC) for h in (11, 12, 13))
        duty = [(1, start, end), (1, start, middle), (2, middle, end)]
        self.assertEqual(_staffing_gaps(start, end, duty, 2), [(start, middle, 1)])
        self.assertEqual(_staffing_gaps(start, end, [(1, start, middle), (2, middle, end)], 1), [])

    def test_repeated_hour_uses_elapsed_time(self):
        berlin = ZoneInfo("Europe/Berlin")
        start = datetime(2027, 10, 31, 2, 30, fold=0, tzinfo=berlin).astimezone(UTC)
        end = datetime(2027, 10, 31, 2, 30, fold=1, tzinfo=berlin).astimezone(UTC)
        self.assertEqual(end - start, timedelta(hours=1))
        self.assertEqual(_staffing_gaps(start, end, [], 1), [(start, end, 0)])

    def test_no_shortage_between_disjoint_planned_windows(self):
        points = [local(h).astimezone(UTC) for h in (9, 10, 12, 13, 15, 16)]
        self.assertEqual(_staffing_gaps(
            points[0], points[-1], [(1, points[1], points[2])], 1,
            planned_windows=[(points[1], points[2]), (points[3], points[4])],
        ), [(points[3], points[4], 0)])


class StaffingCoverageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(id=1)
        cls.branch = Branch.objects.create(code="COV", name="Chi nhánh thử", federal_state="BE")
        cls.other_branch = Branch.objects.create(code="COV2", name="Chi nhánh khác", federal_state="BE")
        cls.position = Position.objects.create(code="COV", name="Bếp")
        cls.manager = get_user_model().objects.create_user("coverage_manager")
        cls.other_manager = get_user_model().objects.create_user("coverage_other")
        ManagerBranch.objects.create(user=cls.manager, branch=cls.branch)
        ManagerBranch.objects.create(user=cls.other_manager, branch=cls.other_branch)
        cls.team = []
        for i in range(3):
            worker = Employee.objects.create(
                code=f"COV{i}", display_name=f"Nhân viên {i}", home_branch=cls.branch,
                started_on=date(2026, 1, 1), date_of_birth=date(1995, 6, 15),
            )
            EmployeeBranch.objects.create(employee=worker, branch=cls.branch)
            cls.team.append(worker)

    def create_shift(self, code, start, end, required_count, *, break_times=None):
        shift = Shift.objects.create(
            code=code, branch=self.branch, position=self.position,
            start_at=start, end_at=end, required_count=required_count,
        )
        if break_times is not None:
            set_planned_breaks(shift, [break_times])
            shift.save()
        return shift

    def create_main_shift(self):
        shift = self.create_shift("COV-MAIN", local(9), local(15), 2, break_times=(local(12), local(12, 30)))
        for worker in self.team[:2]:
            assign_employee(self.manager, shift.code, worker.code)
        return shift

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_shared_break_blocks_publishing_until_same_position_cover_is_published(self, _now):
        main = self.create_main_shift()
        save_staffing_floor(self.manager, main, 1)
        relief = self.create_shift("COV-RELIEF", local(12), local(12, 30), 1)
        assign_employee(self.manager, relief.code, self.team[2].code)
        # The draft relief shift is not on duty yet, even though it has a name assigned.
        with self.assertRaises(AssignmentRejected) as failure:
            publish_shift(self.manager, main.code)
        issues = failure.exception.evaluation.issues
        self.assertEqual([issue.code for issue in issues], ["STAFFING_COVERAGE_GAP"])
        self.assertIn("12:00", issues[0].message)
        self.assertIn("12:30", issues[0].message)
        main.refresh_from_db()
        self.assertEqual(main.status, Shift.Status.DRAFT)
        self.assertFalse(main.events.filter(kind=ShiftEvent.Kind.PUBLISHED).exists())
        publish_shift(self.manager, relief.code)
        self.assertEqual(publish_shift(self.manager, main.code).status, Shift.Status.PUBLISHED)

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_pending_or_blocked_relief_does_not_count(self, _now):
        main = self.create_main_shift()
        save_staffing_floor(self.manager, main, 1)
        relief = self.create_shift("COV-RELIEF", local(12), local(12, 30), 1)
        assignment, _ = assign_employee(self.manager, relief.code, self.team[2].code)
        publish_shift(self.manager, relief.code)
        relief.status = Shift.Status.OPEN
        relief.save(update_fields=["status"])
        for state in (Assignment.State.PENDING, Assignment.State.ACTION_REQUIRED):
            with self.subTest(state=state):
                Assignment.objects.filter(pk=assignment.pk).update(state=state)
                issues = staffing_publication_issues(main, list(main.assignment_set.all()))
                self.assertEqual([issue.code for issue in issues], ["STAFFING_COVERAGE_GAP"])

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_legacy_unconfigured_publication_and_branch_scope(self, _now):
        main = self.create_main_shift()
        url = reverse("lichca:shift_staffing_floor", args=[main.pk])
        self.client.force_login(self.other_manager)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {"minimum_on_duty": 1}).status_code, 404)
        self.assertFalse(StaffingFloor.objects.exists())
        self.assertEqual(publish_shift(self.manager, main.code).status, Shift.Status.PUBLISHED)
        self.client.force_login(self.manager)
        self.assertContains(self.client.get(url), "Số người trực tối thiểu")
        self.assertEqual(self.client.post(url, {"minimum_on_duty": 1}).status_code, 302)
        self.assertEqual(StaffingFloor.objects.get(branch=self.branch, position=self.position).minimum_on_duty, 1)
        self.assertEqual(self.client.post(url, {"minimum_on_duty": 0}).status_code, 302)
        self.assertFalse(StaffingFloor.objects.exists())

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_dashboard_recalculates_gap_after_relief_is_removed(self, now):
        main = self.create_main_shift()
        save_staffing_floor(self.manager, main, 1)
        relief = self.create_shift("COV-RELIEF", local(12), local(12, 30), 1)
        relief_assignment, _ = assign_employee(self.manager, relief.code, self.team[2].code)
        publish_shift(self.manager, relief.code)
        publish_shift(self.manager, main.code)
        self.client.force_login(self.manager)
        url = reverse("lichca:staffing_dashboard")
        filters = {"chi_nhanh": self.branch.pk, "tu": "2027-02-01", "den": "2027-02-01"}
        self.assertEqual(self.client.get(url, filters).context["report"].gaps, ())
        Assignment.objects.filter(pk=relief_assignment.pk).update(state=Assignment.State.REMOVED, removed_at=now.return_value)
        relief.status = Shift.Status.CANCELLED
        relief.save(update_fields=["status"])
        response = self.client.get(url, filters)
        self.assertContains(response, "01/02/2027 12:00 UTC+01:00")
        self.assertContains(response, "01/02/2027 12:30 UTC+01:00")
        self.assertNotContains(response, self.team[2].display_name)
        report = response.context["report"]
        self.assertEqual((report.configured_positions, report.scheduled_positions, len(report.gaps)), (1, 1, 1))
        gap = report.gaps[0]
        self.assertEqual((gap.on_duty, gap.minimum, gap.missing), (0, 1, 1))
        self.client.force_login(self.other_manager)
        self.assertEqual(self.client.get(url, filters).status_code, 404)

    @patch("django.utils.timezone.now", return_value=datetime(2027, 1, 25, 10, tzinfo=UTC))
    def test_dashboard_can_find_open_shift_with_no_assignments(self, now):
        main = self.create_shift("COV-EMPTY", local(9), local(15), 1)
        save_staffing_floor(self.manager, main, 1)
        Shift.objects.filter(pk=main.pk).update(status=Shift.Status.OPEN, published_at=now.return_value, published_by=self.manager)
        self.assertFalse(main.assignment_set.exists())
        with self.assertNumQueries(6):
            report = planned_coverage_report(self.manager, self.branch.pk, local(0), local(16))
        self.assertEqual(
            [(gap.start_at, gap.end_at, gap.on_duty) for gap in report.gaps],
            [(local(9).astimezone(UTC), local(15).astimezone(UTC), 0)],
        )
        Shift.objects.filter(pk=main.pk).update(status=Shift.Status.CANCELLED)
        report = planned_coverage_report(self.manager, self.branch.pk, local(0), local(16))
        self.assertEqual((report.configured_positions, report.scheduled_positions, report.gaps), (1, 0, ()))
        self.client.force_login(self.manager)
        url = reverse("lichca:staffing_dashboard")
        self.assertEqual(self.client.get(url, {"tu": "2027-02-01", "den": "2027-02-15"}).status_code, 400)
