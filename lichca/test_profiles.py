from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from .test_support import call_command
from django.db import IntegrityError, connection
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .demo_dataset import default_manager
from .models import Branch, Employee, EmployeeBranch, Evidence, EvidenceType, ManagerBranch, ScheduleGate, Shift
from .services import save_employee, save_evidence
from .state_tokens import employee_edit_token, evidence_edit_token
from .test_assignments import employee_errors, make_hr, seed_ca01


def profile_data(employee=None, **changes):
    return {
        "code": employee.code if employee else "NV-MOI",
        "display_name": employee.display_name if employee else "Nhân viên mới",
        "home_branch": employee.home_branch_id if employee else Branch.objects.get(code="CN01").pk,
        "started_on": employee.started_on.isoformat() if employee else "2026-11-20",
        "first_food_activity_on": employee.first_food_activity_on.isoformat() if employee and employee.first_food_activity_on else "",
        "active": "on",
        "date_of_birth": employee.date_of_birth.isoformat() if employee and employee.date_of_birth else "1990-01-01",
        "night_worker": "on" if employee and employee.night_worker else "",
        "food_qualification_reference": employee.food_qualification_reference if employee else "",
        "tariff_reference": employee.tariff_reference if employee else "",
        **({"expected_state": employee_edit_token(employee)} if employee is not None else {}),
        **changes,
    }


def evidence_data(code, reference, *, evidence=None, **changes):
    return {
        "evidence_type": EvidenceType.objects.get(code=code).pk,
        "reference": reference,
        "issued_on": "2026-11-20",
        "valid_from": "2026-11-20",
        "valid_until": "2026-11-23",
        "issuer_kind": "EMPLOYER" if code == "IFSG_NHAC" else "HEALTH_AUTHORITY",
        "issuer_name": "Đơn vị mẫu đã xác minh",
        "participation_documented": "on",
        **({"expected_state": evidence_edit_token(evidence)} if evidence is not None else {}),
        **changes,
    }


class ProfileEvidenceFlowTests(TransactionTestCase):
    def setUp(self):
        ScheduleGate.objects.get_or_create(id=1)
        self.manager, self.shift = seed_ca01()
        self.hr = make_hr(self.shift.branch)
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.manager)
        self.hr_client = Client(enforce_csrf_checks=True)
        self.hr_client.force_login(self.hr)
        self.detail = reverse("lichca:shift_detail", args=[self.shift.pk])
        self.assign = reverse("lichca:shift_assign", args=[self.shift.pk])
        self.client.get(self.detail)

    def post(self, url, data, *, client=None):
        client = client if client is not None else self.client
        return client.post(url, {**data, "csrfmiddlewaretoken": client.cookies["csrftoken"].value})

    def assert_assigned_after_reload(self, code):
        response = self.post(self.assign, {"employee": code})
        self.assertRedirects(response, self.detail, fetch_redirect_response=False)
        connection.close()
        self.assertContains(self.client.get(self.detail), "1/2 người")
        self.assertEqual(list(self.shift.assignment_set.values_list("employee__code", flat=True)), [code])

    def test_t02_renew_kitchen_document_then_assign_nv02_without_overwriting_old_record(self):
        employee = Employee.objects.get(code="NV02")
        detail = reverse("lichca:employee_detail", args=[employee.pk])
        add = reverse("lichca:evidence_add", args=[employee.pk])
        response = self.post(self.assign, {"employee": employee.code})
        self.assertEqual(employee_errors(response), ["DOCUMENT_EXPIRED"])
        self.assertContains(response, "GIAY_BEP của NV02 hết hạn ngày 22/11/2026")
        self.assertContains(response, "0/2 người")
        self.assertFalse(self.shift.assignment_set.exists())

        self.assertContains(self.hr_client.get(detail), f'href="{add}"')
        self.assertContains(self.hr_client.get(add), "Thêm minh chứng")
        data = evidence_data("GIAY_BEP", "NV02-GIAY_BEP-GIAHAN", verified_by=self.manager.pk + 1)
        self.assertEqual(self.hr_client.post(add, data).status_code, 403)
        self.assertRedirects(self.post(add, data, client=self.hr_client), detail, fetch_redirect_response=False)
        connection.close()

        self.assertEqual(employee.evidence_set.get(reference="NV02-GIAY_BEP").valid_until, date(2026, 11, 22))
        renewed = employee.evidence_set.get(reference="NV02-GIAY_BEP-GIAHAN")
        self.assertEqual((renewed.valid_from, renewed.valid_until), (date(2026, 11, 20), date(2026, 11, 23)))
        self.assertEqual(renewed.verified_by_id, self.hr.pk)
        self.assertContains(self.client.get(detail), "NV02-GIAY_BEP-GIAHAN")
        self.assert_assigned_after_reload("NV02")

    def test_t03_add_refresher_evidence_then_assign_nv03_and_keep_initial_training(self):
        employee = Employee.objects.get(code="NV03")
        initial = employee.evidence_set.filter(evidence_type__code="IFSG_DAU").values()
        original = initial.get()
        detail = reverse("lichca:employee_detail", args=[employee.pk])
        add = reverse("lichca:evidence_add", args=[employee.pk])
        response = self.post(self.assign, {"employee": employee.code})
        self.assertEqual(employee_errors(response), ["EVIDENCE_MISSING"])
        self.assertContains(response, "NV03 thiếu minh chứng IFSG_NHAC")
        self.assertContains(response, "0/2 người")
        self.assertFalse(self.shift.assignment_set.exists())

        self.hr_client.get(add)
        self.assertRedirects(self.post(
            add, evidence_data("IFSG_NHAC", "NV03-IFSG_NHAC-MOI"), client=self.hr_client,
        ), detail, fetch_redirect_response=False)
        connection.close()
        self.assertEqual(initial.get(), original)
        refresher = employee.evidence_set.get(evidence_type__code="IFSG_NHAC")
        self.assertEqual(refresher.valid_until, date(2026, 11, 23))
        self.assertEqual(refresher.verified_by_id, self.hr.pk)
        self.assertContains(self.client.get(detail), "NV03-IFSG_NHAC-MOI")
        self.assert_assigned_after_reload("NV03")


class ProfileRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.hr = make_hr(cls.shift.branch)
        cls.cn02 = Branch.objects.get(code="CN02")
        cls.other_manager = get_user_model().objects.create_user(username="manager_cn02")
        ManagerBranch.objects.create(user=cls.other_manager, branch=cls.cn02)

    def setUp(self):
        self.client.force_login(self.hr)

    def test_create_and_edit_profile_sync_workplaces_and_keep_code(self):
        create = reverse("lichca:employee_create")
        self.assertContains(self.client.get(reverse("lichca:employee_list")), f'href="{create}"')
        response = self.client.post(create, profile_data(workplaces=[self.cn02.pk], user=self.other_manager.pk))
        employee = Employee.objects.get(code="NV-MOI")
        detail = reverse("lichca:employee_detail", args=[employee.pk])
        self.assertRedirects(response, detail)
        self.assertIsNone(employee.user_id)
        self.assertEqual(employee.started_on, date(2026, 11, 20))
        self.assertCountEqual(employee.employeebranch_set.values_list("branch__code", flat=True), ["CN01", "CN02"])

        response = self.client.post(create, profile_data())
        self.assertIn("code", response.context["form"].errors)
        self.assertEqual(Employee.objects.filter(code="NV-MOI").count(), 1)

        edit = reverse("lichca:employee_edit", args=[employee.pk])
        response = self.client.post(edit, profile_data(
            employee, code="NV-KHAC", display_name="Đã đổi tên", started_on="2026-11-21", active="", workplaces=[],
        ))
        self.assertRedirects(response, detail)
        employee.refresh_from_db()
        self.assertEqual((employee.code, employee.display_name), ("NV-MOI", "Đã đổi tên"))
        self.assertEqual(employee.started_on, date(2026, 11, 21))
        self.assertFalse(employee.active)
        self.assertEqual(list(employee.employeebranch_set.values_list("branch__code", flat=True)), ["CN01"])

    def test_t11_home_branch_scope_is_enforced_for_get_and_post(self):
        nv01 = Employee.objects.get(code="NV01")
        document = nv01.evidence_set.get(reference="NV01-GIAY_BEP")
        detail = reverse("lichca:employee_detail", args=[nv01.pk])
        edit = reverse("lichca:employee_edit", args=[nv01.pk])
        add = reverse("lichca:evidence_add", args=[nv01.pk])
        edit_document = reverse("lichca:evidence_edit", args=[nv01.pk, document.pk])
        self.client.force_login(self.other_manager)

        # A shared employee is visible as a candidate in CN02, with no write access to that profile.
        ca02 = Shift.objects.get(code="CA02")
        self.assertContains(self.client.get(reverse("lichca:shift_detail", args=[ca02.pk])), 'value="NV01"')
        self.assertEqual(self.client.get(detail).status_code, 404)
        for url, data in (
            (edit, profile_data(nv01, display_name="Wrong manager")),
            (add, evidence_data("GIAY_BEP", "OUTSIDE-SCOPE")),
            (edit_document, evidence_data("GIAY_BEP", document.reference, valid_until="2026-11-22")),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, data).status_code, 404)
        with self.assertRaises(PermissionDenied):
            save_evidence(
                self.other_manager, nv01.pk, evidence_type=document.evidence_type, reference="OUTSIDE-SCOPE",
                issued_on=document.issued_on, valid_from=document.valid_from, valid_until=document.valid_until,
            )
        self.assertFalse(Evidence.objects.filter(reference="OUTSIDE-SCOPE").exists())
        document.refresh_from_db()
        self.assertEqual(document.valid_until, date(2026, 12, 31))

    def test_t11_profile_update_to_inactive_blocks_assignment(self):
        nv05 = Employee.objects.get(code="NV05")
        edit = reverse("lichca:employee_edit", args=[nv05.pk])
        detail = reverse("lichca:employee_detail", args=[nv05.pk])
        self.assertRedirects(self.client.post(edit, profile_data(nv05, active="")), detail)
        self.client.force_login(self.manager)
        response = self.client.post(reverse("lichca:shift_assign", args=[self.shift.pk]), {"employee": "NV05"})

        self.assertEqual(employee_errors(response), ["EMPLOYEE_INACTIVE"])
        self.assertFalse(self.shift.assignment_set.exists())

    def test_home_branch_destination_is_scoped_and_profile_rollback_is_atomic(self):
        nv05 = Employee.objects.get(code="NV05")
        edit = reverse("lichca:employee_edit", args=[nv05.pk])
        response = self.client.post(edit, profile_data(nv05, home_branch=self.cn02.pk))
        self.assertIn("home_branch", response.context["form"].errors)
        response = self.client.post(reverse("lichca:employee_create"), profile_data(home_branch=self.cn02.pk))
        self.assertIn("home_branch", response.context["form"].errors)
        self.assertFalse(Employee.objects.filter(code="NV-MOI").exists())

        with patch.object(EmployeeBranch, "save", side_effect=IntegrityError("Workplace write failure")):
            with self.assertRaises(IntegrityError):
                save_employee(
                    self.hr, employee_id=nv05.pk, code=nv05.code, display_name="Must roll back",
                    home_branch=nv05.home_branch, started_on=nv05.started_on, active=False, workplaces=[self.cn02],
                    expected_state=employee_edit_token(nv05),
                )
        original_name = nv05.display_name
        nv05.refresh_from_db()
        self.assertEqual(nv05.display_name, original_name)
        self.assertTrue(nv05.active)
        self.assertEqual(list(nv05.employeebranch_set.values_list("branch__code", flat=True)), ["CN01"])

    def test_evidence_requires_applicable_expiry_and_a_new_reference_for_renewals(self):
        nv02 = Employee.objects.get(code="NV02")
        add = reverse("lichca:evidence_add", args=[nv02.pk])
        for expiry in ("", "2026-11-19"):
            with self.subTest(expiry=expiry):
                response = self.client.post(add, evidence_data("GIAY_BEP", "NV02-INVALID", valid_until=expiry))
                self.assertIn("valid_until", response.context["form"].errors)
                self.assertFalse(Evidence.objects.filter(reference="NV02-INVALID").exists())

        response = self.client.post(add, evidence_data("GIAY_BEP", "NV02-GIAY_BEP"))
        self.assertIn("reference", response.context["form"].errors)
        self.assertEqual(nv02.evidence_set.get(reference="NV02-GIAY_BEP").valid_until, date(2026, 11, 22))

    def test_edit_requires_the_evidence_to_belong_to_the_profile(self):
        nv01 = Employee.objects.get(code="NV01")
        original = Evidence.objects.get(reference="NV02-GIAY_BEP")
        cross_target = reverse("lichca:evidence_edit", args=[nv01.pk, original.pk])
        self.assertEqual(self.client.get(cross_target).status_code, 404)
        self.assertEqual(self.client.post(cross_target, evidence_data("GIAY_BEP", original.reference)).status_code, 404)
        original.refresh_from_db()
        self.assertEqual(original.employee.code, "NV02")
        self.assertEqual(original.valid_until, date(2026, 11, 22))

    def test_web_startup_keeps_profile_and_evidence_changes_after_home_branch_transfer(self):
        ManagerBranch.objects.create(user=self.hr, branch=self.cn02, role=ManagerBranch.Role.MANAGER)
        nv01 = Employee.objects.get(code="NV01")
        detail = reverse("lichca:employee_detail", args=[nv01.pk])
        edit = reverse("lichca:employee_edit", args=[nv01.pk])
        self.assertRedirects(self.client.post(edit, profile_data(
            nv01, home_branch=self.cn02.pk, display_name="Tên đã cập nhật", workplaces=[],
        )), detail)

        other_hr = make_hr(self.cn02, username="hr_cn02")
        self.client.force_login(other_hr)
        evidence = nv01.evidence_set.get(reference="NV01-GIAY_BEP")
        edit_evidence = reverse("lichca:evidence_edit", args=[nv01.pk, evidence.pk])
        self.assertRedirects(self.client.post(edit_evidence, evidence_data(
            "GIAY_BEP", "ignored-change", evidence=evidence,
        )), detail)
        self.assertEqual(default_manager(), self.manager.username)
        output = StringIO()
        call_command("seed_demo", manager=self.manager.username, allow_profile_edits=True, stdout=output)

        self.assertIn("Created 0 records", output.getvalue())
        nv01.refresh_from_db()
        self.assertEqual(nv01.home_branch_id, self.cn02.pk)
        self.assertEqual(nv01.display_name, "Tên đã cập nhật")
        self.assertEqual(list(nv01.employeebranch_set.values_list("branch__code", flat=True)), ["CN02"])
        evidence.refresh_from_db()
        self.assertEqual(evidence.reference, "NV01-GIAY_BEP")
        self.assertEqual(evidence.valid_until, date(2026, 11, 23))
        self.assertEqual(evidence.verified_by_id, other_hr.pk)
