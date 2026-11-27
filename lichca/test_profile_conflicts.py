"""Prevent stale profile/evidence forms from changing scheduling eligibility."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Branch, Employee, Evidence, ManagerBranch, ScheduleGate
from .services import AssignmentRejected, assign_employee, save_employee, save_evidence
from .state_tokens import employee_edit_token, evidence_edit_token
from .test_assignments import seed_ca01


def form_data(form, **changes):
    data = {}
    for name in form.fields:
        value = form[name].value()
        data[name] = "on" if value is True else ("" if value is False or value is None else value)
    return data | changes


def employee_values(employee, **changes):
    return {
        "employee_id": employee.pk, "code": employee.code, "display_name": employee.display_name,
        "home_branch": employee.home_branch, "started_on": employee.started_on, "active": employee.active,
        "workplaces": list(Branch.objects.filter(employeebranch__employee=employee)),
        **changes,
    }


def evidence_values(evidence, **changes):
    return {
        "evidence_id": evidence.pk, "reference": evidence.reference, "evidence_type": evidence.evidence_type,
        "issued_on": evidence.issued_on, "valid_from": evidence.valid_from, "valid_until": evidence.valid_until,
        **changes,
    }


class ProfileConflictTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.second_manager = get_user_model().objects.create_user(username="second_cn01_manager")
        ManagerBranch.objects.create(user=cls.second_manager, branch=cls.shift.branch)

    def setUp(self):
        self.a = Client(enforce_csrf_checks=True)
        self.b = Client(enforce_csrf_checks=True)
        self.a.force_login(self.manager)
        self.b.force_login(self.manager)

    def post(self, client, url, data):
        return client.post(url, data | {"csrfmiddlewaretoken": client.cookies["csrftoken"].value})

    def assert_conflict(self, response, code, url):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"].non_field_errors().as_data()[0].code, code)
        self.assertContains(response, f'href="{url}">Tải lại dữ liệu mới nhất</a>')

    def assert_assignment_rejected(self, employee, code):
        with self.assertRaises(AssignmentRejected) as error:
            assign_employee(self.manager, self.shift.code, employee.code)
        self.assertIn(code, [issue.code for issue in error.exception.evaluation.issues])
        self.assertFalse(self.shift.assignment_set.exists())

    def test_stale_profile_cannot_reactivate_employee_and_fresh_form_can_save(self):
        employee = Employee.objects.get(code="NV05")
        url = reverse("lichca:employee_edit", args=[employee.pk])
        first = form_data(self.a.get(url).context["form"], active="")
        stale = form_data(self.b.get(url).context["form"], display_name="Tên từ biểu mẫu cũ")
        self.assertEqual(self.post(self.a, url, first).status_code, 302)
        saved = Employee.objects.filter(pk=employee.pk).values().get()
        for _ in range(2):
            self.assert_conflict(self.post(self.b, url, stale), "EMPLOYEE_EDIT_CONFLICT", url)
            self.assertEqual(Employee.objects.filter(pk=employee.pk).values().get(), saved)
        employee.refresh_from_db()
        self.assertFalse(employee.active)
        self.assert_assignment_rejected(employee, "EMPLOYEE_INACTIVE")

        refreshed = self.b.get(url)
        self.assertIn("no-store", refreshed["Cache-Control"])
        self.assertEqual(self.post(self.b, url, form_data(
            refreshed.context["form"], display_name="Tên sau tải lại",
        )).status_code, 302)
        employee.refresh_from_db()
        self.assertFalse(employee.active)
        self.assertEqual(employee.display_name, "Tên sau tải lại")

    def test_stale_profile_cannot_restore_removed_workplace(self):
        employee = Employee.objects.get(code="NV01")
        url = reverse("lichca:employee_edit", args=[employee.pk])
        first = form_data(self.a.get(url).context["form"], workplaces=[employee.home_branch_id])
        stale = form_data(self.b.get(url).context["form"], display_name="Không được ghi đè")
        self.assertEqual(self.post(self.a, url, first).status_code, 302)
        saved = Employee.objects.filter(pk=employee.pk).values().get()
        self.assert_conflict(self.post(self.b, url, stale), "EMPLOYEE_EDIT_CONFLICT", url)
        self.assertEqual(Employee.objects.filter(pk=employee.pk).values().get(), saved)
        self.assertEqual(list(employee.employeebranch_set.values_list("branch_id", flat=True)), [employee.home_branch_id])

    def test_stale_profile_cannot_restore_an_earlier_start_date(self):
        employee = Employee.objects.get(code="NV01")
        url = reverse("lichca:employee_edit", args=[employee.pk])
        first = form_data(self.a.get(url).context["form"], started_on="2026-11-24")
        stale = form_data(self.b.get(url).context["form"], display_name="Không được đổi ngày vào làm")
        self.assertEqual(self.post(self.a, url, first).status_code, 302)
        self.assert_conflict(self.post(self.b, url, stale), "EMPLOYEE_EDIT_CONFLICT", url)
        employee.refresh_from_db()
        self.assertEqual(employee.started_on, date(2026, 11, 24))
        self.assert_assignment_rejected(employee, "EMPLOYEE_NOT_STARTED")

    def test_missing_tampered_or_wrong_profile_state_is_rejected_by_form_and_service(self):
        employee = Employee.objects.get(code="NV01")
        evidence = employee.evidence_set.get(reference="NV01-GIAY_BEP")
        url = reverse("lichca:employee_edit", args=[employee.pk])
        opened = form_data(self.a.get(url).context["form"], active="", workplaces=[])
        saved = Employee.objects.filter(pk=employee.pk).values().get()
        workplaces = list(employee.employeebranch_set.values_list("branch_id", flat=True))
        tokens = [None, employee_edit_token(employee) + "x",
                  employee_edit_token(Employee.objects.get(code="NV05")), evidence_edit_token(evidence)]
        for token in tokens:
            with self.subTest(token=token):
                data = opened | {"expected_state": token}
                if token is None:
                    data.pop("expected_state")
                response = self.post(self.a, url, data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors)
                with self.assertRaises(ValidationError) as error:
                    save_employee(self.manager, **employee_values(employee, active=False, expected_state=token))
                self.assertEqual(error.exception.code, "EMPLOYEE_EDIT_CONFLICT")
                self.assertEqual(Employee.objects.filter(pk=employee.pk).values().get(), saved)
                self.assertEqual(list(employee.employeebranch_set.values_list("branch_id", flat=True)), workplaces)

    def test_stale_evidence_cannot_restore_expiry_or_replace_verifier_and_fresh_form_can_save(self):
        employee = Employee.objects.get(code="NV01")
        evidence = employee.evidence_set.get(reference="NV01-GIAY_BEP")
        url = reverse("lichca:evidence_edit", args=[employee.pk, evidence.pk])
        self.a.force_login(self.second_manager)
        first = form_data(self.a.get(url).context["form"], valid_until="2026-11-22")
        stale = form_data(self.b.get(url).context["form"], issued_on="2026-11-19")
        self.assertEqual(self.post(self.a, url, first).status_code, 302)
        saved = Evidence.objects.filter(pk=evidence.pk).values().get()
        for _ in range(2):
            self.assert_conflict(self.post(self.b, url, stale), "EVIDENCE_EDIT_CONFLICT", url)
            self.assertEqual(Evidence.objects.filter(pk=evidence.pk).values().get(), saved)
        evidence.refresh_from_db()
        self.assertEqual(evidence.valid_until, date(2026, 11, 22))
        self.assertEqual(evidence.verified_by_id, self.second_manager.pk)
        self.assert_assignment_rejected(employee, "DOCUMENT_EXPIRED")

        refreshed = self.b.get(url)
        self.assertIn("no-store", refreshed["Cache-Control"])
        self.assertEqual(self.post(self.b, url, form_data(
            refreshed.context["form"], issued_on="2026-11-19",
        )).status_code, 302)
        evidence.refresh_from_db()
        self.assertEqual(evidence.valid_until, date(2026, 11, 22))
        self.assertEqual(evidence.issued_on, date(2026, 11, 19))
        self.assertEqual(evidence.verified_by_id, self.manager.pk)

    def test_stale_evidence_detects_a_change_only_to_verifier(self):
        employee = Employee.objects.get(code="NV01")
        evidence = employee.evidence_set.get(reference="NV01-GIAY_BEP")
        url = reverse("lichca:evidence_edit", args=[employee.pk, evidence.pk])
        self.a.force_login(self.second_manager)
        first = form_data(self.a.get(url).context["form"])
        stale = form_data(self.b.get(url).context["form"], issued_on="2026-11-19")
        self.assertEqual(self.post(self.a, url, first).status_code, 302)
        saved = Evidence.objects.filter(pk=evidence.pk).values().get()
        self.assertEqual(saved["verified_by_id"], self.second_manager.pk)
        self.assert_conflict(self.post(self.b, url, stale), "EVIDENCE_EDIT_CONFLICT", url)
        self.assertEqual(Evidence.objects.filter(pk=evidence.pk).values().get(), saved)

    def test_missing_tampered_or_wrong_evidence_state_is_rejected_by_form_and_service(self):
        employee = Employee.objects.get(code="NV01")
        evidence = employee.evidence_set.get(reference="NV01-GIAY_BEP")
        url = reverse("lichca:evidence_edit", args=[employee.pk, evidence.pk])
        opened = form_data(self.a.get(url).context["form"], valid_until="2026-11-22")
        saved = Evidence.objects.filter(pk=evidence.pk).values().get()
        tokens = [None, evidence_edit_token(evidence) + "x",
                  evidence_edit_token(employee.evidence_set.exclude(pk=evidence.pk).first()),
                  evidence_edit_token(Evidence.objects.get(reference="NV02-GIAY_BEP")),
                  employee_edit_token(employee)]
        for token in tokens:
            with self.subTest(token=token):
                data = opened | {"expected_state": token}
                if token is None:
                    data.pop("expected_state")
                response = self.post(self.a, url, data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors)
                with self.assertRaises(ValidationError) as error:
                    save_evidence(self.manager, employee.pk, **evidence_values(
                        evidence, valid_until=date(2026, 11, 22), expected_state=token,
                    ))
                self.assertEqual(error.exception.code, "EVIDENCE_EDIT_CONFLICT")
                self.assertEqual(Evidence.objects.filter(pk=evidence.pk).values().get(), saved)

    def test_invalid_retry_keeps_original_snapshot_for_both_forms(self):
        employee = Employee.objects.get(code="NV05")
        evidence = Evidence.objects.get(reference="NV01-GIAY_BEP")
        cases = [
            (reverse("lichca:employee_edit", args=[employee.pk]),
             {"display_name": ""}, {"active": ""}, {"display_name": "Tên sau sửa lỗi nhập"},
             "EMPLOYEE_EDIT_CONFLICT"),
            (reverse("lichca:evidence_edit", args=[evidence.employee_id, evidence.pk]),
             {"issued_on": "not-a-date"}, {"valid_until": "2026-11-22"}, {"issued_on": "2026-11-19"},
             "EVIDENCE_EDIT_CONFLICT"),
        ]
        for url, invalid_change, other_change, correction, code in cases:
            with self.subTest(code=code):
                opened = form_data(self.a.get(url).context["form"])
                other = form_data(self.b.get(url).context["form"], **other_change)
                invalid = self.post(self.a, url, opened | invalid_change)
                self.assertTrue(invalid.context["form"].errors)
                self.assertEqual(invalid.context["form"]["expected_state"].value(), opened["expected_state"])
                self.assertEqual(self.post(self.b, url, other).status_code, 302)
                self.assert_conflict(self.post(self.a, url, form_data(
                    invalid.context["form"], **correction,
                )), code, url)
        employee.refresh_from_db()
        evidence.refresh_from_db()
        self.assertFalse(employee.active)
        self.assertEqual(evidence.valid_until, date(2026, 11, 22))

    def test_both_edit_forms_require_csrf_even_with_valid_state(self):
        employee = Employee.objects.get(code="NV01")
        evidence = employee.evidence_set.get(reference="NV01-GIAY_BEP")
        cases = [
            (reverse("lichca:employee_edit", args=[employee.pk]), {"active": ""}),
            (reverse("lichca:evidence_edit", args=[employee.pk, evidence.pk]), {"valid_until": "2026-11-22"}),
        ]
        for url, changes in cases:
            with self.subTest(url=url):
                data = form_data(self.a.get(url).context["form"], **changes)
                self.assertEqual(self.a.post(url, data).status_code, 403)
        employee.refresh_from_db()
        evidence.refresh_from_db()
        self.assertTrue(employee.active)
        self.assertEqual(evidence.valid_until, date(2026, 12, 31))

    def test_open_ended_training_can_be_edited_with_a_current_snapshot(self):
        evidence = Evidence.objects.get(employee__code="NV01", evidence_type__code="IFSG_DAU")
        self.assertIsNone(evidence.valid_until)
        url = reverse("lichca:evidence_edit", args=[evidence.employee_id, evidence.pk])
        data = form_data(self.a.get(url).context["form"], issued_on="2026-11-19")
        self.assertEqual(self.post(self.a, url, data).status_code, 302)
        evidence.refresh_from_db()
        self.assertIsNone(evidence.valid_until)
        self.assertEqual(evidence.issued_on, date(2026, 11, 19))


class ConcurrentProfileConflictTests(TransactionTestCase):
    def setUp(self):
        ScheduleGate.objects.get_or_create(id=1)
        self.manager, self.shift = seed_ca01()

    def test_two_sql_sessions_edit_one_employee_snapshot_only_once(self):
        employee = Employee.objects.get(code="NV05")
        token = employee_edit_token(employee)
        values = employee_values(employee)
        starting_line = Barrier(2, timeout=15)

        def save(name):
            try:
                actor = get_user_model().objects.get(pk=self.manager.pk)
                starting_line.wait()
                save_employee(actor, **(values | {"display_name": name, "expected_state": token}))
                return "OK", name
            except ValidationError as error:
                return error.code, name
            finally:
                connections["default"].close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(save, ["Phiên A", "Phiên B"]))
        self.assertCountEqual([code for code, _ in results], ["OK", "EMPLOYEE_EDIT_CONFLICT"])
        employee.refresh_from_db()
        self.assertEqual(employee.display_name, next(name for code, name in results if code == "OK"))
        self.assertTrue(employee.active)
        self.assertEqual(list(employee.employeebranch_set.values_list("branch_id", flat=True)), [employee.home_branch_id])

    def test_two_sql_sessions_edit_one_evidence_snapshot_only_once(self):
        evidence = Evidence.objects.get(reference="NV01-GIAY_BEP")
        token = evidence_edit_token(evidence)
        values = evidence_values(evidence)
        starting_line = Barrier(2, timeout=15)

        def save(expiry):
            try:
                actor = get_user_model().objects.get(pk=self.manager.pk)
                starting_line.wait()
                save_evidence(actor, evidence.employee_id, **(values | {"valid_until": expiry, "expected_state": token}))
                return "OK", expiry
            except ValidationError as error:
                return error.code, expiry
            finally:
                connections["default"].close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(save, [date(2026, 11, 22), date(2026, 11, 30)]))
        self.assertCountEqual([code for code, _ in results], ["OK", "EVIDENCE_EDIT_CONFLICT"])
        evidence.refresh_from_db()
        self.assertEqual(evidence.valid_until, next(expiry for code, expiry in results if code == "OK"))
        self.assertEqual(evidence.verified_by_id, self.manager.pk)
