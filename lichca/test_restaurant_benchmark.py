"""Only ephemeral Django test data. Never invoke the scenario loader against a working DB."""

from datetime import date, datetime, time, timedelta
from unittest.mock import Mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from .management.commands.benchmark_restaurant_demo import ReadCounter, _benchmark, _warm_connection
from .models import Assignment, Branch, Employee, EmployeeBranch, LeaveRequest, ManagerBranch, Position, Shift

User = get_user_model()


class ReadOnlyBenchmarkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_superuser("bench_technical")
        cls.admin = User.objects.create_user("bench_admin")
        position = Position.objects.create(code="BENCH-P", name="Phục vụ")
        now = timezone.now()
        today = timezone.localdate(now)
        tuesday = today + timedelta(days=8 - today.weekday())
        start = timezone.make_aware(datetime.combine(tuesday, time(10)))
        for suffix in ("A", "B"):
            branch = Branch.objects.create(code=f"BENCH-{suffix}", name=f"Nhà hàng {suffix}", federal_state="BE")
            if suffix == "A":
                ManagerBranch.objects.create(user=cls.admin, branch=branch, role=ManagerBranch.Role.ADMIN)
            manager = User.objects.create_user(f"bench_manager_{suffix}")
            ManagerBranch.objects.create(user=manager, branch=branch)
            employee = Employee.objects.create(
                code=f"BENCH-E-{suffix}", display_name=f"Nhân viên {suffix}",
                user=User.objects.create_user(f"bench_staff_{suffix}"), home_branch=branch,
                started_on=date(2020, 1, 1), date_of_birth=date(1990, 1, 1),
            )
            EmployeeBranch.objects.create(employee=employee, branch=branch)
            shift = Shift.objects.create(
                code=f"BENCH-S-{suffix}", branch=branch, position=position, required_count=1,
                start_at=start, end_at=start + timedelta(hours=4),
                status=Shift.Status.PUBLISHED, published_at=now, published_by=manager,
            )
            assignment = Assignment.objects.create(shift=shift, employee=employee)
            LeaveRequest.objects.create(assignment=assignment, employee=employee, reason="Nghỉ mẫu")

    def test_command_rejects_normal_database_before_first_query(self):
        with self.assertNumQueries(0), self.assertRaises(CommandError):
            call_command("benchmark_restaurant_demo")

    def test_signed_sessions_and_all_six_routes_do_not_write(self):
        output = []
        counter = ReadCounter()
        original_profile = settings.SETTINGS_MODULE
        def capture(line):
            self.assertEqual(settings.SETTINGS_MODULE, original_profile)
            output.append(line)
        close_at = connection.close_at
        with _warm_connection(), connection.execute_wrapper(counter):
            self.assertIsNone(connection.close_at)
            _benchmark(2, capture, counter)
        self.assertEqual(connection.close_at, close_at)
        self.assertFalse(Session.objects.exists())
        self.assertFalse(User.objects.filter(last_login__isnull=False).exists())
        measurements = [line for line in output if "p95=" in line]
        self.assertEqual(len(measurements), 6)
        for line in measurements:
            self.assertRegex(line, r"p50=[0-9.]+ms p95=[0-9.]+ms SELECT=[1-9][0-9]*\.\.[1-9][0-9]*")

    def test_no_false_positive_when_a_branch_has_no_pending_action(self):
        LeaveRequest.objects.filter(employee__code="BENCH-E-B").delete()
        with self.assertRaisesMessage(CommandError, "đơn nghỉ chờ duyệt"):
            _benchmark(2, lambda line: None, ReadCounter())

    def test_write_is_rejected_before_driver(self):
        driver = Mock()
        for statement in ("DELETE FROM demo", "SELECT 1 INTO demo", "SELECT 1; UPDATE demo SET data=1"):
            with self.assertRaises(CommandError):
                ReadCounter()(driver, statement, None, False, {})
        driver.assert_not_called()

    def test_filtered_account_pages_keep_scope_order_and_bounded_queries(self):
        self.client.force_login(self.admin)
        path = reverse("lichca:admin_accounts")
        with CaptureQueriesContext(connection) as small:
            self.client.get(path, {"q": "bench_staff_A"})
        # Cùng tiền tố nhưng quyền kỹ thuật và trạng thái khác không được làm lệch trang.
        names = [f"sample_{i:03d}" for i in range(33)]
        User.objects.bulk_create([
            *(User(username=name, password="!") for name in reversed(names)),
            User(username="sample_locked", is_active=False, password="!"),
            User(username="sample_system", is_staff=True, is_superuser=True, password="!"),
        ])
        params = {"q": "sample_", "status": "active"}
        with CaptureQueriesContext(connection) as full:
            first = self.client.get(path, params)
        self.assertLessEqual(len(full), len(small) + 1)
        second = self.client.get(path, {**params, "page": "2"})
        for page in (first, second):
            self.assertEqual(page.status_code, 200)
            self.assertNotContains(page, "sample_system")
            self.assertNotContains(page, "sample_locked")
            self.assertNotContains(page, "bench_staff_A")
        self.assertContains(first, "?q=sample_&amp;status=active&amp;page=2")
        self.assertContains(second, "?q=sample_&amp;status=active&amp;page=1")
        actual = [row["user"].username for page in (first, second) for row in page.context["accounts"]]
        self.assertEqual(actual, names)
        locked = self.client.get(path, {"q": "sample_", "status": "inactive"})
        self.assertEqual([row["user"].username for row in locked.context["accounts"]], ["sample_locked"])
        self.assertNotContains(locked, "sample_system")
