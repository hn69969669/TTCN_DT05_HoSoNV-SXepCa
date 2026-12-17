from datetime import UTC, date, datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, ManagerBranch, ScheduleGate, Shift, SundayBaseline, SwapRequest
from .services import assign_employee
from .test_assignments import berlin_time, employee_errors, seed_ca01


def draft_data(shift, **changes):
    return {
        "code": "CA-MOI",
        "branch": shift.branch_id,
        "position": shift.position_id,
        "start_at": "2026-11-24T09:00",
        "end_at": "2026-11-24T17:30",
        "break_start": "2026-11-24T12:00",
        "break_end": "2026-11-24T12:30",
        "required_count": 2,
        **changes,
    }


def removal_errors(response):
    return [error.code for error in response.context["removal_form"].errors.as_data()["assignment"]]


class DraftShiftRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.ca01 = seed_ca01()
        cls.cn02 = Branch.objects.get(code="CN02")

    def setUp(self):
        self.client.force_login(self.manager)
        self.create_url = reverse("lichca:shift_create")

    def test_t12_invalid_shift_data_reports_each_field_and_writes_no_shift(self):
        cases = (
            ("end_at", {"end_at": "2026-11-24T08:59", "break_start": "", "break_end": ""}),
            ("break_end", {"break_end": ""}),
            ("break_start", {"break_start": ""}),
            ("break_start", {"break_start": "2026-11-24T08:59"}),
            ("break_end", {"break_end": "2026-11-24T17:31"}),
            ("break_end", {"break_start": "2026-11-24T09:00", "break_end": "2026-11-24T17:30"}),
            ("required_count", {"required_count": 0}),
            ("required_count", {"required_count": 32768}),
        )
        before = Shift.objects.count()
        for field, changes in cases:
            with self.subTest(field=field, values=changes):
                response = self.client.post(self.create_url, draft_data(self.ca01, **changes))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(set(response.context["form"].errors), {field})
                self.assertEqual(Shift.objects.count(), before)

    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9))
    def test_t12_understaffed_publication_and_over_capacity_assignment_are_blocked(self, _clock):
        assign = reverse("lichca:shift_assign", args=[self.ca01.pk])
        publish = reverse("lichca:shift_publish", args=[self.ca01.pk])
        self.assertEqual(self.client.post(assign, {"employee": "NV01"}).status_code, 302)

        detail = reverse("lichca:shift_detail", args=[self.ca01.pk])
        expected = self.client.get(detail).context["publication_token"]
        response = self.client.post(publish, {"expected_state": expected})
        self.assertEqual([issue.code for issue in response.context["publication_issues"]], ["HEADCOUNT_MISMATCH"])
        self.assertContains(response, "1/2 người")
        self.assertContains(response, "Còn thiếu 1 người")
        self.ca01.refresh_from_db()
        self.assertEqual(self.ca01.status, Shift.Status.DRAFT)
        self.assertIsNone(self.ca01.published_at)
        self.assertEqual(self.ca01.assignment_set.count(), 1)

        self.assertEqual(self.client.post(assign, {"employee": "NV05"}).status_code, 302)
        expired = self.client.post(assign, {"employee": "NV02"})
        self.assertEqual(employee_errors(expired), ["DOCUMENT_EXPIRED"])
        response = self.client.post(assign, {"employee": "NV04"})

        self.assertEqual(employee_errors(response), ["CAPACITY_FULL"])
        self.assertContains(response, "2/2 người")
        self.assertNotContains(response, "Còn thiếu")
        self.assertCountEqual(self.ca01.assignment_set.values_list("employee__code", flat=True), ["NV01", "NV05"])

    def test_creation_checks_branch_scope_and_rejects_a_duplicate_code(self):
        response = self.client.get(self.create_url)
        self.assertContains(response, "CN01")
        self.assertNotContains(response, "CN02")

        response = self.client.post(self.create_url, draft_data(self.ca01, branch=self.cn02.pk))
        self.assertIn("branch", response.context["form"].errors)
        self.assertFalse(Shift.objects.filter(code="CA-MOI").exists())

        response = self.client.post(self.create_url, draft_data(self.ca01, code=self.ca01.code))
        self.assertIn("code", response.context["form"].errors)
        self.assertEqual(Shift.objects.filter(code=self.ca01.code).count(), 1)

        employee_account = get_user_model().objects.create_user(username="employee_no_manager_role")
        self.client.force_login(employee_account)
        self.assertEqual(self.client.get(self.create_url).status_code, 403)
        self.assertEqual(self.client.post(self.create_url, draft_data(self.ca01)).status_code, 403)

    def test_ambiguous_and_nonexistent_berlin_times_get_field_errors(self):
        for day in ("2026-03-29", "2026-10-25"):
            with self.subTest(day=day):
                response = self.client.post(self.create_url, draft_data(
                    self.ca01, start_at=f"{day}T02:30", end_at=f"{day}T03:30", break_start="", break_end="",
                ))
                self.assertEqual(response.context["form"].errors.as_data()["start_at"][0].code, "ambiguous_timezone")
                self.assertFalse(Shift.objects.filter(code="CA-MOI").exists())

        response = self.client.post(self.create_url, draft_data(
            self.ca01, start_at="2026-10-25T02:30+02:00", end_at="2026-10-25T02:15+01:00",
            break_start="", break_end="",
        ))
        self.assertEqual(response.status_code, 302)
        shift = Shift.objects.get(code="CA-MOI")
        self.assertEqual(shift.start_at, datetime(2026, 10, 25, 0, 30, tzinfo=UTC))
        self.assertEqual(shift.end_at, datetime(2026, 10, 25, 1, 15, tzinfo=UTC))

    def test_remove_checks_that_assignment_belongs_to_the_managed_shift(self):
        assignment, _ = assign_employee(self.manager, self.ca01.code, "NV01")
        another_assignment = Assignment.objects.get(shift__code="CA03")
        remove = reverse("lichca:shift_remove_assignment", args=[self.ca01.pk])

        response = self.client.post(remove, {"assignment": another_assignment.pk})
        self.assertEqual(removal_errors(response), ["ASSIGNMENT_NOT_FOUND"])
        self.assertTrue(Assignment.objects.filter(pk=another_assignment.pk).exists())

        manager_cn02 = get_user_model().objects.create_user(username="manager_cn02")
        ManagerBranch.objects.create(user=manager_cn02, branch=self.cn02)
        self.client.force_login(manager_cn02)
        self.assertEqual(self.client.post(remove, {"assignment": assignment.pk}).status_code, 404)
        self.assertTrue(Assignment.objects.filter(pk=assignment.pk).exists())

    def test_remove_preserves_an_assignment_referenced_by_swap_history(self):
        assignment, _ = assign_employee(self.manager, self.ca01.code, "NV01")
        another_assignment = Assignment.objects.get(shift__code="CA03")
        swap = SwapRequest.objects.create(
            assignment_a=assignment, assignment_b=another_assignment,
            original_a_employee=assignment.employee, original_b_employee=another_assignment.employee,
            created_by=self.manager,
        )
        remove = reverse("lichca:shift_remove_assignment", args=[self.ca01.pk])

        self.assertEqual(removal_errors(self.client.post(remove, {"assignment": assignment.pk})), ["ASSIGNMENT_IN_USE"])
        self.assertTrue(Assignment.objects.filter(pk=assignment.pk).exists())
        self.assertTrue(SwapRequest.objects.filter(pk=swap.pk).exists())

    def test_removing_sunday_rechecks_quota_and_credits_the_day_off(self):
        shift = Shift.objects.get(code="CA04")
        employee = Employee.objects.get(code="NV01")
        # Reproduce a legacy assignment left from before the quota was checked.
        assignment = Assignment.objects.create(shift=shift, employee=employee)
        baseline = SundayBaseline.objects.get(employee=employee, sunday_date=date(2026, 1, 4))
        baseline.delete()
        remove = reverse("lichca:shift_remove_assignment", args=[shift.pk])

        response = self.client.post(remove, {"assignment": assignment.pk})

        self.assertEqual(removal_errors(response), ["SUNDAY_DATA_MISSING"])
        self.assertTrue(shift.assignment_set.filter(pk=assignment.pk).exists())
        SundayBaseline.objects.create(employee=employee, sunday_date=date(2026, 1, 4), worked_elsewhere=True)

        response = self.client.post(remove, {"assignment": assignment.pk})

        self.assertRedirects(response, reverse("lichca:shift_detail", args=[shift.pk]))
        self.assertFalse(shift.assignment_set.exists())


class DraftShiftFlowTests(TransactionTestCase):
    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9))
    def test_new_shift_add_remove_reassign_then_publish(self, _clock):
        ScheduleGate.objects.get_or_create(id=1)
        manager, ca01 = seed_ca01()
        client = Client(enforce_csrf_checks=True)
        client.force_login(manager)
        create = reverse("lichca:shift_create")
        self.assertContains(client.get(reverse("lichca:shift_list")), f'href="{create}?day=')
        self.assertContains(client.get(create), "Tạo ca nháp")
        token = client.cookies["csrftoken"].value

        self.assertEqual(client.post(create, draft_data(ca01)).status_code, 403)
        self.assertFalse(Shift.objects.filter(code="CA-MOI").exists())
        response = client.post(create, draft_data(
            ca01, csrfmiddlewaretoken=token, status=Shift.Status.PUBLISHED, published_by=manager.pk,
        ))
        connection.close()
        shift = Shift.objects.get(code="CA-MOI")
        detail = reverse("lichca:shift_detail", args=[shift.pk])
        assign = reverse("lichca:shift_assign", args=[shift.pk])
        remove = reverse("lichca:shift_remove_assignment", args=[shift.pk])
        publish = reverse("lichca:shift_publish", args=[shift.pk])
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        self.assertEqual(shift.status, Shift.Status.DRAFT)
        self.assertIsNone(shift.published_by_id)
        self.assertIsNone(shift.published_at)
        self.assertEqual(shift.start_at, datetime(2026, 11, 24, 8, tzinfo=UTC))
        response = client.get(detail)
        self.assertContains(response, "0/2 người")
        self.assertContains(response, "24/11/2026 09:00")

        for count, code in enumerate(("NV01", "NV05"), start=1):
            response = client.post(assign, {"employee": code, "csrfmiddlewaretoken": token})
            self.assertRedirects(response, detail, fetch_redirect_response=False)
            self.assertContains(client.get(detail), f"{count}/2 người")
        nv01_id = shift.assignment_set.get(employee__code="NV01").pk
        removed_id = shift.assignment_set.get(employee__code="NV05").pk
        self.assertContains(client.get(detail), 'aria-label="Bỏ phân công NV05"')

        self.assertEqual(client.get(remove).status_code, 405)
        self.assertEqual(client.post(remove, {"assignment": removed_id}).status_code, 403)
        self.assertEqual(shift.assignment_set.count(), 2)
        response = client.post(remove, {"assignment": removed_id, "csrfmiddlewaretoken": token})
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        connection.close()
        self.assertContains(client.get(detail), "1/2 người")
        self.assertEqual(list(shift.assignment_set.values_list("pk", flat=True)), [nv01_id])

        expected = client.get(detail).context["publication_token"]
        response = client.post(publish, {"csrfmiddlewaretoken": token, "expected_state": expected})
        self.assertEqual([issue.code for issue in response.context["publication_issues"]], ["HEADCOUNT_MISMATCH"])
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.DRAFT)

        response = client.post(assign, {"employee": "NV05", "csrfmiddlewaretoken": token})
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        readded_id = shift.assignment_set.get(employee__code="NV05").pk
        self.assertNotEqual(readded_id, removed_id)
        response = client.post(remove, {"assignment": removed_id, "csrfmiddlewaretoken": token})
        self.assertEqual(removal_errors(response), ["ASSIGNMENT_NOT_FOUND"])
        self.assertContains(response, "2/2 người")

        expected = client.get(detail).context["publication_token"]
        response = client.post(publish, {"csrfmiddlewaretoken": token, "expected_state": expected})
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        connection.close()
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.PUBLISHED)
        self.assertEqual(shift.published_by_id, manager.pk)
        self.assertIsNotNone(shift.published_at)
        response = client.get(detail)
        self.assertContains(response, "Đã công bố")
        self.assertContains(response, "2/2 người")
        self.assertNotContains(response, 'aria-label="Bỏ phân công NV05"')

        response = client.post(remove, {"assignment": readded_id, "csrfmiddlewaretoken": token})
        self.assertEqual(removal_errors(response), ["SHIFT_NOT_DRAFT"])
        self.assertCountEqual(shift.assignment_set.values_list("pk", flat=True), [nv01_id, readded_id])
