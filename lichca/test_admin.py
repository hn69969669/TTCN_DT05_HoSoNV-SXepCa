from io import StringIO

from django.apps import apps
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from .test_support import call_command
from django.test import Client, TestCase
from django.urls import NoReverseMatch, reverse

from .models import Employee, Evidence, EvidenceSubmission, OpenShiftClaim, ScheduleGate, Shift, SwapRequest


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
                detail_page = self.client.get(detail)
                self.assertEqual(detail_page.status_code, 200)
                self.assertNotContains(detail_page, " object (")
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
        self.assertContains(response, 'id="nav-group-schedule"')
        self.assertContains(response, f'href="{admin_url(Shift, "changelist")}"', count=1)
        self.assertContains(response, "?status__exact=DRAFT", count=1)
        self.assertNotContains(response, "?status__exact=PENDING")
        self.assertNotContains(response, admin_url(Employee, "changelist"))
        self.assertNotContains(response, reverse("admin:auth_user_changelist"))
        self.assertNotContains(response, 'id="nav-group-people"')
        self.assertNotContains(response, 'id="nav-group-auth"')

        staff.user_permissions.clear()
        empty = self.client.get(reverse("admin:index"))
        self.assertContains(empty, "Chưa có bảng dữ liệu được cấp quyền")
        self.assertNotContains(empty, admin_url(Shift, "changelist"))

    def test_dashboard_keeps_all_registered_tables_and_account_forms(self):
        self.client.force_login(self.technician)
        response = self.client.get(reverse("admin:index"))
        for model in technical_admin_models():
            self.assertContains(response, f'href="{admin_url(model, "changelist")}"', count=1)
            self.assertNotContains(response, admin_url(model, "add"))
        self.assertContains(response, reverse("admin:auth_user_changelist"))
        self.assertContains(response, reverse("admin:auth_group_changelist"))
        for url in (reverse("admin:auth_user_add"), reverse("admin:auth_group_add"),
                    reverse("admin:password_change"), reverse("admin:app_list", args=["lichca"])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_dashboard_counts_only_the_records_shown_by_its_links(self):
        self.client.force_login(self.technician)
        page = self.client.get(reverse("admin:index"))
        self.assertNotContains(page, "Dữ liệu khác")
        self.assertNotContains(page, "dt05-model-groups")
        self.assertNotContains(page, "Toggle theme")
        self.assertContains(page, "Giao diện: Tự động")
        self.assertContains(page, "Đề nghị nhận ca mở")
        self.assertContains(page, "Kỳ tính giờ bình quân")
        self.assertContains(page, "Nghĩa vụ nghỉ bù")
        self.assertContains(page, "Khoảng nghỉ bảo vệ")
        self.assertContains(page, "Giờ làm nơi khác")
        rows = page.context["overview"]
        expected = ((Shift, "DRAFT"), (EvidenceSubmission, "PENDING"),
                    (SwapRequest, "PENDING"), (OpenShiftClaim, "PENDING"))
        self.assertEqual(len(rows), len(expected))
        for row, (model, status) in zip(rows, expected):
            with self.subTest(model=model.__name__):
                self.assertEqual(row["url"], admin_url(model, "changelist") + "?status__exact=" + status)
                self.assertContains(page, f'href="{row["url"]}"', count=1)
                target = self.client.get(row["url"])
                self.assertEqual(target.status_code, 200)
                self.assertContains(target, "Bộ lọc")
                self.assertNotContains(target, "Show counts")
                self.assertContains(target, "bản ghi")
                self.assertEqual(row["total"], model.objects.count())
                self.assertEqual(row["matching"], model.objects.filter(status=status).count())
                self.assertEqual(row["matching"], target.context["cl"].result_count)
                self.assertFalse(target.context["cl"].queryset.exclude(status=status).exists())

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


class TechnicalDashboardAccessTests(TestCase):
    def test_no_data_is_different_from_no_permission(self):
        reader = get_user_model().objects.create_user("admin_reader", is_staff=True)
        self.client.force_login(reader)
        url = reverse("admin:index")
        self.assertContains(self.client.get(url), "Chưa có bảng dữ liệu được cấp quyền")
        reader.user_permissions.add(Permission.objects.get(content_type__app_label="lichca", codename="view_shift"))
        response = self.client.get(url)
        self.assertContains(response, "Chưa có dữ liệu")
        self.assertNotContains(response, "Chưa có bảng dữ liệu được cấp quyền")
        self.assertNotContains(response, "Đơn đổi ca")
        self.assertNotContains(response, admin_url(Employee, "changelist"))

    def test_log_from_revoked_permission_is_not_shown_to_add_only_staff(self):
        staff = get_user_model().objects.create_user("add_only", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(content_type__app_label="auth", codename="add_group"))
        admin.models.LogEntry.objects.create(
            user=staff, content_type=ContentType.objects.get_for_model(Employee),
            object_id="1", object_repr="private-old-log", action_flag=admin.models.CHANGE,
        )
        self.client.force_login(staff)
        page = self.client.get(reverse("admin:index"))
        self.assertNotContains(page, "private-old-log")
        self.assertNotContains(page, "Trạng thái nghiệp vụ")
        self.assertContains(page, reverse("admin:auth_group_add"))
        self.assertNotContains(page, reverse("admin:auth_user_changelist"))
        self.assertNotContains(page, "Chưa có bảng dữ liệu được cấp quyền")
