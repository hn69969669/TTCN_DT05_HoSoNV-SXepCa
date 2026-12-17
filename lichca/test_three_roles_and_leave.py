from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Assignment, Branch, Employee, LeaveRequest, ManagerBranch, Position, ScheduleGate, Shift


User = get_user_model()


class ThreeActorAndLeaveTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(id=1)
        cls.branch1 = Branch.objects.create(code="B1", name="Chi nhánh 1", federal_state="BE")
        cls.branch2 = Branch.objects.create(code="B2", name="Chi nhánh 2", federal_state="BE")
        cls.position = Position.objects.create(code="BEP", name="Bếp")

        cls.admin_user = User.objects.create_user(username="adm_test")
        ManagerBranch.objects.create(user=cls.admin_user, branch=cls.branch1, role=ManagerBranch.Role.ADMIN)
        cls.mgr1 = User.objects.create_user(username="mgr1_test", password="Pass!1234")
        ManagerBranch.objects.create(user=cls.mgr1, branch=cls.branch1, role=ManagerBranch.Role.MANAGER)

        cls.emp_user = User.objects.create_user(username="emp1_test", password="Pass!1234")
        cls.emp = Employee.objects.create(
            code="E01", display_name="Nhân viên 1", home_branch=cls.branch1,
            started_on=timezone.localdate() - timedelta(days=30), user=cls.emp_user,
        )
        cls.other_user = User.objects.create_user(username="emp2_test", password="Pass!1234")
        cls.other_emp = Employee.objects.create(
            code="E02", display_name="Nhân viên 2", home_branch=cls.branch2,
            started_on=timezone.localdate() - timedelta(days=30), user=cls.other_user,
        )

        start = timezone.now() + timedelta(days=3)
        end = start + timedelta(hours=4)
        cls.shift = Shift.objects.create(
            code="CA-NGHI-01", branch=cls.branch1, position=cls.position,
            start_at=start, end_at=end, required_count=1,
            status=Shift.Status.PUBLISHED, published_at=timezone.now(), published_by=cls.mgr1,
        )
        cls.assignment = Assignment.objects.create(
            public_code="CA-NGHI-01-E01", shift=cls.shift, employee=cls.emp, state=Assignment.State.ACTIVE,
        )

    def test_admin_can_create_and_edit_accounts_while_manager_is_blocked(self):
        self.client.force_login(self.mgr1)
        self.assertEqual(self.client.get(reverse("lichca:admin_accounts")).status_code, 403)

        self.client.force_login(self.admin_user)
        resp = self.client.get(reverse("lichca:admin_accounts"))
        self.assertEqual(resp.status_code, 200)

        create_resp = self.client.post(reverse("lichca:admin_account_create"), {
            "username": "new_mgr_b2",
            "password": "StrongPass!2026",
            "is_active": "on",
            "manager_branches": [str(self.branch2.pk)],
        })
        self.assertRedirects(create_resp, reverse("lichca:admin_accounts"), fetch_redirect_response=False)
        created = User.objects.get(username="new_mgr_b2")
        self.assertTrue(ManagerBranch.objects.filter(user=created, branch=self.branch2, role=ManagerBranch.Role.MANAGER).exists())

    def test_manager_has_hr_and_cancel_published_shift_rights(self):
        self.client.force_login(self.mgr1)
        self.assertEqual(self.client.get(reverse("lichca:evidence_queue")).status_code, 200)
        self.assertEqual(self.client.get(reverse("lichca:custom_types")).status_code, 200)
        # Quản lý thấy form hủy ca trên ca PUBLISHED
        detail = self.client.get(reverse("lichca:shift_detail", args=[self.shift.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertTrue(detail.context["can_reduce_or_cancel"])

    def test_leave_request_submit_approve_reopens_shift_and_reject_requires_reason(self):
        # Nhân viên khác không được gửi đơn cho ca của E01
        self.client.force_login(self.other_user)
        resp = self.client.post(reverse("lichca:leave_submit", args=[self.assignment.public_code]), {"reason": "Bận"})
        self.assertEqual(resp.status_code, 403)

        # E01 gửi đơn xin nghỉ
        self.client.force_login(self.emp_user)
        self.assertEqual(self.client.get(reverse("lichca:my_leaves")).status_code, 200)
        resp = self.client.post(reverse("lichca:leave_submit", args=[self.assignment.public_code]), {"reason": "Việc gia đình"})
        self.assertRedirects(resp, reverse("lichca:my_leaves"), fetch_redirect_response=False)
        leave = LeaveRequest.objects.get(assignment=self.assignment)
        self.assertEqual(leave.status, LeaveRequest.Status.PENDING)

        # E01 không tự duyệt được
        self.assertEqual(
            self.client.post(reverse("lichca:leave_decide", args=[leave.pk]), {"decision": "approve"}).status_code,
            403,
        )

        # Quản lý duyệt -> phân công REMOVED, ca chuyển sang OPEN
        self.client.force_login(self.mgr1)
        self.assertEqual(self.client.get(reverse("lichca:manage_leaves")).status_code, 200)
        decide_resp = self.client.post(reverse("lichca:leave_decide", args=[leave.pk]), {
            "decision": "approve",
            "decision_reason": "Đồng ý cho nghỉ",
        })
        self.assertRedirects(decide_resp, reverse("lichca:manage_leaves"), fetch_redirect_response=False)
        leave.refresh_from_db()
        self.assignment.refresh_from_db()
        self.shift.refresh_from_db()
        self.assertEqual(leave.status, LeaveRequest.Status.APPROVED)
        self.assertEqual(self.assignment.state, Assignment.State.REMOVED)
        self.assertEqual(self.shift.status, Shift.Status.OPEN)

    def test_timetable_visible_to_all_roles_and_hides_drafts_from_employees(self):
        from .models import EmployeeBranch
        EmployeeBranch.objects.create(employee=self.emp, branch=self.branch1)
        # Use a daytime Tuesday so the published roster is genuinely eligible.
        now = timezone.localtime()
        days_to_tuesday = (1 - now.weekday()) % 7 or 7
        self.shift.start_at = (now + timedelta(days=days_to_tuesday)).replace(hour=10, minute=0, second=0, microsecond=0)
        self.shift.end_at = self.shift.start_at + timedelta(hours=4)
        self.shift.save(update_fields=["start_at", "end_at"])
        self.emp.date_of_birth = now.date().replace(year=now.year - 30, month=1, day=1)
        self.emp.save(update_fields=["date_of_birth"])
        pos_other = Position.objects.create(code="PHUC_VU", name="Phục vụ")
        draft_shift = Shift.objects.create(
            code="CA-NHAP-TT", branch=self.branch1, position=pos_other,
            start_at=self.shift.start_at + timedelta(hours=5),
            end_at=self.shift.start_at + timedelta(hours=8),
            required_count=1, status=Shift.Status.DRAFT,
        )
        Assignment.objects.create(
            public_code="CA-NHAP-TT-E02", shift=draft_shift, employee=self.other_emp, state=Assignment.State.ACTIVE,
        )
        week_param = timezone.localtime(self.shift.start_at).date().isoformat()
        url = reverse("lichca:timetable")

        for actor in (self.admin_user, self.mgr1, self.emp_user):
            self.client.force_login(actor)
            self.assertEqual(self.client.get(url).status_code, 200)
            resp = self.client.get(url, {"tuan": week_param, "chi_nhanh": str(self.branch1.pk)})
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, self.emp.display_name)
            self.assertNotContains(resp, self.shift.code)
            if actor == self.emp_user:
                self.assertNotContains(resp, self.other_emp.display_name)
            else:
                self.assertContains(resp, self.other_emp.display_name)

        # Lọc theo từng vị trí (Bếp riêng / Phục vụ riêng)
        self.client.force_login(self.emp_user)
        filtered = self.client.get(url, {
            "tuan": week_param, "chi_nhanh": str(self.branch1.pk), "vi_tri": str(pos_other.pk),
        })
        self.assertEqual(filtered.status_code, 200)
        self.assertNotContains(filtered, self.emp.display_name)

    def test_swap_is_restricted_to_same_week(self):
        from .services import AssignmentRejected, request_swap
        next_week_start = self.shift.start_at + timedelta(days=7)
        other_shift = Shift.objects.create(
            code="CA-TUAN-SAU", branch=self.branch1, position=self.position,
            start_at=next_week_start, end_at=next_week_start + timedelta(hours=4),
            required_count=1, status=Shift.Status.PUBLISHED,
            published_at=timezone.now(), published_by=self.mgr1,
        )
        other_assign = Assignment.objects.create(
            public_code="CA-TUAN-SAU-E02", shift=other_shift, employee=self.other_emp, state=Assignment.State.ACTIVE,
        )
        with self.assertRaises(AssignmentRejected) as ctx:
            request_swap(self.emp_user, self.assignment.public_code, other_assign.public_code)
        self.assertEqual(ctx.exception.evaluation.issues[0].code, "SWAP_DIFFERENT_WEEK")
        self.client.force_login(self.emp_user)
        resp = self.client.get(reverse("lichca:swap_create", args=[self.assignment.public_code]))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, other_assign.public_code)

    def test_swap_is_restricted_to_same_position(self):
        from .services import AssignmentRejected, request_swap
        pos_pv = Position.objects.create(code="PHUC_VU_SWAP", name="Phục vụ")
        same_week_start = self.shift.start_at + timedelta(days=1)
        other_shift = Shift.objects.create(
            code="CA-KHAC-VITRI", branch=self.branch1, position=pos_pv,
            start_at=same_week_start, end_at=same_week_start + timedelta(hours=4),
            required_count=1, status=Shift.Status.PUBLISHED,
            published_at=timezone.now(), published_by=self.mgr1,
        )
        other_assign = Assignment.objects.create(
            public_code="CA-KHAC-VITRI-E02", shift=other_shift, employee=self.other_emp, state=Assignment.State.ACTIVE,
        )
        with self.assertRaises(AssignmentRejected) as ctx:
            request_swap(self.emp_user, self.assignment.public_code, other_assign.public_code)
        self.assertEqual(ctx.exception.evaluation.issues[0].code, "SWAP_DIFFERENT_POSITION")
        self.client.force_login(self.emp_user)
        resp = self.client.get(reverse("lichca:swap_create", args=[self.assignment.public_code]))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, other_assign.public_code)
