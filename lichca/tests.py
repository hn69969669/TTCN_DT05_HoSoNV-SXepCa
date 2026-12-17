from datetime import date, timedelta
from io import StringIO
import os
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.management import CommandError
from .test_support import call_command
from django.test import SimpleTestCase, TestCase
from dotenv import dotenv_values

from lichca.models import Assignment, Branch, Employee, Evidence, ManagerBranch, ScheduleGate, Shift, SundayBaseline, SwapRequest
from lichca.demo_dataset import table_counts
from lichca.services import assign_employee, edit_shift, publish_shift, save_employee, save_evidence
from lichca.state_tokens import employee_edit_token, evidence_edit_token, shift_edit_token
from scripts import setup_database
from scripts.setup_database import resolve_manager
from scripts.server_startup import prepare_runserver


class ServerStartupTests(SimpleTestCase):
    @patch.dict("os.environ", {"RUN_MAIN": ""})
    @patch("scripts.server_startup.subprocess.run", return_value=SimpleNamespace(returncode=0))
    def test_database_is_prepared_for_both_runserver_modes(self, run):
        prepare_runserver(["manage.py", "runserver"])
        prepare_runserver(["manage.py", "runserver", "127.0.0.1:8010", "--noreload"])
        self.assertEqual(run.call_count, 2)
        for call in run.call_args_list:
            self.assertIn("--seed-if-empty", call.args[0])

    @patch.dict("os.environ", {"RUN_MAIN": "true"})
    @patch("scripts.server_startup.subprocess.run")
    def test_autoreloader_child_does_not_prepare_database_again(self, run):
        prepare_runserver(["manage.py", "runserver"])
        run.assert_not_called()

    @patch.dict("os.environ", {"RUN_MAIN": ""})
    @patch("scripts.server_startup.subprocess.run")
    def test_other_commands_and_help_do_not_write_database(self, run):
        for args in (["manage.py"], ["manage.py", "check"], ["manage.py", "migrate"],
                     ["manage.py", "test"], ["manage.py", "runserver", "--help"]):
            prepare_runserver(args)
        run.assert_not_called()

    @patch.dict("os.environ", {"RUN_MAIN": ""})
    @patch("scripts.server_startup.subprocess.run", return_value=SimpleNamespace(returncode=1))
    def test_sql_failure_stops_server_startup(self, run):
        with self.assertRaises(SystemExit) as error:
            prepare_runserver(["manage.py", "runserver"])
        self.assertEqual(error.exception.code, 1)

    def test_rehearsal_setup_and_django_use_a_separate_env_file(self):
        project_root = setup_database.ROOT
        with TemporaryDirectory() as directory:
            root = Path(directory)
            example_env = root / ".env.example"
            example_env.write_bytes((project_root / ".env.example").read_bytes())
            default_env = root / ".env"
            default_config = "DT05_SQL_DATABASE=DT05_Dev\n"
            default_env.write_text(default_config, encoding="utf-8")
            rehearsal_env = root / ".env.m3"
            environment = {key: value or "" for key, value in dotenv_values(example_env).items()}
            environment["DT05_ENV_FILE"] = str(rehearsal_env)

            with (
                patch.dict(os.environ, environment),
                patch.object(setup_database, "ROOT", root),
                patch.object(sys, "argv", ["setup_database.py", "--database", "DT05_M3", "--no-seed-demo"]),
                patch.object(sys, "path", sys.path.copy()),
                patch("scripts.setup_database.pyodbc.drivers", return_value=["ODBC Driver 17 for SQL Server"]),
                patch("scripts.setup_database.pyodbc.connect"),
                patch("django.core.management.call_command"),
                patch("sys.stdout", new_callable=StringIO),
            ):
                setup_database.main()
                os.environ.pop("DT05_SQL_DATABASE")
                django_settings = run_path(str(project_root / "config" / "settings.py"))

            self.assertEqual(django_settings["DATABASES"]["default"]["NAME"], "DT05_M3")
            self.assertEqual(default_env.read_text(encoding="utf-8"), default_config)


class AutomaticSeedTests(TestCase):
    def setUp(self):
        self.manager = get_user_model().objects.create_superuser(
            username="seed_test_admin", password=None,
        )

    def seed(self):
        output = StringIO()
        call_command("seed_demo", manager=self.manager.username, stdout=output)
        return output.getvalue()

    def test_seed_twice_does_not_duplicate(self):
        self.seed()
        self.assertEqual(Employee.objects.count(), 5)
        self.assertEqual(Branch.objects.count(), 2)
        self.assertEqual(Shift.objects.count(), 4)
        self.assertEqual(Evidence.objects.count(), 19)
        self.assertEqual(SundayBaseline.objects.count(), 52)
        self.assertIn("Created 0 records", self.seed())

    def test_conflict_rolls_back_new_records(self):
        Branch.objects.create(code="CN02", name="Different local name")
        with self.assertRaisesMessage(CommandError, "differs from the sample"):
            self.seed()
        self.assertFalse(Branch.objects.filter(code="CN01").exists())
        self.assertEqual(Employee.objects.count(), 0)

    def test_selects_only_active_admin(self):
        self.assertEqual(resolve_manager(), self.manager.username)

    def test_explicit_missing_manager_fails(self):
        with self.assertRaisesMessage(CommandError, "not found"):
            resolve_manager("missing")

    @patch("scripts.setup_database.sys.stdin.isatty", return_value=False)
    def test_multiple_admins_require_selection(self, _isatty):
        get_user_model().objects.create_superuser(username="another_admin", password=None)
        with self.assertRaisesMessage(CommandError, "--manager"):
            resolve_manager()

    @patch("scripts.setup_database.sys.stdin.isatty", return_value=True)
    @patch("django.core.management.call_command")
    def test_first_admin_created_in_same_run(self, command, _isatty):
        self.manager.delete()
        command.side_effect = lambda *a, **kw: get_user_model().objects.create_superuser(
            username="new_local_admin", password=None,
        )
        self.assertEqual(resolve_manager(), "new_local_admin")
        command.assert_called_once_with("createsuperuser", interactive=True)


class FullSeedTests(TestCase):
    def seed(self, **kwargs):
        output = StringIO()
        call_command("seed_demo", full=True, stdout=output, **kwargs)
        return output.getvalue()

    def assert_former_demo_roles_are_manager(self):
        grants = ManagerBranch.objects.filter(user__username__in=("nhansu01", "dieuphoi01"))
        self.assertEqual(grants.filter(user__username="nhansu01").count(), 5)
        self.assertEqual(grants.filter(user__username="dieuphoi01").count(), 2)
        self.assertSetEqual(set(grants.values_list("role", flat=True)), {ManagerBranch.Role.MANAGER})

    def test_standard_demo_uses_manager_for_former_roles(self):
        self.seed(include_custom_demo=False)
        self.assert_former_demo_roles_are_manager()

    def test_full_dataset_counts_and_repeat(self):
        self.seed()
        self.assert_former_demo_roles_are_manager()
        for table, actual, minimum in table_counts(full=True):
            with self.subTest(table=table):
                self.assertGreaterEqual(actual, minimum)
        self.assertEqual(get_user_model().objects.count(), 17)
        self.assertEqual(ScheduleGate.objects.count(), 1)
        self.assertEqual(SwapRequest.objects.count(), 5)
        self.assertEqual(SundayBaseline.objects.count(), 520)
        self.assertIn("Created 0 records", self.seed())
        call_command("check_demo_data", stdout=StringIO())

    def test_acceptance_examples_are_preserved(self):
        self.seed()
        self.assertEqual(Assignment.objects.filter(shift__code="CA01").count(), 0)
        self.assertEqual(Assignment.objects.get(shift__code="CA03").employee.code, "NV04")
        self.assertEqual(str(Evidence.objects.get(reference="NV02-GIAY_BEP").valid_until), "2026-11-22")
        self.assertFalse(Evidence.objects.filter(employee__code="NV03", evidence_type__code="IFSG_NHAC").exists())
        self.assertEqual(SundayBaseline.objects.filter(employee__code="NV01", worked_elsewhere=False).count(), 15)
        approved = SwapRequest.objects.get(status="APPROVED")
        self.assertEqual(approved.assignment_a.employee, approved.original_b_employee)
        self.assertEqual(approved.assignment_b.employee, approved.original_a_employee)

    def test_basic_dataset_can_upgrade_without_overwriting_passwords(self):
        manager = get_user_model().objects.create_superuser(username="local_admin", password=None)
        call_command("seed_demo", manager=manager.username, stdout=StringIO())
        self.seed()
        account = get_user_model().objects.get(username="demo_nv01")
        self.assertFalse(account.has_usable_password())
        account.set_password("Local-test-passphrase-456!")
        account.save(update_fields=["password"])
        self.assertIn("Created 0 records", self.seed())
        account.refresh_from_db()
        self.assertTrue(account.check_password("Local-test-passphrase-456!"))
        self.assertEqual(Employee.objects.get(code="NV01").user, account)

    def test_checker_detects_missing_row_even_when_table_still_has_five_rows(self):
        self.seed()
        original = Evidence.objects.get(reference="NV01-GIAY_BEP")
        original.reference = "LOCAL-CHANGED-REFERENCE"
        original.save(update_fields=["reference"])
        self.assertGreater(Evidence.objects.count(), 5)
        with self.assertRaisesMessage(CommandError, "missing sample record"):
            call_command("check_demo_data", stdout=StringIO())

    def test_full_seed_repairs_missing_mock_data_before_web_start(self):
        self.seed()
        manager = get_user_model().objects.get(username="quanly01")
        assign_employee(manager, "CA01", "NV01")
        assign_employee(manager, "CA01", "NV05")
        ca01 = Shift.objects.get(code="CA01")
        edited_end = ca01.end_at - timedelta(minutes=1)
        edit_shift(
            manager, "CA01", expected_state=shift_edit_token(ca01), start_at=ca01.start_at, end_at=edited_end,
            break_start=ca01.break_start, break_end=ca01.break_end, required_count=3,
        )
        assign_employee(manager, "CA01", "NV04")
        with patch("django.utils.timezone.now", return_value=ca01.start_at - timedelta(hours=1)):
            published = publish_shift(manager, "CA01")
        nv01 = Employee.objects.get(code="NV01")
        hr = get_user_model().objects.get(username="nhansu01")
        save_employee(
            hr, employee_id=nv01.pk, code=nv01.code, display_name="Hồ sơ đã cập nhật",
            home_branch=nv01.home_branch, started_on=nv01.started_on, active=True, workplaces=[],
            expected_state=employee_edit_token(nv01),
        )
        document = Evidence.objects.get(reference="NV02-GIAY_BEP")
        save_evidence(
            hr, document.employee_id, evidence_id=document.pk, reference=document.reference,
            evidence_type=document.evidence_type, issued_on=document.issued_on,
            valid_from=document.valid_from, valid_until=date(2026, 11, 23),
            expected_state=evidence_edit_token(document),
        )
        Evidence.objects.get(reference="NV10-DAO_TAO_PCCC").delete()
        startup_options = {"allow_published_drafts": True, "allow_draft_edits": True, "allow_profile_edits": True}
        self.assertIn("Created 1 records", self.seed(**startup_options))
        self.assertEqual(Evidence.objects.filter(reference="NV10-DAO_TAO_PCCC").count(), 1)
        call_command("check_demo_data", stdout=StringIO(), **startup_options)
        ca01 = Shift.objects.get(code="CA01")
        self.assertEqual(ca01.status, Shift.Status.PUBLISHED)
        self.assertEqual(ca01.published_at, published.published_at)
        self.assertEqual(ca01.published_by_id, manager.pk)
        self.assertEqual(ca01.end_at, edited_end)
        self.assertEqual(ca01.required_count, 3)
        self.assertCountEqual(ca01.assignment_set.values_list("employee__code", flat=True), ["NV01", "NV04", "NV05"])
        nv01.refresh_from_db()
        self.assertEqual(nv01.display_name, "Hồ sơ đã cập nhật")
        self.assertEqual(list(nv01.employeebranch_set.values_list("branch__code", flat=True)), ["CN01"])
        document.refresh_from_db()
        self.assertEqual(document.valid_until, date(2026, 11, 23))

    def test_full_conflict_rolls_back_accounts_and_other_inserts(self):
        Branch.objects.create(code="CN03", name="Existing local branch")
        with self.assertRaisesMessage(CommandError, "differs from the sample"):
            self.seed()
        self.assertEqual(get_user_model().objects.count(), 0)
        self.assertFalse(Branch.objects.filter(code="CN01").exists())
