"""Personal swap access must survive an additional role at another branch."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Branch, ManagerBranch, SwapRequest
from .services import request_swap
from .test_schedule_ux import NOW, prepare_swap


class CombinedRoleSwapAccessTests(TestCase):
    def setUp(self):
        clock = patch("lichca.services.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)
        self.manager, self.a, self.b, self.sender, self.partner = prepare_swap()
        self.swap = request_swap(self.sender, self.a.public_code, self.b.public_code)
        self.other_branch = Branch.objects.get(code="CN02")
        self.detail = reverse("lichca:swap_detail", args=[self.swap.pk])

    def add_other_role(self, user):
        return ManagerBranch.objects.create(user=user, branch=self.other_branch)

    def test_sender_can_read_own_request_with_role_at_another_branch(self):
        membership = self.add_other_role(self.sender)
        self.client.force_login(self.sender)
        for role in (ManagerBranch.Role.MANAGER, ManagerBranch.Role.OPERATIONS):
            with self.subTest(role=role):
                membership.role = role
                membership.save(update_fields=["role"])
                response = self.client.get(self.detail)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(response.context["manager"])
                self.assertFalse(response.context["can_respond"])
                denied = self.client.post(reverse("lichca:swap_decide", args=[self.swap.pk]), {"action": "approve"})
                self.assertEqual(denied.status_code, 404)
        self.swap.refresh_from_db()
        self.assertEqual(self.swap.status, SwapRequest.Status.WAITING_PARTNER)

    def test_partner_can_open_and_answer_own_request_with_other_branch_role(self):
        self.add_other_role(self.partner)
        self.client.force_login(self.partner)
        response = self.client.get(self.detail)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["manager"])
        self.assertTrue(response.context["can_respond"])
        response = self.client.post(reverse("lichca:swap_respond", args=[self.swap.pk]), {"action": "accept"}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.swap.refresh_from_db()
        self.assertEqual(self.swap.status, SwapRequest.Status.PENDING)
        self.a.refresh_from_db()
        self.b.refresh_from_db()
        self.assertEqual((self.a.employee.code, self.b.employee.code), ("NV01", "NV04"))

    def test_unrelated_other_branch_manager_still_cannot_read_or_respond(self):
        stranger = get_user_model().objects.create_user(username="unrelated_cn02")
        self.add_other_role(stranger)
        self.client.force_login(stranger)
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.assertEqual(self.client.post(reverse("lichca:swap_respond", args=[self.swap.pk]), {"action": "accept"}).status_code, 404)
        self.swap.refresh_from_db()
        self.assertIsNone(self.swap.partner_responded_at)
