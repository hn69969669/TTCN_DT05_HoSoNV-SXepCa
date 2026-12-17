from datetime import UTC, datetime, timedelta
from io import StringIO
from unittest.mock import patch
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.management import CommandError
from .test_support import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, ManagerBranch, Shift, ShiftBreak, SwapRequest
from .services import decide_swap, request_swap, respond_swap
from .test_assignments import seed_ca01
from .test_schedule_ux import NOW, prepare_swap
from .templatetags.lichca_time import branch_shift_range


class BranchClockDisplayTests(SimpleTestCase):
    def test_compact_range_distinguishes_both_occurrences_inside_a_repeated_hour(self):
        values = []
        for fold, offset in ((0, "UTC+02:00"), (1, "UTC+01:00")):
            shift = SimpleNamespace(
                start_at=datetime(2026, 10, 25, 2, 5, tzinfo=ZoneInfo("Europe/Berlin"), fold=fold),
                end_at=datetime(2026, 10, 25, 2, 25, tzinfo=ZoneInfo("Europe/Berlin"), fold=fold),
            )
            result = branch_shift_range(shift)
            self.assertEqual(result.count(offset), 2)
            values.append(result)
        self.assertNotEqual(*values)


class MergedFlowTests(TestCase):
    def setUp(self):
        self.clock = patch("django.utils.timezone.now", return_value=NOW)
        self.clock.start()
        self.addCleanup(self.clock.stop)
        self.manager, self.a, self.b, self.sender, self.partner = prepare_swap()

    def test_legacy_links_and_decision_use_the_same_partner_consent(self):
        self.client.force_login(self.sender)
        legacy = reverse("lichca:swap_create")
        canonical = reverse("lichca:swap_create", args=[self.a.public_code])
        self.assertRedirects(self.client.get(legacy + "?phan_cong=" + self.a.public_code), canonical)
        response = self.client.post(legacy, {
            "assignment_a": self.a.public_code, "assignment_b_code": self.b.public_code.lower(),
        })
        swap = SwapRequest.objects.get()
        self.assertRedirects(response, reverse("lichca:swap_detail", args=[swap.pk]))
        self.assertEqual(swap.status, SwapRequest.Status.WAITING_PARTNER)
        self.client.force_login(self.manager)
        blocked = self.client.post(reverse("lichca:swap_approve", args=[swap.pk]))
        self.assertContains(blocked, "Cần đối tác đồng ý")
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.WAITING_PARTNER)
        self.assertEqual(Assignment.objects.get(pk=self.a.pk).employee_id, self.a.employee_id)
        respond_swap(self.partner, swap.pk, accept=True)
        decided = self.client.post(reverse("lichca:swap_approve", args=[swap.pk]))
        self.assertRedirects(decided, reverse("lichca:swap_detail", args=[swap.pk]))
        self.a.refresh_from_db()
        self.b.refresh_from_db()
        self.assertEqual((self.a.public_code, self.b.public_code), ("CA01-NV04", "CA03-NV01"))
        self.assertFalse(self.a.swap_available)
        self.assertFalse(self.b.swap_available)

    def test_dashboard_counts_both_waiting_stages_and_only_current_assignments(self):
        swap = request_swap(self.sender, self.a.public_code, self.b.public_code)
        self.client.force_login(self.sender)
        self.assertEqual(self.client.get(reverse("lichca:home")).context["employee_dashboard"]["pending_swaps"], 1)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("lichca:home")).context["manager_dashboard"]["pending_swaps"], 0)
        respond_swap(self.partner, swap.pk, accept=True)
        self.assertEqual(self.client.get(reverse("lichca:home")).context["manager_dashboard"]["pending_swaps"], 1)
        decide_swap(self.manager, swap.pk, approve=True)
        self.assertEqual(self.client.get(reverse("lichca:home")).context["manager_dashboard"]["pending_swaps"], 0)
        Assignment.objects.filter(pk=self.a.pk).update(state=Assignment.State.REMOVED, removed_at=NOW)
        self.client.force_login(self.partner)
        self.assertEqual(self.client.get(reverse("lichca:home")).context["employee_dashboard"]["upcoming_shifts"], 0)

    def test_readable_code_handles_history_with_maximum_length_identifiers(self):
        shift = Shift.objects.create(
            code="S" * 30, branch=self.a.shift.branch, position=self.a.shift.position,
            start_at=NOW + timedelta(days=20), end_at=NOW + timedelta(days=20, hours=4), required_count=1,
        )
        employee = Employee.objects.create(code="E" * 20, display_name="Mẫu", home_branch=shift.branch, started_on=NOW.date())
        previous = Assignment.objects.create(shift=shift, employee=employee)
        previous.state, previous.removed_at = Assignment.State.REMOVED, NOW
        previous.save(update_fields=["state", "removed_at"])
        current = Assignment.objects.create(shift=shift, employee=employee)
        self.assertTrue(current.public_code.startswith(previous.public_code + "-"))
        self.assertLessEqual(len(current.public_code), 64)
        previous.refresh_from_db()
        self.assertEqual(previous.public_code, f"{shift.code}-{employee.code}")

    def test_legacy_unknown_target_is_a_form_error_without_creating_a_request(self):
        self.client.force_login(self.sender)
        response = self.client.post(reverse("lichca:swap_create"), {
            "assignment_a": self.a.public_code, "assignment_b_code": "MISSING-ASSIGNMENT",
        })
        self.assertContains(response, "Không tìm thấy mã phân công hợp lệ")
        self.assertFalse(SwapRequest.objects.exists())


class SeedIdentityAndBranchTests(TestCase):
    def test_reseed_accepts_codes_from_either_branch_without_rewriting_them(self):
        manager, _ = seed_ca01()
        assignment = Assignment.objects.get(shift__code="CA03")
        for code in ("DEMO-CA03-NV04", "CA03-NV04", "a" * 32):
            Assignment.objects.filter(pk=assignment.pk).update(public_code=code)
            count = Assignment.objects.count()
            call_command("seed_demo", manager=manager.username, stdout=StringIO())
            assignment.refresh_from_db()
            self.assertEqual(assignment.public_code, code)
            self.assertEqual(Assignment.objects.count(), count)

    def test_add_branch_is_idempotent_and_does_not_grant_an_implicit_manager(self):
        manager = get_user_model().objects.create_user(username="branch_manager")
        call_command("add_branch", code="cn-new", name="Chi nhánh mới", stdout=StringIO())
        branch = Branch.objects.get(code="CN-NEW")
        self.assertFalse(ManagerBranch.objects.filter(branch=branch).exists())
        for _ in range(2):
            call_command("add_branch", code=branch.code, name="Tên mới", manager=[manager.username], stdout=StringIO())
        self.assertEqual(ManagerBranch.objects.filter(branch=branch, user=manager, role=ManagerBranch.Role.MANAGER).count(), 1)

    def test_add_branch_rolls_back_on_missing_account_or_existing_admin_role(self):
        admin = get_user_model().objects.create_user(username="branch_business_admin")
        branch = Branch.objects.create(code="CN-ADMIN", name="Tên đang dùng")
        ManagerBranch.objects.create(user=admin, branch=branch, role=ManagerBranch.Role.ADMIN)
        for users in ([admin.username], ["missing_user"]):
            with self.assertRaises(CommandError):
                call_command("add_branch", code=branch.code, name="Không ghi", manager=users, stdout=StringIO())
            branch.refresh_from_db()
            self.assertEqual(branch.name, "Tên đang dùng")
        self.assertEqual(ManagerBranch.objects.get(user=admin, branch=branch).role, ManagerBranch.Role.ADMIN)


class BothBranchUpgradeTests(TransactionTestCase):
    target = [("lichca", "0006_merge_assignment_codes")]

    def check_upgrade(self, source, *, has_multiple_breaks):
        try:
            executor = MigrationExecutor(connection)
            executor.migrate([("lichca", "0002_schedule_gate")])
            executor = MigrationExecutor(connection)
            executor.migrate([("lichca", source)])
            apps = executor.loader.project_state([("lichca", source)]).apps
            user = apps.get_model("auth", "User").objects.create(username="upgrade_manager")
            branch = apps.get_model("lichca", "Branch").objects.create(code="UP-CN", name="Mẫu")
            position = apps.get_model("lichca", "Position").objects.create(code="UP-P", name="Mẫu")
            start = datetime(2026, 12, 1, 8, 0, 15, 123456, tzinfo=UTC)
            shift = apps.get_model("lichca", "Shift").objects.create(
                code="UP-CA", branch=branch, position=position, required_count=2,
                start_at=start, end_at=start + timedelta(hours=4),
                break_start=start + timedelta(hours=1), break_end=start + timedelta(hours=1, minutes=15),
            )
            if has_multiple_breaks:
                Break = apps.get_model("lichca", "ShiftBreak")
                for sequence, hour in enumerate((1, 2)):
                    Break.objects.create(shift=shift, sequence=sequence,
                                         start_at=start + timedelta(hours=hour), end_at=start + timedelta(hours=hour, minutes=15))
            employees = [apps.get_model("lichca", "Employee").objects.create(
                code=f"UP-NV{i}", display_name="Mẫu", home_branch=branch, started_on=NOW.date(),
            ) for i in range(2)]
            codes = ("legacy-public-code", "C" * (32 if has_multiple_breaks else 60))
            assignments = [apps.get_model("lichca", "Assignment").objects.create(
                public_code=code, shift=shift, employee=employee,
            ) for code, employee in zip(codes, employees)]
            Swap = apps.get_model("lichca", "SwapRequest")
            common = dict(assignment_a=assignments[0], assignment_b=assignments[1],
                          original_a_employee=employees[0], original_b_employee=employees[1], created_by=user)
            waiting = Swap.objects.create(**common, status="WAITING_PARTNER" if has_multiple_breaks else "PENDING")
            approved = Swap.objects.create(**common, status="APPROVED", decided_by=user, decided_at=NOW)
            MigrationExecutor(connection).migrate(self.target)
            self.assertEqual(list(Assignment.objects.filter(shift_id=shift.pk).order_by("pk").values_list("public_code", flat=True)), list(codes))
            pauses = list(ShiftBreak.objects.filter(shift_id=shift.pk).order_by("sequence"))
            self.assertEqual(len(pauses), 2 if has_multiple_breaks else 1)
            self.assertEqual(pauses[0].start_at, start + timedelta(hours=1))
            self.assertEqual(SwapRequest.objects.get(pk=waiting.pk).status, SwapRequest.Status.WAITING_PARTNER)
            self.assertEqual(SwapRequest.objects.get(pk=approved.pk).decided_at, NOW)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())

    def test_upgrade_from_main_preserves_long_codes_pending_and_history(self):
        self.check_upgrade("0003_alter_assignment_public_code", has_multiple_breaks=False)

    def test_upgrade_from_feature_preserves_multiple_breaks_and_history(self):
        self.check_upgrade("0005_multiple_breaks_and_swap_consent", has_multiple_breaks=True)
