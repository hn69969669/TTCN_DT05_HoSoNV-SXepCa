"""One isolated command-level import. No access to an operational database."""
from contextlib import ExitStack
from datetime import UTC, date, datetime, timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase

from .demo_safety import DEMO_UNSET_PASSWORD
from .management.commands import seed_restaurant_scenarios as loader
from .models import (
    Assignment, Branch, CompensationDebt, Employee, EmployeeBranch, EmployeeNotification,
    Evidence, EvidenceSubmission, LeaveRequest, ManagerBranch, OpenShiftClaim, Position, Shift, SwapRequest,
)
from .services import classify_evidence_record, evaluate_assignment
from .staffing_services import planned_coverage_report


class RestaurantScenarioTests(TestCase):
    anchor = datetime(2026, 12, 17, 10, tzinfo=UTC)

    def setUp(self):
        self.branch = Branch.objects.create(code="BER", name="Chi nhánh mẫu", federal_state="BE")
        self.manager = get_user_model().objects.create(username="ql_mau", password=DEMO_UNSET_PASSWORD)
        ManagerBranch.objects.create(user=self.manager, branch=self.branch)
        for i, active in enumerate((True, False)):
            user = get_user_model().objects.create(username=f"renamed{i}", password=DEMO_UNSET_PASSWORD)
            employee = Employee.objects.create(
                code=f"NV{i}", display_name=f"Mẫu {i}", user=user, home_branch=self.branch,
                started_on=date(2023, 3, 1), first_food_activity_on=date(2023, 3, 2),
                date_of_birth=date(1993, 1, 1), active=active,
            )
            EmployeeBranch.objects.create(employee=employee, branch=self.branch)
        stack = self.enterContext(ExitStack())
        stack.enter_context(patch("django.utils.timezone.now", return_value=self.anchor))
        self.guard = stack.enter_context(patch.object(loader, "require_demo_database"))
        # CI SQLite is strictly single-writer. Never replace the lock in MSSQL tests.
        if connection.vendor == "sqlite":
            for name in ("services", "leave_services", "profile_services", "availability_services",
                         "compliance_services", "management.commands.seed_restaurant_scenarios"):
                stack.enter_context(patch(f"lichca.{name}.lock_schedule"))

    def load(self, **options):
        output = StringIO()
        call_command("seed_restaurant_scenarios", stdout=output, **options)
        return output.getvalue()

    def test_safe_default_guard_and_no_merge(self):
        with self.assertNumQueries(0):
            self.assertIn("Xem trước", self.load())
        self.guard.side_effect = CommandError("blocked")
        with self.assertRaisesMessage(CommandError, "blocked"):
            self.load(apply=True)
        self.assertFalse(Position.objects.exists())
        self.guard.side_effect = None
        Position.objects.create(code="REAL", name="Đã có")
        with self.assertRaisesMessage(CommandError, "Position"):
            self.load(apply=True)
        self.assertEqual(1, Position.objects.count())

    def test_unknown_account_fails_closed(self):
        get_user_model().objects.create(username="unlinked")
        with self.assertRaisesMessage(CommandError, "tài khoản"):
            self.load(apply=True)
        self.assertFalse(Position.objects.exists())

    def test_append_forbids_load_and_rolls_back_unexpected_edits(self):
        with self.assertRaisesMessage(CommandError, "tải lớn"):
            self.load(apply=True, append=True, scale="load")
        with self.assertRaisesMessage(CommandError, "bộ khung"):
            self.load(apply=True, append=True)

        def accidental_update(*args, **kwargs):
            Employee.objects.filter(code="NV0").update(display_name="changed")
            Position.objects.create(code="NEW", name="Vị trí mới")
            return []

        original = loader.business_digest()
        with patch.object(loader, "generate", side_effect=accidental_update):
            with self.assertRaisesMessage(CommandError, "dòng cũ"):
                self.load(apply=True, append=True)
        self.assertEqual(original, loader.business_digest())
        self.assertNotIn(loader.RECEIPT_TABLE, connection.introspection.table_names())

    def test_rollback_on_late_failure(self):
        with patch.object(loader, "save_receipt", side_effect=CommandError("final fault")):
            with self.assertRaisesMessage(CommandError, "final fault"):
                self.load(apply=True)
        self.assertFalse(Shift.objects.exists())
        self.assertFalse(Position.objects.exists())
        self.assertEqual(3, get_user_model().objects.count())
        self.assertNotIn(loader.RECEIPT_TABLE, connection.introspection.table_names())

    def test_coverage_permissions_replay_and_drift(self):
        self.load(apply=True)
        self.assertEqual(16, Employee.objects.filter(active=True).count())
        self.assertEqual(1, ManagerBranch.objects.count())
        self.assertFalse(get_user_model().objects.exclude(password=DEMO_UNSET_PASSWORD).exists())
        for employee in Employee.objects.select_related("user"):
            self.assertGreaterEqual(employee.evidence_set.count(), 3)
            if employee.active:
                assignments = employee.assignment_set.filter(state="ACTIVE", shift__status="PUBLISHED")
                self.assertTrue(assignments.filter(shift__end_at__lt=self.anchor).exists())
                self.assertTrue(assignments.filter(shift__start_at__gt=self.anchor).exists())
                self.assertTrue(employee.availabilities.exists())
                self.assertTrue(employee.notifications.exists())
            else:
                self.assertFalse(employee.assignment_set.exists())
        self.assertEqual("renamed0", Employee.objects.select_related("user").get(code="NV0").user.username)
        for model in (Shift, SwapRequest, LeaveRequest, EvidenceSubmission):
            self.assertEqual(set(model.Status.values), set(model.objects.values_list("status", flat=True)))
        self.assertEqual({"APPROVED", "REJECTED", "PENDING"}, set(OpenShiftClaim.objects.values_list("status", flat=True)))
        self.assertTrue(EmployeeNotification.objects.filter(kind="SHIFT_CHANGE", shift_event__isnull=False).exists())
        self.assertTrue(CompensationDebt.objects.filter(status="FULFILLED").exists())
        self.assertEqual(
            {"EXPIRED", "EXPIRING_SOON", "VALID"},
            {classify_evidence_record(e)[0] for e in Evidence.objects.select_related("employee", "evidence_type")},
        )
        report = planned_coverage_report(
            self.manager, self.branch.pk, self.anchor, self.anchor + timedelta(days=12),
        )
        self.assertTrue(report.gaps)
        # Test each published assignment against the real evaluator. Only one
        # has a deliberate busy period, created through the ordinary workflow.
        blocked = []
        for row in Assignment.objects.filter(
                shift__status="PUBLISHED", removed_at=None,
        ).select_related("employee", "shift__branch"):
            check = evaluate_assignment(row.employee, row.shift)
            if row.state == "ACTION_REQUIRED":
                blocked.append([issue.code for issue in check.issues])
            else:
                self.assertEqual("OK", check.status, row.public_code)
        self.assertEqual([["AVAILABILITY_UNAVAILABLE"]], blocked)
        before = loader.business_digest()
        get_user_model().objects.filter(pk=self.manager.pk).update(last_login=self.anchor, password="!unusable")
        self.assertIn("Không ghi thêm", self.load(apply=True))
        self.assertEqual(before, loader.business_digest())
        for params in ({"scale": "load"}, {"as_of": date(2026, 12, 18)}):
            with self.assertRaises(CommandError):
                self.load(apply=True, **params)
        ManagerBranch.objects.filter(user=self.manager).update(role="ADMIN")
        with self.assertRaises(CommandError):
            self.load(apply=True)
        ManagerBranch.objects.filter(user=self.manager).update(role="MANAGER")
        Assignment.objects.filter(shift__end_at__lt=self.anchor).first().delete()
        with self.assertRaises(CommandError):
            self.load(apply=True)
