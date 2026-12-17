from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .availability_services import save_weekly_availability
from .models import Assignment, Branch, Employee, EmployeeBranch, ManagerBranch, Position, ScheduleGate, Shift, ShiftBatchReceipt, ShiftEvent
from .services import AssignmentRejected, assign_employee, create_shift, publish_shift


class ShiftProductionGatesTests(TestCase):
    def setUp(self):
        self.now = datetime(2030, 1, 7, 8, tzinfo=ZoneInfo("Europe/Berlin"))
        clock_patch = patch("django.utils.timezone.now", return_value=self.now)
        self.clock = clock_patch.start()
        self.addCleanup(clock_patch.stop)
        ScheduleGate.objects.get_or_create(id=1)
        self.branch = Branch.objects.create(code="A", name="Nhà hàng A", federal_state="BE")
        self.other_branch = Branch.objects.create(code="B", name="Nhà hàng B", federal_state="BE")
        self.position = Position.objects.create(code="PHUC-VU-CA-TOI", name="Phục vụ")
        self.manager = get_user_model().objects.create_user(username="manager")
        ManagerBranch.objects.create(user=self.manager, branch=self.branch, role=ManagerBranch.Role.MANAGER)
        self.client.force_login(self.manager)
        self.batch = reverse("lichca:shift_batch")

    def make_employee(self, code):
        employee = Employee.objects.create(
            user=get_user_model().objects.create_user(username=code),
            code=code, display_name=code, home_branch=self.branch,
            started_on=self.now.date() - timedelta(days=365),
            date_of_birth=self.now.date() - timedelta(days=365 * 25),
        )
        EmployeeBranch.objects.create(branch=self.branch, employee=employee)
        save_weekly_availability(employee.user, self.now.date(), ())
        return employee

    def make_draft(self):
        employee = self.make_employee("NV-A")
        start = self.now + timedelta(hours=3)
        shift = create_shift(
            self.manager, code="CA-DRAFT", branch=self.branch, position=self.position,
            start_at=start, end_at=start + timedelta(hours=4), required_count=1,
        )
        assignment, _ = assign_employee(self.manager, shift.code, employee.code)
        return shift, assignment

    def _publish_page(self, shift):
        return reverse("lichca:shift_detail", args=[shift.pk])

    def _publish_action(self, shift):
        return reverse("lichca:shift_publish", args=[shift.pk])

    def _batch_data(self, **changes):
        return {
            "branch": str(self.branch.pk),
            "day": self.now.date().isoformat(),
            "start_time": "11:00",
            "end_time": "15:00",
            "creation_key": self.client.get(self.batch).context["creation_key"],
            f"count_{self.position.pk}": "1",
        } | changes

    def test_http_draft_publish_requires_snapshot_and_rejects_roster_changed_since_review(self):
        shift, assignment = self.make_draft()
        publish = self._publish_action(shift)
        token = self.client.get(self._publish_page(shift)).context["publication_token"]
        self.assertContains(self.client.post(publish), "biểu mẫu không hợp lệ")
        self.assertContains(self.client.post(publish, {"expected_state": token + "broken"}), "biểu mẫu không hợp lệ")

        # Same assignment row, different employee: matching just the row ID would be unsafe.
        replacement = self.make_employee("NV-B")
        Assignment.objects.filter(pk=assignment.pk).update(employee=replacement)
        self.assertContains(self.client.post(publish, {"expected_state": token}), "phân công đã thay đổi")
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.DRAFT)
        self.assertFalse(shift.events.exists())

        fresh = self.client.get(self._publish_page(shift)).context["publication_token"]
        for _ in range(2):
            self.assertEqual(self.client.post(publish, {"expected_state": fresh}).status_code, 302)
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.PUBLISHED)
        self.assertEqual(shift.events.filter(kind=ShiftEvent.Kind.PUBLISHED).count(), 1)

    def test_draft_cannot_be_published_at_or_after_start_even_with_snapshot(self):
        shift, _ = self.make_draft()
        token = self.client.get(self._publish_page(shift)).context["publication_token"]
        for now in (shift.start_at, shift.start_at + timedelta(minutes=1)):
            self.clock.return_value = now
            with self.subTest(now=now):
                self.assertContains(
                    self.client.post(self._publish_action(shift), {"expected_state": token}),
                    "Ca đã bắt đầu",
                )
                with self.assertRaises(AssignmentRejected) as refusal:
                    publish_shift(self.manager, shift.code)
                self.assertEqual(refusal.exception.evaluation.issues[0].code, "SHIFT_ALREADY_STARTED")
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.DRAFT)
        self.assertFalse(shift.events.exists())

    def test_batch_does_not_default_retired_branch_or_bad_date_on_post(self):
        membership = ManagerBranch.objects.create(
            user=self.manager, branch=self.other_branch, role=ManagerBranch.Role.MANAGER,
        )
        saved_form = self._batch_data(branch=str(self.other_branch.pk))
        membership.delete()
        self.assertContains(self.client.post(self.batch, saved_form), "Chi nhánh không hợp lệ")
        self.assertContains(self.client.post(self.batch, self._batch_data(day="no-date")), "ngày làm hợp lệ")
        self.assertContains(self.client.post(self.batch, self._batch_data(creation_key="")), "Biểu mẫu xếp ca không hợp lệ")
        self.assertFalse(Shift.objects.exists())
        self.assertFalse(ShiftBatchReceipt.objects.exists())

    def test_batch_replay_preserves_single_creation_and_cannot_recreate_deleted_draft(self):
        source = self._batch_data()
        self.assertEqual(self.client.post(self.batch, source).status_code, 302)
        self.assertEqual(self.client.post(self.batch, source).status_code, 302)
        shift = Shift.objects.get()
        self.assertLessEqual(len(shift.code), 30)
        self.assertEqual(shift.position_id, self.position.pk)
        self.assertEqual(shift.status, Shift.Status.DRAFT)
        self.assertEqual(ShiftBatchReceipt.objects.count(), 1)
        self.assertContains(
            self.client.post(self.batch, source | {"day": "2030-01-08"}),
            "đã lưu một nhóm ca khác",
        )

        shift.delete()
        self.assertContains(self.client.post(self.batch, source), "có ca bị xóa")
        self.assertFalse(Shift.objects.exists())
        self.assertEqual(ShiftBatchReceipt.objects.count(), 1)

    def test_batch_failed_assignment_rolls_back_all_shifts_and_receipt(self):
        second = Position.objects.create(code="P2", name="Bếp")
        source = self._batch_data()
        rejected = source | {f"count_{second.pk}": "1", f"emps_{second.pk}": ["NV-INEXISTANT"]}
        self.assertEqual(self.client.post(self.batch, rejected).status_code, 200)
        self.assertFalse(Shift.objects.exists())
        self.assertFalse(ShiftBatchReceipt.objects.exists())
        self.assertEqual(self.client.post(self.batch, source).status_code, 302)
        self.assertEqual(ShiftBatchReceipt.objects.count(), 1)
