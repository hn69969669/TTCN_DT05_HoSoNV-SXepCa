from datetime import UTC, date, datetime
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import CommandError
from .test_support import call_command
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    DRAFT_SCHEDULE_FIELDS, SHIFT_TIME_FIELDS, Branch, Employee, Evidence, ManagerBranch, ScheduleGate, Shift, SundayBaseline,
)
from .services import assign_employee
from .state_tokens import shift_edit_token
from .test_assignments import berlin_time, seed_ca01


def edit_data(shift, **changes):
    data = {"required_count": shift.required_count, "expected_state": shift_edit_token(shift)}
    for field in SHIFT_TIME_FIELDS:
        value = getattr(shift, field)
        data[field] = timezone.localtime(value).isoformat() if value is not None else ""
    return data | changes


class DraftEditCommitTests(TransactionTestCase):
    def test_invalid_hours_preserve_draft_and_valid_edit_keeps_both_assignments(self):
        ScheduleGate.objects.get_or_create(id=1)
        manager, shift = seed_ca01()
        for code in ("NV01", "NV05"):
            assign_employee(manager, shift.code, code)

        client = Client(enforce_csrf_checks=True)
        client.force_login(manager)
        detail = reverse("lichca:shift_detail", args=[shift.pk])
        edit = reverse("lichca:shift_edit", args=[shift.pk])
        self.assertContains(client.get(detail), f'href="{edit}"')
        self.assertContains(client.get(edit), 'value="2026-11-23T17:30"')
        token = client.cookies["csrftoken"].value
        roster = list(shift.assignment_set.order_by("pk").values_list("pk", "employee_id"))
        draft_fields = (*DRAFT_SCHEDULE_FIELDS, "code", "branch_id", "position_id", "status", "published_at")
        draft = Shift.objects.filter(pk=shift.pk).values(*draft_fields)
        before = draft.get()
        invalid = edit_data(shift, end_at="2026-11-23T17:31", required_count=3)

        self.assertEqual(client.post(edit, invalid).status_code, 403)
        response = client.post(edit, {**invalid, "csrfmiddlewaretoken": token})
        self.assertContains(response, "NV01 · Ca/lịch có 481 phút làm thực")
        self.assertContains(response, "NV05 · Ca/lịch có 481 phút làm thực")
        self.assertEqual([error.code for error in response.context["form"].non_field_errors().as_data()], [
            "HOURS_EXCEEDED", "HOURS_EXCEEDED",
        ])
        connection.close()
        self.assertEqual(draft.get(), before)
        self.assertEqual(list(shift.assignment_set.order_by("pk").values_list("pk", "employee_id")), roster)
        response = client.get(detail)
        self.assertContains(response, "23/11/2026 17:30")
        self.assertContains(response, "2/2 người")

        response = client.post(edit, edit_data(
            shift, end_at="2026-11-23T17:29", required_count=3, csrfmiddlewaretoken=token,
            branch=Branch.objects.get(code="CN02").pk, code="CA-CHANGE", status="PUBLISHED",
        ))
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        connection.close()
        expected = before | {"end_at": datetime(2026, 11, 23, 16, 29, tzinfo=UTC), "required_count": 3}
        self.assertEqual(draft.get(), expected)
        self.assertEqual(list(shift.assignment_set.order_by("pk").values_list("pk", "employee_id")), roster)
        response = client.get(detail)
        self.assertContains(response, "23/11/2026 17:29")
        self.assertContains(response, "2/3 người")


class DraftEditRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        for code in ("NV01", "NV05"):
            assign_employee(cls.manager, cls.shift.code, code)

    def setUp(self):
        self.client.force_login(self.manager)
        self.edit = reverse("lichca:shift_edit", args=[self.shift.pk])

    def test_edit_rechecks_the_second_employee_after_changing_the_day(self):
        Evidence.objects.filter(reference="NV05-GIAY_BEP").update(valid_until=date(2026, 11, 23))
        original_start = self.shift.start_at

        response = self.client.post(self.edit, edit_data(
            self.shift, start_at="2026-11-24T09:00", end_at="2026-11-24T17:30",
            break_start="2026-11-24T12:00", break_end="2026-11-24T12:30",
        ))

        self.assertEqual([error.code for error in response.context["form"].non_field_errors().as_data()], [
            "DOCUMENT_EXPIRED",
        ])
        self.assertContains(response, "GIAY_BEP của NV05 hết hạn ngày 23/11/2026")
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.start_at, original_start)
        self.assertEqual(self.shift.assignment_set.count(), 2)

    def test_edit_rejects_capacity_below_current_headcount(self):
        response = self.client.post(self.edit, edit_data(self.shift, required_count=1))

        self.assertEqual(response.context["form"].errors.as_data()["required_count"][0].code, "HEADCOUNT_MISMATCH")
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.required_count, 2)
        self.assertEqual(self.shift.assignment_set.count(), 2)

    def test_published_shift_and_unmanaged_branch_are_protected(self):
        published = Shift.objects.get(code="CA03")
        published_edit = reverse("lichca:shift_edit", args=[published.pk])
        self.assertNotContains(self.client.get(reverse("lichca:shift_detail", args=[published.pk])), "Sửa ca nháp")
        self.assertEqual(self.client.get(published_edit).status_code, 403)
        self.assertEqual(self.client.post(published_edit, edit_data(published)).status_code, 403)

        other_manager = get_user_model().objects.create_user(username="manager_cn02")
        ManagerBranch.objects.create(user=other_manager, branch=Branch.objects.get(code="CN02"))
        self.client.force_login(other_manager)
        self.assertEqual(self.client.get(self.edit).status_code, 404)
        self.assertEqual(self.client.post(self.edit, edit_data(self.shift, required_count=3)).status_code, 404)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.required_count, 2)

    @patch("lichca.compliance_rules.timezone", wraps=timezone)
    def test_edit_away_from_sunday_checks_the_original_affected_year(self, compliance_clock):
        compliance_clock.now.return_value = berlin_time(11, 27, 8)
        sunday = Shift.objects.get(code="CA04")
        nv01 = Employee.objects.get(code="NV01")
        baseline_day = date(2026, 1, 4)
        baseline = SundayBaseline.objects.filter(employee=nv01, sunday_date=baseline_day)
        baseline.update(worked_elsewhere=False)
        assign_employee(self.manager, sunday.code, nv01.code)
        baseline.delete()

        edit = reverse("lichca:shift_edit", args=[sunday.pk])
        data = edit_data(sunday, start_at="2026-11-30T09:00", end_at="2026-11-30T13:00")
        response = self.client.post(edit, data)

        self.assertEqual(response.context["form"].non_field_errors().as_data()[0].code, "SUNDAY_DATA_MISSING")
        sunday.refresh_from_db()
        self.assertEqual(sunday.start_at, berlin_time(11, 29, 9))

        SundayBaseline.objects.create(employee=nv01, sunday_date=baseline_day, worked_elsewhere=False)
        self.assertRedirects(self.client.post(edit, data), reverse("lichca:shift_detail", args=[sunday.pk]))
        sunday.refresh_from_db()
        self.assertEqual(sunday.start_at, berlin_time(11, 30, 9))
        self.assertEqual(sunday.assignment_set.get().employee_id, nv01.pk)

    def test_edit_round_trips_repeated_local_time_and_subminute_precision(self):
        start = datetime(2026, 10, 25, 0, 30, 15, 123456, tzinfo=UTC)
        end = datetime(2026, 10, 25, 3, 30, 17, 456789, tzinfo=UTC)
        shift = Shift.objects.create(
            code="CLOCK-CHANGE", branch=self.shift.branch, position=self.shift.position,
            start_at=start, end_at=end, required_count=1,
        )
        url = reverse("lichca:shift_edit", args=[shift.pk])
        response = self.client.get(url)
        self.assertContains(response, 'type="text" name="start_at" value="2026-10-25T02:30:15.123456+02:00"')
        self.assertContains(response, 'type="text" name="end_at" value="2026-10-25T04:30:17.456789"')
        data = {key: value for key, value in response.context["form"].initial.items() if value is not None}

        response = self.client.post(url, data | {"required_count": 2, "breaks-TOTAL_FORMS": 0, "breaks-INITIAL_FORMS": 0})

        self.assertRedirects(response, reverse("lichca:shift_detail", args=[shift.pk]))
        shift.refresh_from_db()
        self.assertEqual((shift.start_at, shift.end_at, shift.required_count), (start, end, 2))

    def test_web_startup_seed_option_keeps_saved_draft_edits(self):
        response = self.client.post(self.edit, edit_data(self.shift, end_at="2026-11-23T17:29", required_count=3))
        self.assertRedirects(response, reverse("lichca:shift_detail", args=[self.shift.pk]))

        with self.assertRaisesRegex(CommandError, r"Shift:CA01: end_at differs"):
            call_command("seed_demo", manager=self.manager.username, stdout=StringIO())
        output = StringIO()
        call_command("seed_demo", manager=self.manager.username, allow_draft_edits=True, stdout=output)

        self.assertIn("Created 0 records", output.getvalue())
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.end_at, berlin_time(11, 23, 17, 29))
        self.assertEqual(self.shift.required_count, 3)
        self.assertEqual(self.shift.status, Shift.Status.DRAFT)
        self.assertEqual(self.shift.assignment_set.count(), 2)


class BranchScheduleFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, ca01 = seed_ca01()
        cn02 = Branch.objects.get(code="CN02")
        cn03 = Branch.objects.create(code="CN03", name="Chi nhánh ngoài phạm vi")
        ManagerBranch.objects.create(user=cls.manager, branch=cn02)
        for code, branch, start, end in (
            ("ENDS-BEFORE-WEEK", ca01.branch, berlin_time(11, 22, 21), berlin_time(11, 23, 0)),
            ("OVERLAPS-WEEK", ca01.branch, berlin_time(11, 22, 23), berlin_time(11, 23, 2)),
            ("NEXT-WEEK", ca01.branch, berlin_time(11, 30, 0), berlin_time(11, 30, 4)),
            ("UNMANAGED-SHIFT", cn03, berlin_time(11, 23, 9), berlin_time(11, 23, 13)),
        ):
            Shift.objects.create(
                code=code, branch=branch, position=ca01.position,
                start_at=start, end_at=end, required_count=1,
            )
        assign_employee(cls.manager, ca01.code, "NV01")

    def setUp(self):
        self.client.force_login(self.manager)
        self.url = reverse("lichca:shift_list")

    def test_week_and_branch_intersect_at_berlin_midnight(self):
        response = self.client.get(self.url, {"tuan": "2026-11-25", "chi_nhanh": "CN01"})
        shifts = list(response.context["shifts"])
        self.assertEqual([shift.code for shift in shifts], ["OVERLAPS-WEEK", "CA01", "CA03", "CA04"])
        ca01 = next(shift for shift in shifts if shift.code == "CA01")
        self.assertEqual(ca01.headcount, 1)
        self.assertEqual(ca01.remaining_count, 1)
        self.assertContains(response, "Còn thiếu 1 người")
        self.assertContains(response, "23/11/2026 – 29/11/2026")
        self.assertNotContains(response, "Chi nhánh ngoài phạm vi")

        response = self.client.get(self.url, {"tuan": "2026-11-23", "chi_nhanh": "CN02"})
        self.assertEqual([shift.code for shift in response.context["shifts"]], ["CA02"])
        response = self.client.get(self.url, {"tuan": "2026-11-30", "chi_nhanh": "CN01"})
        self.assertEqual([shift.code for shift in response.context["shifts"]], ["NEXT-WEEK"])

    def test_forged_branch_or_invalid_week_does_not_return_other_shifts(self):
        response = self.client.get(self.url, {"tuan": "2026-11-23"})
        self.assertEqual({shift.branch.code for shift in response.context["shifts"]}, {"CN01", "CN02"})
        self.assertNotContains(response, "UNMANAGED-SHIFT")

        for field, value in (("chi_nhanh", "CN03"), ("tuan", "sai-ngay")):
            with self.subTest(field=field):
                filters = {"chi_nhanh": "CN01", "tuan": "2026-11-23", field: value}
                response = self.client.get(self.url, filters)
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertEqual(list(response.context["shifts"]), [])
                self.assertNotContains(response, "UNMANAGED-SHIFT")
