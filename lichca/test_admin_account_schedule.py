from datetime import date, datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, EmployeeBranch, EmployeePosition, ManagerBranch, Position, ScheduleGate, Shift, ShiftEvent
from .services import _refresh_published_assignments, evaluate_assignment


class AdminAccountScheduleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(pk=1)
        users = get_user_model().objects
        cls.admin = users.create_user("schedule_admin")
        cls.worker = users.create_user("schedule_worker")
        branch = Branch.objects.create(code="ADM-TEST", name="Chi nhánh kiểm thử", federal_state="BE")
        ManagerBranch.objects.create(user=cls.admin, branch=branch, role=ManagerBranch.Role.ADMIN)
        cls.position = Position.objects.create(code="POS_A", name="Vị trí A")
        cls.other_position = Position.objects.create(code="POS_B", name="Vị trí B")
        cls.employee = Employee.objects.create(
            code="ADM-EMP", display_name="Nhân viên kiểm thử", home_branch=branch,
            user=cls.worker, started_on=date(2026, 10, 1), date_of_birth=date(1990, 1, 1),
        )
        EmployeeBranch.objects.create(employee=cls.employee, branch=branch)
        EmployeePosition.objects.create(employee=cls.employee, position=cls.position)
        berlin = ZoneInfo("Europe/Berlin")
        cls.now = datetime(2026, 11, 20, 12, tzinfo=berlin)
        cls.shift = Shift.objects.create(
            code="ADM-SHIFT", branch=branch, position=cls.position, required_count=1,
            start_at=datetime(2026, 11, 23, 9, tzinfo=berlin),
            end_at=datetime(2026, 11, 23, 13, tzinfo=berlin),
            status=Shift.Status.PUBLISHED, published_at=cls.now, published_by=cls.admin,
        )
        cls.assignment = Assignment.objects.create(shift=cls.shift, employee=cls.employee)

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=self.now)
        clock.start()
        self.addCleanup(clock.stop)
        self.client.force_login(self.admin)
        self.url = reverse("lichca:admin_account_edit", args=[self.worker.pk])
        result = evaluate_assignment(self.employee, self.shift)
        self.assertEqual(result.status, "OK", result.issues)

    def _post_account(self, *, active, positions):
        return self.client.post(self.url, {
            "username": self.worker.username,
            "is_active": "on" if active else "",
            "employee": self.employee.pk,
            "employee_positions": [position.pk for position in positions],
        })

    def _profile_data(self):
        url = reverse("lichca:employee_edit", args=[self.employee.pk])
        form = self.client.get(url).context["form"]
        return url, {
            "expected_state": form.initial["expected_state"],
            "display_name": self.employee.display_name,
            "home_branch": self.employee.home_branch_id,
            "started_on": self.employee.started_on.isoformat(),
            "date_of_birth": "1990-01-01",
            "active": "on",
            "positions": [self.position.pk],
        }

    def _assert_assignment_blocked(self):
        self.assignment.refresh_from_db()
        self.shift.refresh_from_db()
        self.assertEqual(self.assignment.state, Assignment.State.ACTION_REQUIRED)
        self.assertEqual(self.shift.status, Shift.Status.PUBLISHED)
        event = ShiftEvent.objects.get(assignment=self.assignment, kind=ShiftEvent.Kind.BLOCKED)
        self.assertEqual(event.actor_id, self.admin.pk)

    def test_disabling_linked_employee_rechecks_published_assignment_before_returning(self):
        result = self._post_account(active=False, positions=[self.position])
        self.assertRedirects(result, reverse("lichca:admin_accounts"), fetch_redirect_response=False)
        self.worker.refresh_from_db()
        self.employee.refresh_from_db()
        self.assertFalse(self.worker.is_active)
        self.assertFalse(self.employee.active)
        self._assert_assignment_blocked()

    def test_changing_position_rechecks_only_when_the_worker_loses_eligibility(self):
        added = self._post_account(active=True, positions=[self.position, self.other_position])
        self.assertEqual(added.status_code, 302)
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.state, Assignment.State.ACTIVE)
        self.assertFalse(ShiftEvent.objects.filter(assignment=self.assignment).exists())

        changed = self._post_account(active=True, positions=[self.other_position])
        self.assertEqual(changed.status_code, 302)
        self.worker.refresh_from_db()
        self.assertTrue(self.worker.is_active)
        self._assert_assignment_blocked()

    def test_cannot_remove_last_position_from_account_or_roster_profile(self):
        result = self._post_account(active=True, positions=[])
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.context["form"].errors.as_data()["employee_positions"][0].code, "POSITION_LAST_REQUIRED")

        profile_url, profile_data = self._profile_data()
        result = self.client.post(profile_url, profile_data | {"positions": []})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.context["form"].errors.as_data()["positions"][0].code, "POSITION_LAST_REQUIRED")
        self.assertEqual(set(self.employee.employee_positions.values_list("position_id", flat=True)), {self.position.pk})
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.state, Assignment.State.ACTIVE)

    def test_stale_profile_edit_cannot_restore_an_old_position_after_account_edit(self):
        profile_url, profile_data = self._profile_data()
        self.assertEqual(self._post_account(active=True, positions=[self.other_position]).status_code, 302)
        result = self.client.post(profile_url, profile_data)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.context["form"].non_field_errors().as_data()[0].code, "EMPLOYEE_EDIT_CONFLICT")
        self.assertEqual(set(self.employee.employee_positions.values_list("position_id", flat=True)), {self.other_position.pk})
        self._assert_assignment_blocked()

    def test_failure_during_recheck_rolls_back_account_profile_assignment_and_event(self):
        def fail_after_refresh(**kwargs):
            _refresh_published_assignments(**kwargs)
            raise RuntimeError("Lỗi kiểm thử trong lúc kiểm lại lịch")

        with patch("lichca.admin_views._refresh_published_assignments", side_effect=fail_after_refresh):
            with self.assertRaisesRegex(RuntimeError, "Lỗi kiểm thử"):
                self._post_account(active=False, positions=[self.other_position])
        self.worker.refresh_from_db()
        self.employee.refresh_from_db()
        self.assignment.refresh_from_db()
        self.assertTrue(self.worker.is_active)
        self.assertTrue(self.employee.active)
        self.assertEqual(
            set(self.employee.employee_positions.values_list("position_id", flat=True)), {self.position.pk},
        )
        self.assertEqual(self.assignment.state, Assignment.State.ACTIVE)
        self.assertFalse(ShiftEvent.objects.filter(shift=self.shift).exists())
