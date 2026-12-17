from concurrent.futures import ThreadPoolExecutor
from datetime import date
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from .test_support import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, EmployeeBranch, Evidence, ManagerBranch, ScheduleGate, Shift, ShiftEvent, SundayBaseline
from .services import adjust_published_shift, assign_employee, current_assignments, publish_shift, save_evidence
from .state_tokens import evidence_edit_token, shift_adjustment_token
from .test_assignments import berlin_time, make_hr, seed_ca01
from .test_profile_conflicts import evidence_values


def revise_expiry(hr, employee_code, expiry):
    document = Evidence.objects.get(reference=employee_code + "-GIAY_BEP")
    save_evidence(hr, document.employee_id, **evidence_values(
        document, valid_until=expiry, expected_state=evidence_edit_token(document),
    ))


class PublishedAdjustmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.branch2 = Branch.objects.get(code="CN02")
        cls.hr = make_hr(cls.shift.branch)
        users = get_user_model().objects
        cls.other_hr = make_hr(cls.branch2, username="hr_cn02")
        cls.other_manager = users.create_user("manager_cn02")
        ManagerBranch.objects.create(user=cls.other_manager, branch=cls.branch2)
        cls.area_manager = users.create_user("area_manager")
        for branch in (cls.shift.branch, cls.branch2):
            ManagerBranch.objects.create(user=cls.area_manager, branch=branch, role=ManagerBranch.Role.MANAGER)
        for code in ("NV01", "NV04", "NV05"):
            Employee.objects.filter(code=code).update(user=users.create_user("worker_" + code.lower()))

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9))
        self.now = clock.start()
        self.addCleanup(clock.stop)
        for employee_code in ("NV01", "NV05"):
            assign_employee(self.manager, self.shift.code, employee_code)
        publish_shift(self.manager, self.shift.code)
        self.shift.refresh_from_db()
        self.victim = self.shift.assignment_set.get(employee__code="NV01")
        self.client.force_login(self.manager)
        self.detail = reverse("lichca:shift_detail", args=[self.shift.pk])
        self.adjust = reverse("lichca:shift_adjust", args=[self.shift.pk])
        self.publish = reverse("lichca:shift_publish", args=[self.shift.pk])
        self.assign = reverse("lichca:shift_assign", args=[self.shift.pk])

    def block_victim(self):
        revise_expiry(self.hr, "NV01", date(2026, 11, 22))
        self.victim.refresh_from_db()
        self.assertEqual(self.victim.state, Assignment.State.ACTION_REQUIRED)

    def personal(self, employee_code):
        client = Client()
        client.force_login(Employee.objects.get(code=employee_code).user)
        return client.get(reverse("lichca:personal_schedule"), {"tuan": "2026-11-23"})

    def token(self):
        return self.client.get(self.detail).context["adjustment_token"]

    def remove_victim(self):
        self.assertRedirects(self.client.post(self.adjust, {
            "action": "remove", "assignment": self.victim.pk, "expected_state": self.token(),
        }), self.detail, fetch_redirect_response=False)
        self.shift.refresh_from_db()
        self.victim.refresh_from_db()
        self.assertEqual((self.shift.status, self.victim.state), (Shift.Status.OPEN, Assignment.State.REMOVED))

    def test_replacement_is_checked_hidden_until_republication_and_audited(self):
        original_publication = self.shift.published_at
        self.block_victim()
        self.assertContains(self.personal("NV01"), "Không được làm ca này")
        self.assertNotIn(self.shift.code, [row.code for row in self.personal("NV01").context["shifts"]])
        blocked = self.client.post(self.publish)
        self.assertContains(blocked, "hết hạn")

        self.remove_victim()
        self.assertIsNotNone(self.victim.removed_at)
        self.assertEqual(current_assignments(self.shift).count(), 1)
        self.assertContains(self.personal("NV01"), "Bạn đã được gỡ khỏi ca")
        self.assertContains(self.personal("NV05"), "Ca đang cập nhật")
        vacant_form = self.token()
        refusal = self.client.post(self.assign, {"employee": "NV02"})
        self.assertContains(refusal, "hết hạn")
        self.assertEqual(current_assignments(self.shift).count(), 1)

        self.assertEqual(self.client.post(self.assign, {"employee": "NV04"}).status_code, 302)
        proposed = current_assignments(self.shift).get(employee__code="NV04")
        self.assertEqual(proposed.state, Assignment.State.PENDING)
        self.assertContains(self.personal("NV04"), "Chờ công bố. Chưa nhận ca")
        self.assertNotIn(self.shift.code, [row.code for row in self.personal("NV04").context["shifts"]])
        self.assertContains(self.client.post(self.publish, {"expected_state": vacant_form}), "Ca hoặc phân công đã thay đổi")

        self.now.return_value = berlin_time(11, 20, 10)
        self.assertEqual(self.client.post(self.publish, {"expected_state": self.token()}).status_code, 302)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.PUBLISHED)
        self.assertEqual(self.shift.published_at, self.now.return_value)
        self.assertCountEqual(current_assignments(self.shift).values_list("employee__code", flat=True), ["NV04", "NV05"])
        self.assertIn(self.shift.code, [row.code for row in self.personal("NV04").context["shifts"]])
        self.assertEqual(self.shift.events.get(kind=ShiftEvent.Kind.PUBLISHED).occurred_at, original_publication)
        self.assertEqual(self.shift.events.get(kind=ShiftEvent.Kind.REMOVED).assignment_id, self.victim.pk)
        self.assertEqual(self.shift.events.get(kind=ShiftEvent.Kind.ASSIGNED).assignment_id, proposed.pk)
        self.assertEqual(self.shift.events.get(kind=ShiftEvent.Kind.REPUBLISHED).actor_id, self.manager.pk)

    def test_reduce_requires_a_reason_and_republication(self):
        self.client.force_login(self.area_manager)
        self.block_victim()
        token = self.token()
        response = self.client.post(self.adjust, {"action": "reduce", "expected_state": token, "required_count": 1, "reason": "Có thể vận hành một người"})
        self.assertContains(response, "Gỡ phân công không hợp lệ trước")
        self.remove_victim()
        data = {"action": "reduce", "expected_state": self.token(), "required_count": 1}
        self.assertContains(self.client.post(self.adjust, data), "ghi lý do")
        self.assertEqual(self.client.post(self.adjust, data | {"reason": "Có thể vận hành một người"}).status_code, 302)
        self.shift.refresh_from_db()
        self.assertEqual((self.shift.required_count, self.shift.status), (1, Shift.Status.OPEN))
        event = self.shift.events.get(kind=ShiftEvent.Kind.REDUCED)
        self.assertEqual((event.previous_count, event.new_count, event.actor_id), (2, 1, self.area_manager.pk))
        self.assertEqual(self.client.post(self.publish, {"expected_state": self.token()}).status_code, 302)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.PUBLISHED)

    def test_cancel_has_scope_and_keeps_history_without_counting_as_work(self):
        self.block_victim()
        data = {"action": "cancel", "expected_state": self.token(), "reason": "Không tìm được người thay"}
        for actor in (self.other_hr, self.other_manager, Employee.objects.get(code="NV01").user):
            self.client.force_login(actor)
            self.assertEqual(self.client.post(self.adjust, data).status_code, 404)
        self.client.force_login(self.area_manager)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.area_manager)
        self.assertEqual(csrf_client.post(self.adjust, data).status_code, 403)
        self.assertEqual(self.client.post(self.adjust, data).status_code, 302)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.CANCELLED)
        self.assertEqual(self.shift.assignment_set.count(), 2)
        self.assertEqual(self.shift.events.get(kind=ShiftEvent.Kind.CANCELLED).actor_id, self.area_manager.pk)
        self.assertContains(self.personal("NV05"), "Ca đã hủy")
        self.assertContains(self.client.post(self.publish), "Ca đã hủy và không thể công bố lại")

        revise_expiry(self.hr, "NV01", date(2026, 12, 31))
        other = Shift.objects.get(code="CA02")
        self.assertEqual(assign_employee(self.area_manager, other.code, "NV01")[1], 1)
        self.assertEqual(self.shift.events.filter(kind=ShiftEvent.Kind.CANCELLED).count(), 1)

    def test_scoped_manager_can_cancel_a_fully_staffed_future_shift(self):
        # Trong mô hình 3 tác nhân, Quản lý chi nhánh có quyền hủy ca đã công bố; Quản lý chi nhánh khác bị chặn.
        self.client.force_login(self.other_manager)
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.client.force_login(self.area_manager)
        detail = self.client.get(self.detail)
        self.assertContains(detail, "Xác nhận hủy ca")
        self.assertNotContains(detail, "Lưu định biên mới")
        data = {"action": "cancel", "expected_state": detail.context["adjustment_token"]}
        self.assertContains(self.client.post(self.adjust, data), "ghi lý do")
        data["reason"] = "Chi nhánh đóng cửa đột xuất"

        self.client.force_login(self.other_manager)
        self.assertEqual(self.client.post(self.adjust, data).status_code, 404)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.PUBLISHED)
        self.assertFalse(self.shift.events.filter(kind=ShiftEvent.Kind.CANCELLED).exists())

        self.client.force_login(self.area_manager)
        self.assertRedirects(self.client.post(self.adjust, data), self.detail)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.CANCELLED)
        self.assertEqual(self.shift.events.get(kind=ShiftEvent.Kind.CANCELLED).reason, data["reason"])
        self.assertContains(self.personal("NV01"), "Ca đã hủy")
        self.assertNotContains(self.client.get(self.detail), "Xác nhận hủy ca")

    def test_manager_directory_does_not_include_workers_outside_assigned_branches(self):
        self.area_manager.managerbranch_set.filter(branch=self.branch2).delete()
        employee = Employee.objects.get(code="NV01")
        outside = Employee.objects.create(
            code="OUTSIDE-CN02", display_name="Nhân viên ngoài phạm vi", home_branch=self.branch2,
            started_on=date(2026, 1, 1),
        )
        EmployeeBranch.objects.create(employee=outside, branch=self.branch2)
        expected = set(Employee.objects.filter(
            employeebranch__branch=self.shift.branch,
        ).values_list("code", flat=True))
        self.assertIn(employee.code, expected)

        self.client.force_login(self.area_manager)
        response = self.client.get(reverse("lichca:employee_list"))
        self.assertIn(employee.code, {row.code for row in response.context["employees"]})
        self.assertNotContains(response, outside.code)
        detail = reverse("lichca:employee_detail", args=[outside.pk])
        self.assertEqual(self.client.get(detail).status_code, 404)

    def test_stale_form_cannot_remove_restored_employee_and_late_fix_stays_blocked(self):
        self.block_victim()
        old_form = {"action": "remove", "assignment": self.victim.pk, "expected_state": self.token()}
        revise_expiry(self.hr, "NV01", date(2026, 12, 31))
        self.assertContains(self.client.post(self.adjust, old_form), "Ca hoặc phân công đã thay đổi")
        self.assertFalse(self.shift.assignment_set.filter(removed_at__isnull=False).exists())
        self.block_victim()
        token = self.token()
        self.now.return_value = self.shift.start_at
        revise_expiry(self.hr, "NV01", date(2026, 12, 31))
        self.assertContains(self.client.post(self.adjust, {**old_form, "expected_state": token}), "Ca đã bắt đầu")
        self.victim.refresh_from_db()
        self.assertEqual(self.victim.state, Assignment.State.ACTION_REQUIRED)
        self.assertContains(self.personal("NV01"), "Không được làm ca này")
        self.assertEqual(self.shift.events.filter(kind=ShiftEvent.Kind.RESTORED).count(), 1)

    def test_recheck_command_records_external_change_once_and_alert_is_scoped(self):
        Evidence.objects.filter(reference="NV01-GIAY_BEP").update(valid_until=date(2026, 11, 22))
        for count in (1, 0):
            out = StringIO()
            call_command("recheck_published_shifts", stdout=out)
            self.assertIn(f"{count} phân công đổi trạng thái", out.getvalue())
        self.assertEqual(self.shift.events.filter(kind=ShiftEvent.Kind.BLOCKED).count(), 1)
        list_url = reverse("lichca:shift_list")
        self.assertContains(self.client.get(list_url, {"tuan": "2026-12-07"}), "Ca cần xử lý")
        self.client.force_login(self.other_manager)
        self.assertNotContains(self.client.get(list_url), self.shift.code)

    def test_other_branch_managers_cannot_read_or_edit_employee_evidence(self):
        evidence = Evidence.objects.get(reference="NV01-GIAY_BEP")
        evidence_url = reverse("lichca:evidence_edit", args=[evidence.employee_id, evidence.pk])
        for actor in (self.other_hr, self.other_manager):
            self.client.force_login(actor)
            self.assertEqual(self.client.get(evidence_url).status_code, 404)
            self.assertEqual(self.client.post(evidence_url, {}).status_code, 404)
            with self.assertRaises(PermissionDenied):
                revise_expiry(actor, "NV01", date(2026, 11, 22))
        self.block_victim()
        self.client.force_login(self.area_manager)
        response = self.client.get(self.detail)
        self.assertEqual(response.status_code, 200)

    def test_midyear_baseline_form_excludes_earlier_dates_and_rejects_stale_start(self):
        employee = Employee.objects.get(code="NV01")
        url = reverse("lichca:employee_sundays", args=[employee.pk])
        self.client.force_login(self.hr)
        employee.started_on = date(2026, 11, 29)
        employee.save(update_fields=["started_on"])
        response = self.client.get(url, {"year": 2026})
        form = response.context["form"]
        self.assertEqual(len(form.day_fields), 5)
        self.assertEqual(form.required_sundays_off, 2)
        self.assertNotContains(response, "22/11/2026")
        data = {"year": 2026, "expected_state": form.initial["expected_state"], **{name: "off" for name in form.day_fields}}
        old_baseline = SundayBaseline.objects.filter(employee=employee, sunday_date__lt=employee.started_on).count()
        Employee.objects.filter(pk=employee.pk).update(started_on=date(2026, 11, 28))
        self.assertContains(self.client.post(url, data), "Lịch nền đã thay đổi")
        self.assertEqual(SundayBaseline.objects.filter(employee=employee, sunday_date__lt=date(2026, 11, 28)).count(), old_baseline)


class ConcurrentAdjustmentTests(TransactionTestCase):
    def test_two_sessions_cannot_archive_one_published_assignment_twice(self):
        ScheduleGate.objects.get_or_create(id=1)
        manager, shift = seed_ca01()
        hr = make_hr(shift.branch)
        with patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9)):
            for employee_code in ("NV01", "NV05"):
                assign_employee(manager, shift.code, employee_code)
            shift = publish_shift(manager, shift.code)
            revise_expiry(hr, "NV01", date(2026, 11, 22))
            roster = list(current_assignments(shift))
            target = next(row for row in roster if row.state == Assignment.State.ACTION_REQUIRED)
            token = shift_adjustment_token(shift, roster, shift.events.order_by("-pk").first().pk)
            starting_line = Barrier(2, timeout=15)

            def try_remove():
                try:
                    actor = get_user_model().objects.get(pk=manager.pk)
                    starting_line.wait()
                    adjust_published_shift(actor, shift.code, action="remove", assignment=target.pk, expected_state=token)
                    return "OK"
                except ValidationError as error:
                    return error.code
                finally:
                    connections["default"].close()

            with ThreadPoolExecutor(max_workers=2) as executor:
                results = [executor.submit(try_remove) for _ in range(2)]
                self.assertCountEqual([result.result() for result in results], ["OK", "SHIFT_ADJUSTMENT_CONFLICT"])

        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.OPEN)
        self.assertEqual(shift.events.filter(kind=ShiftEvent.Kind.REMOVED).count(), 1)
        self.assertEqual(current_assignments(shift).count(), 1)
