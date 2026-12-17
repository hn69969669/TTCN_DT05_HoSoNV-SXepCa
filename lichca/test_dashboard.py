from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from .test_support import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Branch, Employee, EvidenceType, ManagerBranch, ScheduleGate
from .services import save_evidence


class DashboardAndEvidenceAlertTests(TestCase):
    def setUp(self):
        ScheduleGate.objects.get_or_create(id=1)
        User = get_user_model()
        self.pw = "dash-test-pw"
        self.manager = User.objects.create_user(username="mgr_cn01_dash", password=self.pw)
        call_command("seed_demo", manager=self.manager.username, stdout=StringIO())
        self.other_manager = User.objects.create_user(username="mgr_cn02_dash", password=self.pw)
        ManagerBranch.objects.create(user=self.other_manager, branch=Branch.objects.get(code="CN02"))

        self.nv02 = Employee.objects.get(code="NV02")
        self.user_nv02 = User.objects.create_user(username="user_nv02_dash", password=self.pw)
        self.nv02.user = self.user_nv02
        self.nv02.save(update_fields=["user"])
        self.hr = User.objects.create_user(username="hr_cn01_dash")
        ManagerBranch.objects.create(user=self.hr, branch=Branch.objects.get(code="CN01"), role=ManagerBranch.Role.MANAGER)

    def test_manager_and_employee_see_scoped_evidence_alerts_until_renewed(self):
        mgr_client = Client()
        mgr_client.force_login(self.manager)
        other_client = Client()
        other_client.force_login(self.other_manager)
        emp_client = Client()
        emp_client.force_login(self.user_nv02)

        with patch("lichca.services.timezone", wraps=timezone) as s_clock, patch(
            "lichca.views.timezone", wraps=timezone
        ) as v_clock:
            s_clock.localdate.return_value = date(2026, 11, 27)
            v_clock.localdate.return_value = date(2026, 11, 27)

            # Quản lý CN01 thấy cảnh báo NV02 hết hạn GIAY_BEP trên trang chủ, nhân sự và chi tiết
            home_resp = mgr_client.get(reverse("lichca:home"))
            self.assertContains(home_resp, "Việc cần theo dõi tại chi nhánh")
            self.assertContains(home_resp, "NV02")
            self.assertContains(home_resp, "Đã hết hạn (22/11/2026)")

            list_resp = mgr_client.get(reverse("lichca:employee_list"))
            self.assertContains(list_resp, "1 hết hạn")

            detail_resp = mgr_client.get(reverse("lichca:employee_detail", args=[self.nv02.pk]))
            self.assertContains(detail_resp, "Chứng từ cần cập nhật")
            self.assertContains(detail_resp, 'role="alert"')
            self.assertContains(detail_resp, "NV02-GIAY_BEP")
            self.assertIn(
                ("NV02-GIAY_BEP", "EXPIRED"),
                [(item["record"].reference, item["code"]) for item in detail_resp.context["alerts"]],
            )
            self.assertContains(detail_resp, "Đã hết hạn (22/11/2026)")

            # Quản lý CN02 không thấy cảnh báo của NV02 (thuộc CN01)
            other_home = other_client.get(reverse("lichca:home"))
            self.assertNotContains(other_home, "NV02")

            # Nhân viên NV02 thấy cảnh báo cá nhân của chính mình
            emp_home = emp_client.get(reverse("lichca:home"))
            self.assertContains(emp_home, "Chứng từ cá nhân cần chú ý")
            self.assertContains(emp_home, "Đã hết hạn (22/11/2026)")

            # Sau khi gia hạn GIAY_BEP qua ngưỡng 30 ngày, cảnh báo biến mất nhưng lịch sử vẫn giữ
            save_evidence(
                self.hr,
                self.nv02.pk,
                evidence_type=EvidenceType.objects.get(code="GIAY_BEP"),
                issued_on=date(2026, 11, 27),
                valid_from=date(2026, 11, 27),
                valid_until=date(2027, 11, 27),
                reference="NV02-GIAY_BEP-RENEW",
            )
            renewed_home = mgr_client.get(reverse("lichca:home"))
            self.assertNotContains(renewed_home, "NV02")
            renewed_detail = mgr_client.get(reverse("lichca:employee_detail", args=[self.nv02.pk]))
            self.assertNotContains(renewed_detail, "Chứng từ cần cập nhật")
            self.assertEqual(renewed_detail.context["alerts"], [])
            self.assertTrue(self.nv02.evidence_set.filter(reference="NV02-GIAY_BEP").exists())
            self.assertContains(renewed_detail, "NV02-GIAY_BEP-RENEW")
            self.assertContains(renewed_detail, "Còn hiệu lực")
