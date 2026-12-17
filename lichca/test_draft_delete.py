from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Assignment, Branch, ManagerBranch, ScheduleGate, Shift, ShiftBreak, ShiftEvent, SundayBaseline, SwapRequest
from .services import AssignmentRejected, assign_employee, delete_draft_shift, publish_shift, remove_assignment
from .state_tokens import shift_delete_token
from .test_assignments import berlin_time, seed_ca01


class DraftDeletionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.other = get_user_model().objects.create_user("delete_other_branch")
        ManagerBranch.objects.create(user=cls.other, branch=Branch.objects.get(code="CN02"))

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.manager)
        self.url = reverse("lichca:shift_delete", args=[self.shift.pk])
        self.client.get(self.url)

    def post(self, token):
        return self.client.post(self.url, {"expected_state": token, "csrfmiddlewaretoken": self.client.cookies["csrftoken"].value})

    def test_empty_preview_cancel_and_csrf_do_not_delete_then_post_deletes(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Chưa có nhân viên")
        self.assertContains(response, "Quay lại")
        self.assertContains(response, "CA01")
        self.assertTrue(Shift.objects.filter(pk=self.shift.pk).exists())
        self.assertEqual(self.client.post(self.url, {"expected_state": shift_delete_token(self.shift)}).status_code, 403)
        self.assertRedirects(self.post(response.context["expected_state"]), reverse("lichca:shift_list"), fetch_redirect_response=False)
        self.assertFalse(Shift.objects.filter(pk=self.shift.pk).exists())
        self.assertFalse(ShiftBreak.objects.filter(shift_id=self.shift.pk).exists())
        self.assertEqual(self.client.get(reverse("lichca:shift_detail", args=[self.shift.pk])).status_code, 404)

    def test_two_people_and_all_breaks_are_deleted_after_preview(self):
        first, _ = assign_employee(self.manager, self.shift.code, "NV01")
        second, _ = assign_employee(self.manager, self.shift.code, "NV05")
        response = self.client.get(self.url)
        self.assertContains(response, "2/2 người")
        self.assertContains(response, "NV01")
        self.assertContains(response, "NV05")
        self.assertEqual(self.post(response.context["expected_state"]).status_code, 302)
        self.assertFalse(Assignment.objects.filter(pk__in=[first.pk, second.pk]).exists())

    def test_changed_roster_and_schedule_require_review(self):
        token = shift_delete_token(self.shift)
        assign_employee(self.manager, self.shift.code, "NV01")
        with self.assertRaises(ValidationError) as error:
            delete_draft_shift(self.manager, self.shift.code, expected_state=token)
        self.assertEqual(error.exception.code, "SHIFT_DELETE_CONFLICT")
        token = shift_delete_token(self.shift)
        Shift.objects.filter(pk=self.shift.pk).update(required_count=3)
        self.client.get(self.url)
        self.assertContains(self.post(token), "Hãy xem lại bản mới")
        self.assertEqual(self.shift.assignment_set.count(), 1)

    def test_published_shift_and_outside_branch_are_preserved(self):
        token = shift_delete_token(self.shift)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.post(token).status_code, 404)
        with self.assertRaises(PermissionDenied):
            delete_draft_shift(self.other, self.shift.code, expected_state=token)
        from django.utils import timezone
        Shift.objects.filter(pk=self.shift.pk).update(status=Shift.Status.PUBLISHED, published_at=timezone.now(), published_by=self.manager)
        with self.assertRaises(AssignmentRejected) as error:
            delete_draft_shift(self.manager, self.shift.code, expected_state=token)
        self.assertEqual(error.exception.evaluation.issues[0].code, "SHIFT_NOT_DRAFT")
        self.assertTrue(Shift.objects.filter(pk=self.shift.pk).exists())

    def test_protected_second_assignment_rolls_back_first_removal(self):
        first, _ = assign_employee(self.manager, self.shift.code, "NV01")
        second, _ = assign_employee(self.manager, self.shift.code, "NV05")
        other = Assignment.objects.get(shift__code="CA03")
        swap = SwapRequest.objects.create(assignment_a=second, assignment_b=other, original_a_employee=second.employee,
                                          original_b_employee=other.employee, created_by=self.manager)
        with self.assertRaises(AssignmentRejected):
            delete_draft_shift(self.manager, self.shift.code, expected_state=shift_delete_token(self.shift))
        self.assertEqual(self.shift.assignment_set.count(), 2)
        self.assertTrue(Assignment.objects.filter(pk=first.pk).exists())
        self.assertTrue(SwapRequest.objects.filter(pk=swap.pk).exists())
        self.assertTrue(self.shift.breaks.exists())

    def test_failure_on_second_remove_rolls_back_everything(self):
        assign_employee(self.manager, self.shift.code, "NV01")
        assign_employee(self.manager, self.shift.code, "NV05")
        calls = []

        def fail_second(*args, **kwargs):
            calls.append(args[2])
            if len(calls) == 2:
                raise RuntimeError("injected second-write failure")
            return remove_assignment(*args, **kwargs)

        with patch("lichca.services.remove_assignment", side_effect=fail_second), self.assertRaises(RuntimeError):
            delete_draft_shift(self.manager, self.shift.code, expected_state=shift_delete_token(self.shift))
        self.assertEqual(self.shift.assignment_set.count(), 2)
        self.assertTrue(self.shift.breaks.exists())

    def test_sunday_removal_rule_aborts_delete(self):
        sunday = Shift.objects.get(code="CA04")
        SundayBaseline.objects.filter(employee__code="NV01", sunday_date=date(2026, 1, 4)).delete()
        # Use NV01, whose complete-year baseline is enforced by the existing removal service.
        from .models import Employee
        Assignment.objects.create(shift=sunday, employee=Employee.objects.get(code="NV01"))
        with self.assertRaises(AssignmentRejected) as error:
            delete_draft_shift(self.manager, sunday.code, expected_state=shift_delete_token(sunday))
        self.assertIn("SUNDAY_DATA_MISSING", [row.code for row in error.exception.evaluation.issues])
        self.assertEqual(sunday.assignment_set.count(), 1)

    def test_shift_history_is_protected_even_when_empty(self):
        from django.utils import timezone
        ShiftEvent.objects.create(shift=self.shift, kind=ShiftEvent.Kind.BLOCKED, occurred_at=timezone.now())
        with self.assertRaises(AssignmentRejected):
            delete_draft_shift(self.manager, self.shift.code, expected_state=shift_delete_token(self.shift))
        self.assertTrue(self.shift.events.exists())


class DraftDeletionConcurrencyTests(TransactionTestCase):
    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9))
    def test_publishing_and_deleting_compete_without_partial_roster(self, _clock):
        ScheduleGate.objects.get_or_create(pk=1)
        manager, shift = seed_ca01()
        assign_employee(manager, shift.code, "NV01")
        assign_employee(manager, shift.code, "NV05")
        token = shift_delete_token(shift)
        barrier = Barrier(2, timeout=20)

        def compete(action):
            try:
                actor = get_user_model().objects.get(pk=manager.pk)
                barrier.wait()
                if action == "delete":
                    delete_draft_shift(actor, shift.code, expected_state=token)
                else:
                    publish_shift(actor, shift.code)
                return action
            except (PermissionDenied, AssignmentRejected):
                return "blocked"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(compete, ["delete", "publish"]))
        self.assertEqual(results.count("blocked"), 1)
        current = Shift.objects.filter(pk=shift.pk).first()
        if current:
            self.assertEqual(current.status, Shift.Status.PUBLISHED)
            self.assertEqual(current.assignment_set.count(), 2)
        else:
            self.assertFalse(Assignment.objects.filter(shift_id=shift.pk).exists())

    def test_two_managers_delete_same_reviewed_draft_once(self):
        ScheduleGate.objects.get_or_create(pk=1)
        manager, shift = seed_ca01()
        assign_employee(manager, shift.code, "NV01")
        token = shift_delete_token(shift)
        barrier = Barrier(2, timeout=20)

        def remove():
            try:
                actor = get_user_model().objects.get(pk=manager.pk)
                barrier.wait()
                delete_draft_shift(actor, shift.code, expected_state=token)
                return "deleted"
            except PermissionDenied:
                return "gone"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: remove(), range(2)))
        self.assertCountEqual(results, ["deleted", "gone"])
        self.assertFalse(Shift.objects.filter(pk=shift.pk).exists())
        self.assertFalse(Assignment.objects.filter(shift_id=shift.pk).exists())
