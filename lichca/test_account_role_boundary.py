from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .access import is_admin, managed_branches
from .compliance_services import decide_open_claim
from .leave_services import decide_leave_request
from .models import (
    Assignment, Branch, Employee, EvidenceSubmission, EvidenceType, LeaveRequest, ManagerBranch,
    OpenShiftClaim, Position, ScheduleGate, Shift, SwapRequest,
)
from .profile_services import decide_evidence, review_token
from .services import decide_swap, save_evidence

User = get_user_model()


class TechnicalBusinessBoundaryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(id=1)
        cls.branch = Branch.objects.create(code="RB-1", name="Chi nhánh kiểm thử", federal_state="BE")
        cls.technical = User.objects.create_superuser("setup_operator")
        cls.business = User.objects.create_user("business_operator")
        cls.worker = User.objects.create_user("crew_member")
        ManagerBranch.objects.create(user=cls.business, branch=cls.branch, role=ManagerBranch.Role.ADMIN)

    def test_setup_account_can_provision_business_admin_without_technical_rights(self):
        self.client.force_login(self.technical)
        self.assertTrue(self.technical.is_staff and self.technical.is_superuser)
        self.assertFalse(is_admin(self.technical))
        self.assertFalse(managed_branches(self.technical).exists())
        response = self.client.post(reverse("lichca:admin_account_create"), {
            "username": "new_business_lead", "is_active": "on", "is_admin_role": "on",
            "password": "Crimson.Ladder7.Amber",
        })
        self.assertRedirects(response, reverse("lichca:admin_accounts"), fetch_redirect_response=False)
        account = User.objects.get(username="new_business_lead")
        self.assertTrue(is_admin(account))
        self.assertFalse(account.is_staff or account.is_superuser)
        self.assertTrue(managed_branches(account).filter(pk=self.branch.pk).exists())
        self.technical.refresh_from_db()
        self.assertTrue(self.technical.is_staff and self.technical.is_superuser)

    def test_operational_admin_can_edit_staff_but_not_setup_or_other_admins(self):
        self.client.force_login(self.business)
        listing = self.client.get(reverse("lichca:admin_accounts"))
        self.assertContains(listing, self.worker.username)
        self.assertNotContains(listing, self.technical.username)
        worker_edit = self.client.get(reverse("lichca:admin_account_edit", args=[self.worker.pk]))
        self.assertEqual(worker_edit.status_code, 200)
        self.assertNotIn("is_admin_role", worker_edit.context["form"].fields)
        self.assertEqual(self.client.get(reverse("lichca:admin_account_edit", args=[self.technical.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("lichca:admin_account_edit", args=[self.business.pk])).status_code, 403)

    def test_configured_password_policy_on_creation_and_reset(self):
        self.client.force_login(self.business)
        for url, name in (
            (reverse("lichca:admin_account_create"), "policy_new"),
            (reverse("lichca:admin_account_edit", args=[self.worker.pk]), self.worker.username),
        ):
            with self.subTest(url=url):
                response = self.client.post(url, {"username": name, "password": "123456789012", "is_active": "on"})
                self.assertEqual(response.status_code, 200)
                codes = {error.code for error in response.context["form"].errors.as_data()["password"]}
                self.assertIn("password_entirely_numeric", codes)
        self.assertFalse(User.objects.filter(username="policy_new").exists())
        self.worker.refresh_from_db()
        self.assertFalse(self.worker.has_usable_password())


class IndependentDecisionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(id=1)
        cls.branch = Branch.objects.create(code="RV-1", name="Chi nhánh kiểm thử", federal_state="BE")
        position = Position.objects.create(code="RV-POS", name="Vị trí kiểm thử")
        cls.manager = User.objects.create_user("review_manager")
        cls.partner = User.objects.create_user("review_partner")
        cls.reviewer = User.objects.create_user("review_independent")
        for user in (cls.manager, cls.partner, cls.reviewer):
            ManagerBranch.objects.create(user=user, branch=cls.branch)
        cls.employee = Employee.objects.create(
            code="RV-E1", display_name="Nhân viên một", home_branch=cls.branch, user=cls.manager,
            started_on=date(2026, 1, 1), date_of_birth=date(1990, 1, 1),
        )
        cls.partner_employee = Employee.objects.create(
            code="RV-E2", display_name="Nhân viên hai", home_branch=cls.branch, user=cls.partner,
            started_on=date(2026, 1, 1), date_of_birth=date(1991, 1, 1),
        )
        now = timezone.now()
        first, second = [
            Shift.objects.create(
                code=f"RV-S{day}", branch=cls.branch, position=position, required_count=1,
                start_at=now + timedelta(days=day), end_at=now + timedelta(days=day, hours=4),
                status=Shift.Status.PUBLISHED, published_at=now, published_by=cls.reviewer,
            )
            for day in (1, 2)
        ]
        cls.assignment = Assignment.objects.create(shift=first, employee=cls.employee)
        cls.partner_assignment = Assignment.objects.create(shift=second, employee=cls.partner_employee)
        open_shift = Shift.objects.create(
            code="RV-OPEN", branch=cls.branch, position=position, required_count=1,
            start_at=now + timedelta(days=3), end_at=now + timedelta(days=3, hours=4),
            status=Shift.Status.OPEN, published_at=now, published_by=cls.reviewer,
        )
        cls.leave = LeaveRequest.objects.create(assignment=cls.assignment, employee=cls.employee, reason="Lý do mẫu")
        cls.claim = OpenShiftClaim.objects.create(shift=open_shift, employee=cls.employee)
        cls.swap = SwapRequest.objects.create(
            assignment_a=cls.assignment, assignment_b=cls.partner_assignment,
            original_a_employee=cls.employee, original_b_employee=cls.partner_employee,
            created_by=cls.manager, partner_responded_by=cls.partner, partner_responded_at=now,
            status=SwapRequest.Status.PENDING,
        )
        cls.evidence_type = EvidenceType.objects.create(
            code="RV-DOC", name="Minh chứng kiểm thử", category=EvidenceType.Category.DOCUMENT, expiry_required=False,
        )
        cls.evidence = EvidenceSubmission.objects.create(
            employee=cls.employee, submitted_by=cls.manager, evidence_type=cls.evidence_type, issuer_name="Đơn vị mẫu",
            issued_on=date(2026, 1, 2), valid_from=date(2026, 1, 2), reference="RV-DOC-1",
        )

    def test_decision_routes_require_a_different_authorized_member(self):
        reason = "Cần bổ sung thông tin"
        operations = (
            (self.leave, lambda actor: decide_leave_request(actor, self.leave.pk, "reject", reason), "REJECTED"),
            (self.claim, lambda actor: decide_open_claim(actor, self.claim.pk, approve=False, reason=reason), "REJECTED"),
            (self.swap, lambda actor: decide_swap(actor, self.swap.pk, approve=False, reason=reason), "REJECTED"),
            (self.evidence, lambda actor: decide_evidence(
                actor, self.evidence.pk, action="return", expected_state=review_token(self.evidence), reason=reason,
            ), "RETURNED"),
        )
        for record, perform, expected_status in operations:
            with self.subTest(model=type(record).__name__):
                with self.assertRaises(PermissionDenied):
                    perform(self.manager)
                if record is self.swap:
                    with self.assertRaises(PermissionDenied):
                        perform(self.partner)
                record.refresh_from_db()
                self.assertEqual(record.status, "PENDING")
                self.assertIsNone(record.decided_by_id)
                perform(self.reviewer)
                record.refresh_from_db()
                self.assertEqual(record.status, expected_status)
                self.assertEqual(record.decided_by_id, self.reviewer.pk)

    def test_direct_evidence_verification_also_needs_a_second_authorized_person(self):
        with self.assertRaises(PermissionDenied):
            save_evidence(
                self.manager, self.employee.pk, evidence_type=self.evidence_type, reference="RV-DOC-2",
                issued_on=date(2026, 1, 2), valid_from=date(2026, 1, 2), valid_until=None,
            )
        self.assertFalse(self.employee.evidence_set.filter(reference="RV-DOC-2").exists())
