"""Small backend-portable smoke suite (no scheduling writes or SQL lock stubs)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Branch, ManagerBranch, ScheduleGate


class DjangoSmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.first_branch = Branch.objects.create(code="CI-1", name="Chi nhánh kiểm tra A", federal_state="BE")
        cls.second_branch = Branch.objects.create(code="CI-2", name="Chi nhánh kiểm tra B", federal_state="BE")
        cls.manager = get_user_model().objects.create_user("ci_branch_manager")
        ManagerBranch.objects.create(user=cls.manager, branch=cls.first_branch)

    def test_fresh_schema_contains_schedule_gate(self):
        self.assertTrue(ScheduleGate.objects.filter(pk=1).exists())

    def test_public_home_login_and_protected_timetable(self):
        self.assertEqual(self.client.get(reverse("lichca:home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("lichca:login")).status_code, 200)
        timetable = reverse("lichca:timetable")
        self.assertRedirects(self.client.get(timetable), f"{reverse('lichca:login')}?next={timetable}")

    def test_manager_only_sees_assigned_branch(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("lichca:timetable"), {"chi_nhanh": self.second_branch.pk})
        self.assertContains(response, self.first_branch.name)
        self.assertNotContains(response, self.second_branch.name)
        self.assertEqual(self.client.get(reverse("lichca:admin_accounts")).status_code, 403)
