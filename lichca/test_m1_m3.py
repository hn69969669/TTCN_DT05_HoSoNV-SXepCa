"""Regression cases for the six findings in the M1–M3 review."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import CommandError
from .test_support import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from scripts.setup_database import prepare_demo

from .models import Branch, Employee, Evidence, ManagerBranch, ScheduleGate, Shift, SundayBaseline
from .services import AssignmentRejected, assign_employee, configure_account, edit_shift, publish_shift
from .state_tokens import shift_edit_token
from .test_assignments import berlin_time, employee_errors, make_hr, seed_ca01
from .test_shift_edit import edit_data


class EmploymentStartTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()

    def test_assign_rejects_before_start_and_accepts_start_date(self):
        employee = Employee.objects.get(code="NV01")
        employee.started_on = date(2026, 11, 24)
        employee.save(update_fields=["started_on"])
        self.client.force_login(self.manager)
        url = reverse("lichca:shift_assign", args=[self.shift.pk])
        response = self.client.post(url, {"employee": employee.code})
        self.assertIn("EMPLOYEE_NOT_STARTED", employee_errors(response))
        self.assertContains(response, "vào làm ngày 24/11/2026")
        self.assertFalse(self.shift.assignment_set.exists())

        employee.started_on = date(2026, 11, 23)
        employee.save(update_fields=["started_on"])
        self.assertEqual(self.client.post(url, {"employee": employee.code}).status_code, 302)
        self.assertEqual(self.shift.assignment_set.get().employee, employee)

    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 8))
    def test_publication_rechecks_a_changed_start_date(self, _now):
        for code in ("NV01", "NV05"):
            assign_employee(self.manager, self.shift.code, code)
        Employee.objects.filter(code="NV01").update(started_on=date(2026, 11, 24))
        with self.assertRaises(AssignmentRejected) as error:
            publish_shift(self.manager, self.shift.code)
        self.assertIn("EMPLOYEE_NOT_STARTED", [issue.code for issue in error.exception.evaluation.issues])
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.DRAFT)
        self.assertIsNone(self.shift.published_at)
        self.assertEqual(self.shift.assignment_set.count(), 2)
        Employee.objects.filter(code="NV01").update(started_on=date(2026, 11, 23))
        self.assertEqual(publish_shift(self.manager, self.shift.code).status, Shift.Status.PUBLISHED)

    def test_start_date_cannot_be_bypassed_by_a_break_at_shift_start(self):
        Employee.objects.filter(code="NV01").update(started_on=date(2026, 11, 24))
        shift = Shift.objects.create(
            code="AFTER-MIDNIGHT-START", branch=self.shift.branch, position=self.shift.position,
            start_at=berlin_time(11, 23, 23, 30), end_at=berlin_time(11, 24, 3),
            break_start=berlin_time(11, 23, 23, 30), break_end=berlin_time(11, 24, 0, 10), required_count=1,
        )
        with self.assertRaises(AssignmentRejected) as error:
            assign_employee(self.manager, shift.code, "NV01")
        self.assertIn("BREAK_INVALID", [issue.code for issue in error.exception.evaluation.issues])
        self.assertFalse(shift.assignment_set.exists())
        shift.start_at = shift.break_end
        shift.break_start = shift.break_end = None
        shift.save()
        self.assertEqual(assign_employee(self.manager, shift.code, "NV01")[1], 1)

    def test_edit_rechecks_employment_date_and_preserves_saved_times(self):
        assign_employee(self.manager, self.shift.code, "NV01")
        Employee.objects.filter(code="NV01").update(started_on=date(2026, 11, 23))
        with self.assertRaises(AssignmentRejected) as error:
            edit_shift(
                self.manager, self.shift.code, expected_state=shift_edit_token(self.shift),
                start_at=berlin_time(11, 20, 9), end_at=berlin_time(11, 20, 13), required_count=2,
            )
        self.assertIn("EMPLOYEE_NOT_STARTED", [issue.code for issue in error.exception.evaluation.issues])
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.start_at, berlin_time(11, 23, 9))


class StaleShiftFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()

    def setUp(self):
        self.client.force_login(self.manager)
        self.url = reverse("lichca:shift_edit", args=[self.shift.pk])

    def test_second_open_form_does_not_overwrite_saved_capacity(self):
        other = Client()
        other.force_login(self.manager)
        opened_a = self.client.get(self.url).context["form"].initial["expected_state"]
        opened_b = other.get(self.url).context["form"].initial["expected_state"]
        self.assertEqual(self.client.post(self.url, edit_data(
            self.shift, required_count=3, expected_state=opened_a,
        )).status_code, 302)
        response = other.post(self.url, edit_data(
            self.shift, end_at="2026-11-23T17:00", expected_state=opened_b,
        ))
        self.assertEqual(response.context["form"].non_field_errors().as_data()[0].code, "SHIFT_EDIT_CONFLICT")
        self.assertContains(response, "Trường đã thay đổi: số người cần")
        self.shift.refresh_from_db()
        self.assertEqual((self.shift.required_count, self.shift.end_at), (3, berlin_time(11, 23, 17, 30)))
        refreshed = other.get(self.url).context["form"].initial["expected_state"]
        self.assertEqual(other.post(self.url, edit_data(
            self.shift, end_at="2026-11-23T17:00", expected_state=refreshed,
        )).status_code, 302)
        self.shift.refresh_from_db()
        self.assertEqual((self.shift.required_count, self.shift.end_at), (3, berlin_time(11, 23, 17)))

    def test_missing_tampered_or_other_shift_state_cannot_bypass_conflict_check(self):
        for token in ("", shift_edit_token(self.shift) + "x", shift_edit_token(Shift.objects.get(code="CA02"))):
            with self.subTest(token=token[-12:]):
                response = self.client.post(self.url, edit_data(self.shift, required_count=3, expected_state=token))
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors)
                self.shift.refresh_from_db()
                self.assertEqual(self.shift.required_count, 2)


class ConcurrentShiftEditTests(TransactionTestCase):
    def test_two_sql_sessions_save_from_one_snapshot_only_once(self):
        ScheduleGate.objects.get_or_create(id=1)
        manager, shift = seed_ca01()
        token = shift_edit_token(shift)
        starting_line = Barrier(2, timeout=15)

        def save(count):
            try:
                actor = get_user_model().objects.get(pk=manager.pk)
                starting_line.wait()
                edit_shift(
                    actor, shift.code, expected_state=token, start_at=shift.start_at, end_at=shift.end_at,
                    break_start=shift.break_start, break_end=shift.break_end, required_count=count,
                )
                return "OK"
            except AssignmentRejected as error:
                return error.evaluation.issues[0].code
            finally:
                connections["default"].close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(save, [3, 4]))
        self.assertCountEqual(results, ["OK", "SHIFT_EDIT_CONFLICT"])
        shift.refresh_from_db()
        self.assertIn(shift.required_count, (3, 4))


class StartupPreservationTests(TestCase):
    @patch("lichca.compliance_rules.timezone", wraps=timezone)
    def test_empty_database_is_seeded_and_second_start_preserves_business_edits(self, compliance_clock):
        compliance_clock.now.return_value = berlin_time(11, 27, 8)
        with StringIO() as output:
            from contextlib import redirect_stdout
            with redirect_stdout(output):
                self.assertTrue(prepare_demo(seed_if_empty=True))
        manager = get_user_model().objects.get(username="quanly01")
        employee = Employee.objects.get(code="NV01")
        baseline = SundayBaseline.objects.get(employee=employee, sunday_date=date(2026, 1, 4))
        baseline.worked_elsewhere = False
        baseline.save(update_fields=["worked_elsewhere"])
        assign_employee(manager, "CA04", employee.code)
        account = get_user_model().objects.get(username="demo_nv02")
        account.is_active = False
        account.save(update_fields=["is_active"])
        Evidence.objects.get(reference="NV10-LMHV").delete()
        with self.assertRaises(CommandError):
            call_command("seed_demo", full=True, stdout=StringIO())
        with StringIO() as output, redirect_stdout(output):
            self.assertFalse(prepare_demo(seed_if_empty=True))
            self.assertIn("Existing business data kept", output.getvalue())
        baseline.refresh_from_db()
        account.refresh_from_db()
        self.assertFalse(baseline.worked_elsewhere)
        self.assertFalse(account.is_active)
        self.assertEqual(Shift.objects.get(code="CA04").assignment_set.get().employee, employee)
        self.assertFalse(Evidence.objects.filter(reference="NV10-LMHV").exists())

    def test_existing_non_demo_data_is_not_filled_with_samples(self):
        Branch.objects.create(code="REAL-LOCAL", name="Dữ liệu tự nhập")
        from contextlib import redirect_stdout
        with StringIO() as output, redirect_stdout(output):
            self.assertFalse(prepare_demo(seed_if_empty=True))
        self.assertEqual(Branch.objects.count(), 1)
        self.assertFalse(Employee.objects.exists())


class AccountSetupTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.admin = get_user_model().objects.create_superuser(username="setup_admin", password=None)

    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 8))
    def test_new_profile_account_sees_only_its_published_schedule(self, _now):
        self.client.force_login(make_hr(self.shift.branch))
        response = self.client.post(reverse("lichca:employee_create"), {
            "code": "NV-NEW", "display_name": "Nhân viên mới", "home_branch": self.shift.branch_id,
            "started_on": "2026-11-01", "active": "on", "workplaces": [self.shift.branch_id],
            "first_food_activity_on": "2023-11-10", "date_of_birth": "1990-01-01",
        })
        self.assertEqual(response.status_code, 302)
        employee = Employee.objects.get(code="NV-NEW")
        for record in Evidence.objects.filter(employee__code="NV01"):
            Evidence.objects.create(
                employee=employee, evidence_type=record.evidence_type, issued_on=record.issued_on,
                valid_from=record.valid_from, valid_until=record.valid_until,
                reference="NEW-" + record.reference, verified_by=self.manager,
                issuer_kind=record.issuer_kind, issuer_name=record.issuer_name,
                participation_documented=record.participation_documented,
            )
        user = get_user_model().objects.create_user(username="nv_new", password="New-account-2026!")
        output = StringIO()
        for _ in range(2):
            call_command("configure_account", actor=self.admin.username, username=user.username,
                         employee=employee.code, stdout=output)
        assign_employee(self.manager, self.shift.code, employee.code)
        assign_employee(self.manager, self.shift.code, "NV05")
        publish_shift(self.manager, self.shift.code)
        self.client.force_login(user)
        url = reverse("lichca:personal_schedule")
        response = self.client.get(url, {"tuan": "2026-11-23"})
        self.assertContains(response, "CA01")
        self.assertContains(response, "nv_new")
        self.assertContains(response, "NV-NEW")
        self.assertNotContains(response, "CA03")
        other = get_user_model().objects.create_user(username="other_person")
        configure_account(self.admin, other.username, employee_code="NV02")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(url, {"tuan": "2026-11-23", "employee": employee.pk}), "CA01")

    def test_setup_rejects_business_actor_and_protected_accounts(self):
        target = get_user_model().objects.create_user(username="target")
        for actor in (self.manager, target):
            with self.subTest(actor=actor.username), self.assertRaises(PermissionDenied):
                configure_account(actor, target.username, employee_code="NV02")
        with self.assertRaises(ValidationError):
            configure_account(self.admin, self.admin.username, employee_code="NV02")
        with self.assertRaises(CommandError):
            call_command("configure_account", actor=self.manager.username, username=target.username,
                         employee="NV02", stdout=StringIO())
        self.assertIsNone(Employee.objects.get(code="NV02").user_id)

    def test_setup_does_not_steal_existing_profile_links(self):
        one = get_user_model().objects.create_user(username="one")
        two = get_user_model().objects.create_user(username="two")
        configure_account(self.admin, one.username, employee_code="NV01")
        for username, employee in ((two.username, "NV01"), (one.username, "NV02")):
            with self.subTest(username=username), self.assertRaises(ValidationError):
                configure_account(self.admin, username, employee_code=employee)
        self.assertEqual(Employee.objects.get(code="NV01").user, one)
        self.assertIsNone(Employee.objects.get(code="NV02").user_id)

    def test_branch_scope_is_validated_replaced_and_revoked(self):
        user = get_user_model().objects.create_user(username="new_manager")
        configure_account(self.admin, user.username, branch_codes=["CN01"])
        with self.assertRaises(ValidationError):
            configure_account(self.admin, user.username, branch_codes=["CN02", "MISSING"])
        self.assertEqual(user.managerbranch_set.get().branch.code, "CN01")
        configure_account(self.admin, user.username, branch_codes=["CN02", "CN02"])
        self.assertEqual(user.managerbranch_set.get().branch.code, "CN02")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("lichca:shift_detail", args=[self.shift.pk])).status_code, 404)
        configure_account(self.admin, user.username, branch_codes=[])
        self.assertFalse(user.managerbranch_set.exists())


class SundayInputTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.hr = make_hr(cls.shift.branch)
        cls.employee = Employee.objects.get(code="NV05")

    def setUp(self):
        self.client.force_login(self.hr)
        self.url = reverse("lichca:employee_sundays", args=[self.employee.pk])

    def baseline_data(self):
        form = self.client.get(self.url, {"year": 2026}).context["form"]
        return {"year": 2026, "expected_state": form.initial["expected_state"],
                **{field: form.fields[field].initial for field in form.day_fields}}

    @patch("lichca.compliance_rules.timezone", wraps=timezone)
    def test_unknown_sundays_block_then_explicit_annual_data_allows_assignment(self, compliance_clock):
        compliance_clock.now.return_value = berlin_time(11, 27, 8)
        sunday = Shift.objects.get(code="CA04")
        manager_client = Client()
        manager_client.force_login(self.manager)
        response = manager_client.post(reverse("lichca:shift_assign", args=[sunday.pk]), {"employee": self.employee.code})
        self.assertIn("SUNDAY_DATA_MISSING", employee_errors(response))
        self.assertContains(response, "Liên hệ Nhân sự để bổ sung lịch nền Chủ nhật")
        form = self.client.get(self.url, {"year": 2026}).context["form"]
        self.assertEqual(len(form.day_fields), 52)
        data = self.baseline_data()
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertFalse(self.employee.sundaybaseline_set.exists())
        data = self.baseline_data() | {field: "off" for field in form.day_fields}
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(self.employee.sundaybaseline_set.count(), 52)
        self.assertEqual(assign_employee(self.manager, sunday.code, self.employee.code)[1], 1)
        self.assertEqual(self.employee.sundaybaseline_set.filter(worked_elsewhere=True).count(), 0)

    def test_stale_baseline_form_keeps_other_sessions_update(self):
        old = self.baseline_data()
        self.assertEqual(self.client.post(self.url, old | {"day_20260104": "worked"}).status_code, 302)
        response = self.client.post(self.url, old | {"day_20260104": "off"})
        self.assertContains(response, "Lịch nền đã thay đổi")
        self.assertTrue(self.employee.sundaybaseline_set.get(sunday_date=date(2026, 1, 4)).worked_elsewhere)

    def test_invalid_year_choice_and_cross_branch_post_do_not_write(self):
        self.assertTrue(self.client.get(self.url, {"year": 10000}).context["year_form"].errors)
        data = self.baseline_data()
        self.assertTrue(self.client.post(self.url, data | {"day_20260104": "forged"}).context["form"].errors)
        self.assertTrue(self.client.post(self.url, data | {"year": 2027}).context["form"].errors)
        other_manager = get_user_model().objects.create_user(username="other_manager")
        ManagerBranch.objects.create(user=other_manager, branch=Branch.objects.get(code="CN02"))
        self.client.force_login(other_manager)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, data | {"day_20260104": "worked"}).status_code, 404)
        self.assertFalse(self.employee.sundaybaseline_set.exists())

    def test_csrf_and_non_sunday_validation(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.manager)
        self.assertEqual(client.post(self.url, self.baseline_data()).status_code, 403)
        record = SundayBaseline(employee=self.employee, sunday_date=date(2026, 11, 23), worked_elsewhere=False)
        with self.assertRaises(ValidationError):
            record.full_clean()

    def test_partial_post_does_not_delete_previously_known_days(self):
        data = self.baseline_data() | {"day_20260104": "worked"}
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        partial = self.baseline_data()
        partial.pop("day_20260104")
        response = self.client.post(self.url, partial)
        self.assertIn("day_20260104", response.context["form"].errors)
        self.assertTrue(self.employee.sundaybaseline_set.get(sunday_date=date(2026, 1, 4)).worked_elsewhere)


class ClockChangeDisplayTests(TestCase):
    def test_offset_and_elapsed_duration_are_visible_on_all_three_schedules(self):
        manager, sample = seed_ca01()
        user = get_user_model().objects.create_user(username="clock_employee")
        employee = Employee.objects.get(code="NV01")
        employee.user = user
        employee.save(update_fields=["user"])
        shift = Shift.objects.create(
            code="CLOCK-FALLBACK", branch=sample.branch, position=sample.position,
            start_at=datetime(2026, 10, 25, 0, 45, tzinfo=UTC),
            end_at=datetime(2026, 10, 25, 1, 15, tzinfo=UTC), required_count=1,
        )
        shift.assignment_set.create(employee=employee)
        self.client.force_login(manager)
        response = self.client.get(reverse("lichca:shift_detail", args=[shift.pk]))
        self.assertContains(response, "30 phút")
        urls = [(reverse("lichca:shift_detail", args=[shift.pk]), {}),
                (reverse("lichca:shift_list"), {"tuan": "2026-10-19"})]
        for url, data in urls:
            with self.subTest(url=url):
                response = self.client.get(url, data)
                self.assertContains(response, "25/10/2026 02:45 UTC+02:00")
                self.assertContains(response, "25/10/2026 02:15 UTC+01:00")
        shift.status, shift.published_at, shift.published_by = Shift.Status.PUBLISHED, datetime.now(UTC), manager
        shift.save(update_fields=["status", "published_at", "published_by"])
        self.client.force_login(user)
        response = self.client.get(reverse("lichca:personal_schedule"), {"tuan": "2026-10-19"})
        self.assertContains(response, "25/10/2026 02:45 UTC+02:00")
        self.assertContains(response, "25/10/2026 02:15 UTC+01:00")


class PositionEvidenceCoverageTests(TestCase):
    def test_service_position_has_its_own_required_evidence(self):
        call_command("seed_demo", full=True, stdout=StringIO())
        manager = get_user_model().objects.get(username="quanly01")
        sample = Shift.objects.get(code="CA01")
        from .models import Position
        shift = Shift.objects.create(
            code="PHUC-VU-CHECK", branch=sample.branch, position=Position.objects.get(code="PHUC_VU"),
            start_at=berlin_time(11, 23, 9), end_at=berlin_time(11, 23, 13), required_count=1,
        )
        with self.assertRaises(AssignmentRejected) as error:
            assign_employee(manager, shift.code, "NV01")
        messages = " ".join(issue.message for issue in error.exception.evaluation.issues)
        self.assertIn("AN_TOAN_LD", messages)
        self.assertIn("DAO_TAO_PCCC", messages)
        self.assertFalse(shift.assignment_set.exists())
        from .models import EvidenceType
        for code in ("AN_TOAN_LD", "DAO_TAO_PCCC"):
            Evidence.objects.create(
                employee=Employee.objects.get(code="NV01"), evidence_type=EvidenceType.objects.get(code=code),
                issued_on=date(2026, 1, 1), valid_from=date(2026, 1, 1), valid_until=date(2026, 12, 31),
                reference="POSITION-" + code, verified_by=manager,
            )
        self.assertEqual(assign_employee(manager, shift.code, "NV01")[1], 1)
