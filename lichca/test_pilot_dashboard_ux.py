from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Branch, Employee, ManagerBranch


class PilotDashboardNavigationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        branch = Branch.objects.create(code="UX-PILOT", name="Nhà hàng thử", federal_state="BE")
        cls.manager = users.create_user(username="pilot_manager")
        cls.employee = users.create_user(username="pilot_employee")
        cls.tech = users.create_user(username="pilot_technical", is_superuser=True, is_staff=True)
        ManagerBranch.objects.create(user=cls.manager, branch=branch, role=ManagerBranch.Role.MANAGER)
        Employee.objects.create(
            code="PILOT-NV", display_name="Nhân viên ca thử", user=cls.employee,
            home_branch=branch, started_on=date(2020, 1, 1),
        )

    def open_home(self, actor):
        self.client.force_login(actor)
        return self.client.get(reverse("lichca:home"))

    def test_manager_discovers_handover_and_staffing_in_home_and_navigation(self):
        page = self.open_home(self.manager)
        self.assertContains(page, 'aria-label="Kiểm tra vận hành"')
        self.assertContains(page, "Thay đổi ca trong 24 giờ tới")
        for route in ("staffing_dashboard", "managed_shift_notice_queue"):
            self.assertContains(page, f'href="{reverse(f"lichca:{route}")}"', count=2)
        self.assertNotContains(page, 'aria-label="Thao tác nhanh cho nhân viên"')

    def test_employee_has_direct_shift_actions_even_without_upcoming_shifts(self):
        page = self.open_home(self.employee)
        self.assertContains(page, 'aria-label="Thao tác nhanh cho nhân viên"')
        self.assertContains(page, "Chưa có ca sắp tới")
        for route in ("personal_schedule", "my_shift_notices", "open_shifts", "my_availability", "my_leaves"):
            self.assertContains(page, f'href="{reverse(f"lichca:{route}")}')
        self.assertNotContains(page, 'aria-label="Kiểm tra vận hành"')
        for route in ("staffing_dashboard", "managed_shift_notice_queue"):
            self.assertNotContains(page, f'href="{reverse(f"lichca:{route}")}"')

    def test_technical_setup_account_does_not_see_operational_links(self):
        page = self.open_home(self.tech)
        self.assertContains(page, "Quản lý tài khoản")
        self.assertNotContains(page, 'aria-label="Kiểm tra vận hành"')
        for route in ("staffing_dashboard", "managed_shift_notice_queue"):
            self.assertNotContains(page, f'href="{reverse(f"lichca:{route}")}"')
