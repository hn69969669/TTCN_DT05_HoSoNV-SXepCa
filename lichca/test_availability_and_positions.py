from datetime import date, datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .availability_services import (
    copy_previous_week_availability,
    save_weekly_availability,
    send_availability_reminders,
)
from .models import (
    Branch,
    Employee,
    EmployeeAvailability,
    EmployeeBranch,
    EmployeeNotification,
    EmployeePosition,
    ManagerBranch,
    Position,
    ScheduleGate,
    Shift,
)
from .services import AssignmentRejected, assign_employee, evaluate_assignment, save_employee


User = get_user_model()


class AvailabilityPositionAndScopingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScheduleGate.objects.get_or_create(id=1)
        cls.b1 = Branch.objects.create(code="CN_A", name="Chi nhánh A", federal_state="BE")
        cls.b2 = Branch.objects.create(code="CN_B", name="Chi nhánh B", federal_state="BE")
        cls.pos_bep = Position.objects.create(code="BEP", name="Bếp")
        cls.pos_pv = Position.objects.create(code="PHUC_VU", name="Phục vụ")

        cls.mgr_a = User.objects.create_user(username="mgr_a", password="Pass!1234")
        ManagerBranch.objects.create(user=cls.mgr_a, branch=cls.b1, role=ManagerBranch.Role.MANAGER)
        cls.mgr_b = User.objects.create_user(username="mgr_b", password="Pass!1234")
        ManagerBranch.objects.create(user=cls.mgr_b, branch=cls.b2, role=ManagerBranch.Role.MANAGER)

        cls.u1 = User.objects.create_user(username="nv_a1", password="Pass!1234")
        cls.e1 = Employee.objects.create(
            code="EA1", display_name="Nguyễn Văn A", home_branch=cls.b1,
            started_on=date(2026, 1, 1), date_of_birth=date(1995, 5, 10), user=cls.u1,
        )
        EmployeeBranch.objects.create(employee=cls.e1, branch=cls.b1)
        EmployeePosition.objects.create(employee=cls.e1, position=cls.pos_pv)

        cls.u2 = User.objects.create_user(username="nv_b1", password="Pass!1234")
        cls.e2 = Employee.objects.create(
            code="EB1", display_name="Trần Thị B", home_branch=cls.b2,
            started_on=date(2026, 1, 1), date_of_birth=date(1996, 6, 15), user=cls.u2,
        )
        EmployeeBranch.objects.create(employee=cls.e2, branch=cls.b2)
        EmployeeBranch.objects.create(employee=cls.e2, branch=cls.b1)
        EmployeePosition.objects.create(employee=cls.e2, position=cls.pos_bep)

    def test_position_and_availability_rules_block_and_allow_correctly(self):
        next_monday = date(2026, 12, 21)
        zone = timezone.get_default_timezone()
        shift_bep = Shift.objects.create(
            code="TEST-BEP", branch=self.b1, position=self.pos_bep,
            start_at=timezone.make_aware(datetime.combine(next_monday, time(8, 0)), zone),
            end_at=timezone.make_aware(datetime.combine(next_monday, time(12, 0)), zone),
            required_count=1,
        )
        shift_pv = Shift.objects.create(
            code="TEST-PV", branch=self.b1, position=self.pos_pv,
            start_at=timezone.make_aware(datetime.combine(next_monday, time(8, 0)), zone),
            end_at=timezone.make_aware(datetime.combine(next_monday, time(12, 0)), zone),
            required_count=1,
        )

        # EA1 chỉ là Phục vụ -> bị chặn ca Bếp
        eval_bep = evaluate_assignment(self.e1, shift_bep)
        self.assertIn("POSITION_NOT_ALLOWED", [i.code for i in eval_bep.issues])

        # Đăng ký báo bận tuần trước (chỉ báo bận buổi CHIỀU -> SÁNG vẫn làm được)
        prev_monday = next_monday - timedelta(days=7)
        save_weekly_availability(self.u1, prev_monday, {(prev_monday, EmployeeAvailability.Slot.AFTERNOON)})
        eval_missing = evaluate_assignment(self.e1, shift_pv)
        self.assertIn("AVAILABILITY_MISSING", [i.code for i in eval_missing.issues])

        # Gửi thông báo nhắc -> Quản lý dùng lại lịch tuần trước -> EA1 không báo bận sáng 21/12 -> xếp được!
        sent = send_availability_reminders(self.mgr_a, self.b1.pk, next_monday)
        self.assertEqual(sent, 1)
        self.assertTrue(EmployeeNotification.objects.filter(employee=self.e1, is_read=False).exists())

        copy_previous_week_availability(self.mgr_a, self.e1.pk, next_monday)
        self.assertFalse(EmployeeNotification.objects.filter(employee=self.e1, is_read=False).exists())
        assign_employee(self.mgr_a, shift_pv.code, self.e1.code)
        self.assertEqual(shift_pv.assignment_set.count(), 1)

        # Báo bận buổi sáng Thứ 3 22/12 -> bị chặn AVAILABILITY_UNAVAILABLE
        next_tuesday = next_monday + timedelta(days=1)
        save_weekly_availability(self.u1, next_monday, {(next_tuesday, EmployeeAvailability.Slot.MORNING)})
        shift_pv_tue = Shift.objects.create(
            code="TEST-PV-TUE", branch=self.b1, position=self.pos_pv,
            start_at=timezone.make_aware(datetime.combine(next_tuesday, time(8, 0)), zone),
            end_at=timezone.make_aware(datetime.combine(next_tuesday, time(12, 0)), zone),
            required_count=1,
        )
        eval_busy = evaluate_assignment(self.e1, shift_pv_tue)
        self.assertIn("AVAILABILITY_UNAVAILABLE", [i.code for i in eval_busy.issues])

    def test_resigning_locks_user_account_without_deleting_employee(self):
        save_employee(
            self.mgr_a,
            employee_id=self.e1.pk,
            expected_state=self.client.force_login(self.mgr_a) or __import__("lichca.state_tokens", fromlist=["employee_edit_token"]).employee_edit_token(self.e1, [self.b1.pk]),
            code=self.e1.code,
            display_name=self.e1.display_name,
            home_branch=self.b1,
            started_on=self.e1.started_on,
            date_of_birth=self.e1.date_of_birth,
            active=False,
            workplaces=[self.b1],
            positions=[self.pos_pv],
        )
        self.u1.refresh_from_db()
        self.e1.refresh_from_db()
        self.assertFalse(self.e1.active)
        self.assertFalse(self.u1.is_active)
        self.assertTrue(Employee.objects.filter(pk=self.e1.pk).exists())

    @patch("django.utils.timezone.now", return_value=datetime(2026, 12, 17, 8, tzinfo=timezone.get_default_timezone()))
    def test_manager_branch_scoping_on_employees_and_batch_shift(self, _now):
        self.client.force_login(self.mgr_a)
        emp_list = self.client.get(reverse("lichca:employee_list"))
        self.assertContains(emp_list, self.e1.code)
        self.assertNotContains(emp_list, self.e2.code)
        self.assertEqual(self.client.get(reverse("lichca:employee_detail", args=[self.e2.pk])).status_code, 404)

        # Xếp ca gộp cố định nhiều vị trí 1 lần (chỉ báo bận buổi tối, sáng không bận -> xếp được)
        next_tuesday = date(2026, 12, 22)
        save_weekly_availability(self.u1, date(2026, 12, 21), {(next_tuesday, EmployeeAvailability.Slot.EVENING)})
        url = reverse("lichca:shift_batch")
        token = self.client.get(url).context["creation_key"]
        resp = self.client.post(url, {
            "creation_key": token,
            "branch": str(self.b1.pk),
            "day": next_tuesday.isoformat(),
            "start_time": "08:00",
            "end_time": "12:00",
            f"count_{self.pos_pv.pk}": "1",
            f"emps_{self.pos_pv.pk}": [self.e1.code],
            f"count_{self.pos_bep.pk}": "0",
        })
        self.assertEqual(resp.status_code, 302)
        created = Shift.objects.get(branch=self.b1, position=self.pos_pv, start_at__date=next_tuesday)
        self.assertEqual(created.assignment_set.count(), 1)
