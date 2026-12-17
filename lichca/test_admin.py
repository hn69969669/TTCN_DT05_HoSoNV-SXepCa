from io import StringIO

from django.apps import apps
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from .test_support import call_command
from django.test import Client, TestCase
from django.urls import NoReverseMatch, reverse

from .models import Employee, Evidence, ScheduleGate, Shift


# The technical admin is a read-only catalog, not an alternate business UI.
TECHNICAL_ADMIN_MODELS = {
    "assignment", "averagingperiod", "branch", "compensationdebt", "employee",
    "employeebranch", "evidence", "evidencesubmission", "evidencetype", "externalwork",
    "managerbranch", "openshiftclaim", "position", "positionrequirement", "protectedrest",
    "schedulegate", "shift", "shiftbreak", "shiftevent", "sundaybaseline", "swaprequest",
}
PRIVATE_WORKFLOW_MODELS = {
    "employeeavailability", "employeenotification", "employeeposition", "leaverequest",
    "shiftbatchreceipt", "staffingfloor",
}


def technical_admin_models():
    return [
        model for model in apps.get_app_config("lichca").get_models()
        if model._meta.model_name in TECHNICAL_ADMIN_MODELS
    ]


def admin_url(model, action, obj=None):
    return reverse(f"admin:lichca_{model._meta.model_name}_{action}", args=[obj.pk] if obj else [])


class TechnicalAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(pk=1)
        call_command("seed_demo", full=True, stdout=StringIO())
        cls.technician = get_user_model().objects.create_superuser("technical_admin", password=None)

    def test_technical_registry_exposes_only_the_reviewed_read_only_tables(self):
        models = {model._meta.model_name: model for model in apps.get_app_config("lichca").get_models()}
        self.assertSetEqual(set(models), TECHNICAL_ADMIN_MODELS | PRIVATE_WORKFLOW_MODELS)
        self.assertSetEqual(
            {name for name, model in models.items() if admin.site.is_registered(model)},
            TECHNICAL_ADMIN_MODELS,
        )
        for name in PRIVATE_WORKFLOW_MODELS:
            with self.subTest(model=name), self.assertRaises(NoReverseMatch):
                admin_url(models[name], "changelist")

    def test_every_model_has_readable_list_and_detail_and_rejects_writes(self):
        self.client.force_login(self.technician)
        for model in technical_admin_models():
            with self.subTest(model=model.__name__):
                listing = admin_url(model, "changelist")
                response = self.client.get(listing)
                self.assertEqual(response.status_code, 200)
                if not response.context["cl"].result_list:
                    self.assertEqual(self.client.post(admin_url(model, "add"), {}).status_code, 403)
                    continue
                obj = response.context["cl"].result_list[0]
                detail = admin_url(model, "change", obj)
                self.assertContains(response, detail)
                self.assertEqual(self.client.get(detail).status_code, 200)
                for url in (admin_url(model, "add"), detail, admin_url(model, "delete", obj)):
                    self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
                self.client.post(listing, {"action": "delete_selected", "_selected_action": obj.pk, "post": "yes"})
                self.assertTrue(model.objects.filter(pk=obj.pk).exists())

    def test_searches_employee_code_document_expiry_and_shift_status(self):
        self.client.force_login(self.technician)

        def search(model, code):
            response = self.client.get(admin_url(model, "changelist"), {"q": code})
            return response.context["cl"].result_list

        self.assertEqual(list(search(Employee, "NV02").values_list("code", flat=True)), ["NV02"])
        records = search(Evidence, "NV02")
        self.assertTrue(records.filter(evidence_type__code="GIAY_BEP", valid_until="2026-11-22").exists())
        self.assertFalse(records.exclude(employee__code="NV02").exists())
        shifts = self.client.get(admin_url(Shift, "changelist"), {"q": "CA01"})
        self.assertContains(shifts, "0/2")
        self.assertEqual(list(shifts.context["cl"].result_list.values_list("status", flat=True)), [Shift.Status.DRAFT])

    def test_business_accounts_and_staff_with_model_permissions_cannot_browse_other_branches(self):
        detail = admin_url(Employee, "change", Employee.objects.get(code="NV02"))
        listing = admin_url(Shift, "changelist")
        for username in ("quanly02", "demo_nv01"):
            self.client.force_login(get_user_model().objects.get(username=username))
            self.assertEqual(self.client.get(listing).status_code, 302)
            self.assertEqual(self.client.get(detail).status_code, 302)

        manager = get_user_model().objects.get(username="quanly02")
        manager.is_staff = True
        manager.save(update_fields=["is_staff"])
        manager.user_permissions.add(*Permission.objects.filter(content_type__app_label="lichca"))
        self.client.force_login(manager)
        self.assertNotContains(self.client.get(reverse("admin:index")), listing)
        for url in (detail, listing):
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url, {"active": ""}).status_code, 403)
        self.assertTrue(Employee.objects.get(code="NV02").active)

    def test_technical_staff_can_only_open_explicitly_permitted_tables(self):
        staff = get_user_model().objects.create_user("tra_cuu", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(content_type__app_label="lichca", codename="view_shift"))
        self.client.force_login(staff)
        self.assertContains(self.client.get(admin_url(Shift, "changelist")), "CA01")
        shift_url = admin_url(Shift, "change", Shift.objects.get(code="CA01"))
        self.assertEqual(self.client.get(shift_url).status_code, 200)
        self.assertEqual(self.client.post(shift_url, {"required_count": 10}).status_code, 403)
        self.assertEqual(self.client.get(admin_url(Employee, "changelist")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:auth_user_changelist")).status_code, 403)

        employee = Employee.objects.get(code="NV02")
        employee.user = staff
        employee.save(update_fields=["user"])
        self.assertEqual(self.client.get(shift_url).status_code, 403)

    def test_dashboard_groups_only_the_tables_authorized_for_this_account(self):
        staff = get_user_model().objects.create_user("admin_ui_reader", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(content_type__app_label="lichca", codename="view_shift"))
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "admin/index.html")
        self.assertContains(response, 'id="group-schedule"')
        self.assertContains(response, admin_url(Shift, "changelist"), count=2)
        self.assertNotContains(response, admin_url(Employee, "changelist"))
        self.assertNotContains(response, reverse("admin:auth_user_changelist"))
        self.assertNotContains(response, 'id="group-people"')
        self.assertNotContains(response, 'id="group-auth"')

        staff.user_permissions.clear()
        empty = self.client.get(reverse("admin:index"))
        self.assertContains(empty, "Chưa có bảng dữ liệu được cấp quyền")
        self.assertNotContains(empty, admin_url(Shift, "changelist"))

    def test_dashboard_keeps_all_registered_tables_and_account_forms(self):
        self.client.force_login(self.technician)
        response = self.client.get(reverse("admin:index"))
        for model in technical_admin_models():
            self.assertContains(response, admin_url(model, "changelist"), count=2)
            self.assertNotContains(response, admin_url(model, "add"))
        self.assertContains(response, reverse("admin:auth_user_changelist"))
        self.assertContains(response, reverse("admin:auth_group_changelist"))
        for url in (reverse("admin:auth_user_add"), reverse("admin:auth_group_add"),
                    reverse("admin:password_change"), reverse("admin:app_list", args=["lichca"])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_custom_login_keeps_csrf_errors_and_safe_redirects(self):
        self.technician.set_password("dt05-test-admin-password")
        self.technician.save(update_fields=["password"])
        client = Client(enforce_csrf_checks=True)
        target = admin_url(Shift, "changelist")
        response = client.get(reverse("admin:login"), {"next": target})
        self.assertContains(response, "Đăng nhập quản trị")
        self.assertContains(response, reverse("lichca:login"))
        self.assertContains(response, f'name="next" value="{target}"')
        payload = {"username": self.technician.username, "password": "wrong", "next": target}
        self.assertEqual(client.post(reverse("admin:login"), payload).status_code, 403)
        payload["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        failed = client.post(reverse("admin:login"), payload)
        self.assertEqual(failed.status_code, 200)
        self.assertTrue(failed.context["form"].non_field_errors())
        self.assertContains(failed, "errornote")
        payload.update(password="dt05-test-admin-password", next="https://example.invalid/admin/")
        accepted = client.post(reverse("admin:login"), payload)
        self.assertRedirects(accepted, reverse("lichca:home"))
        logged_out = client.post(reverse("admin:logout"), {
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        })
        self.assertEqual(logged_out.status_code, 200)
        self.assertFalse(client.session.get("_auth_user_id"))
