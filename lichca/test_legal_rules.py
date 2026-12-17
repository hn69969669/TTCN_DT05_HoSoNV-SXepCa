"""Verified legal boundaries and explicit limits of the M3 simulation."""

from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .legal_rules import calendar_months_after, sundays_in_employment_year
from .models import Assignment, Branch, Employee, Evidence, ManagerBranch, Shift, SundayBaseline
from .services import AssignmentRejected, assign_employee, evaluate_assignment, publish_shift, save_employee, save_evidence
from .state_tokens import employee_edit_token, evidence_edit_token
from .test_assignments import berlin_time, make_hr, seed_ca01
from .test_profile_conflicts import employee_values, evidence_values, form_data


class LegalEvidenceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.hr = make_hr(cls.shift.branch)

    def setUp(self):
        self.employee = Employee.objects.get(code="NV01")
        self.initial = Evidence.objects.get(reference="NV01-IFSG_DAU")
        self.refresher = Evidence.objects.get(reference="NV01-IFSG_NHAC")

    def codes(self):
        return [issue.code for issue in evaluate_assignment(self.employee, self.shift).issues]

    def test_initial_three_calendar_months_boundary_and_old_valid_certificate(self):
        self.assertEqual(self.codes(), [])  # Initial certificate from 2023 remains usable.
        self.initial.issued_on = self.initial.valid_from = date(2023, 8, 10)
        self.initial.save()
        self.assertEqual(self.codes(), [])  # Exactly 3 calendar months before first activity.
        self.initial.issued_on = self.initial.valid_from = date(2023, 8, 9)
        self.initial.save()
        self.assertIn("IFSG_INITIAL_INVALID", self.codes())

    def test_calendar_months_use_month_end_and_leap_year(self):
        self.assertEqual(calendar_months_after(date(2023, 11, 30), 3), date(2024, 2, 29))
        self.assertEqual(calendar_months_after(date(2024, 2, 29), 24), date(2026, 2, 28))

    def test_unknown_first_food_activity_is_not_inferred_from_current_employment(self):
        self.employee.first_food_activity_on = None
        self.employee.save()
        result = evaluate_assignment(self.employee, self.shift)
        self.assertEqual(result.status, "NEED_DATA")
        self.assertEqual(result.issues[0].field, "first_food_activity_on")
        with self.assertRaises(AssignmentRejected):
            assign_employee(self.manager, self.shift.code, self.employee.code)
        self.assertFalse(self.shift.assignment_set.exists())

    def test_first_activity_at_previous_employer_can_precede_current_start_date(self):
        self.employee.started_on = date(2026, 11, 23)
        self.employee.save()
        self.assertEqual(self.codes(), [])

    def test_backdated_ifsg_certificate_cannot_authorize_an_earlier_shift(self):
        Evidence.objects.filter(pk=self.refresher.pk).update(issued_on=date(2026, 11, 24), valid_from=date(2026, 11, 20))
        self.assertIn("EVIDENCE_ISSUED_LATE", self.codes())
        with self.assertRaises(AssignmentRejected):
            assign_employee(self.manager, self.shift.code, self.employee.code)
        self.assertFalse(self.shift.assignment_set.exists())

    def test_form_rejects_ifsg_effective_before_issue(self):
        self.client.force_login(self.hr)
        url = reverse("lichca:evidence_edit", args=[self.employee.pk, self.refresher.pk])
        form = self.client.get(url).context["form"]
        response = self.client.post(url, form_data(form, issued_on="2026-11-24", valid_from="2026-11-20"))
        self.assertIn("valid_from", response.context["form"].errors)
        self.refresher.refresh_from_db()
        self.assertEqual(self.refresher.issued_on, date(2025, 11, 10))

    def test_fresh_forms_save_verified_date_and_source_fields(self):
        self.client.force_login(self.hr)
        profile_url = reverse("lichca:employee_edit", args=[self.employee.pk])
        form = self.client.get(profile_url).context["form"]
        response = self.client.post(profile_url, form_data(form, first_food_activity_on="2023-11-11"))
        self.assertEqual(response.status_code, 302)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.first_food_activity_on, date(2023, 11, 11))
        url = reverse("lichca:evidence_edit", args=[self.employee.pk, self.refresher.pk])
        form = self.client.get(url).context["form"]
        response = self.client.post(url, form_data(form, issuer_name="Doanh nghiệp đã đối chiếu"))
        self.assertEqual(response.status_code, 302)
        self.refresher.refresh_from_db()
        self.assertEqual(self.refresher.issuer_name, "Doanh nghiệp đã đối chiếu")

    @patch("lichca.views.timezone", wraps=timezone)
    def test_incomplete_legacy_records_remain_editable_and_need_verification(self, view_clock):
        view_clock.localdate.return_value = date(2026, 11, 23)
        Employee.objects.filter(pk=self.employee.pk).update(first_food_activity_on=None)
        Evidence.objects.filter(pk=self.initial.pk).update(issuer_kind="", issuer_name="")
        self.client.force_login(self.manager)
        url = reverse("lichca:employee_detail", args=[self.employee.pk])
        response = self.client.get(url)
        initial = next(record for record in response.context["evidence"] if record.pk == self.initial.pk)
        self.assertEqual(initial.status_code, "NEED_DATA")
        self.assertEqual(initial.status_tone, "warning")
        self.assertContains(response, "Cần bổ sung nguồn cấp / tổ chức hướng dẫn")
        self.client.force_login(self.hr)
        edit_url = reverse("lichca:evidence_edit", args=[self.employee.pk, self.initial.pk])
        self.assertContains(self.client.get(url), f'href="{edit_url}"')
        self.assertEqual(self.client.get(edit_url).status_code, 200)
        self.employee.refresh_from_db()
        self.assertEqual(evaluate_assignment(self.employee, self.shift).status, "NEED_DATA")

    def test_initial_requires_health_authority_or_authorized_doctor(self):
        self.initial.issuer_kind = Evidence.IssuerKind.EMPLOYER
        self.initial.save()
        self.assertIn("EVIDENCE_SOURCE_INVALID", self.codes())
        self.initial.issuer_kind = Evidence.IssuerKind.AUTHORIZED_DOCTOR
        self.initial.save()
        self.assertEqual(self.codes(), [])

    def test_missing_source_or_refresher_participation_is_incomplete(self):
        for changes in ({"issuer_name": ""}, {"participation_documented": False}):
            with self.subTest(changes=changes), transaction.atomic():
                Evidence.objects.filter(pk=self.refresher.pk).update(**changes)
                self.assertEqual(evaluate_assignment(self.employee, self.shift).status, "NEED_DATA")
                transaction.set_rollback(True)

    def test_refresher_expiry_is_capped_at_24_months_even_if_manually_extended(self):
        Evidence.objects.filter(pk=self.refresher.pk).update(
            issued_on=date(2024, 11, 22), valid_from=date(2024, 11, 22), valid_until=date(2030, 1, 1),
        )
        self.assertIn("DOCUMENT_EXPIRED", self.codes())
        Evidence.objects.filter(pk=self.refresher.pk).update(issued_on=date(2024, 11, 23), valid_from=date(2024, 11, 23))
        self.assertEqual(self.codes(), [])

    def test_valid_alternative_refresher_can_replace_an_invalid_record(self):
        Evidence.objects.filter(pk=self.refresher.pk).update(participation_documented=False)
        self.refresher.pk = None
        self.refresher.reference = "NV01-REFRESHER-VALID"
        self.refresher.save()
        self.assertEqual(self.codes(), [])

    def test_publication_rechecks_new_ifsg_facts_and_rolls_back(self):
        for code in ("NV01", "NV05"):
            assign_employee(self.manager, self.shift.code, code)
        Evidence.objects.filter(pk=self.refresher.pk).update(participation_documented=False)
        with self.assertRaises(AssignmentRejected):
            publish_shift(self.manager, self.shift.code)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.DRAFT)
        self.assertEqual(self.shift.assignment_set.count(), 2)

    def test_new_profile_and_source_fields_are_protected_against_stale_updates(self):
        token = employee_edit_token(self.employee)
        Employee.objects.filter(pk=self.employee.pk).update(first_food_activity_on=None)
        with self.assertRaises(ValidationError):
            save_employee(self.hr, **employee_values(self.employee, expected_state=token))
        self.employee.refresh_from_db()
        self.assertIsNone(self.employee.first_food_activity_on)
        token = evidence_edit_token(self.refresher)
        Evidence.objects.filter(pk=self.refresher.pk).update(issuer_name="Nguồn đã sửa")
        with self.assertRaises(ValidationError):
            save_evidence(self.hr, self.employee.pk, **evidence_values(self.refresher, expected_state=token))
        self.refresher.refresh_from_db()
        self.assertEqual(self.refresher.issuer_name, "Nguồn đã sửa")

    def test_lmhv_has_no_invented_fixed_renewal_period(self):
        record = Evidence.objects.get(reference="NV01-LMHV")
        self.assertIsNone(record.valid_until)
        self.assertFalse(record.evidence_type.expiry_required)
        record.issued_on = record.valid_from = date(2020, 1, 1)
        record.save()
        self.assertEqual(self.codes(), [])


class LegalScheduleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()

    def setUp(self):
        self.employee = Employee.objects.get(code="NV01")

    def candidate(self, end_hour, end_minute=0, **kwargs):
        return Shift(
            code="LEGAL", branch=self.shift.branch, position=self.shift.position, required_count=1,
            start_at=berlin_time(11, 24, 9), end_at=berlin_time(11, 24, end_hour, end_minute), **kwargs,
        )

    def test_six_hours_is_valid_but_six_hours_one_minute_requires_pause(self):
        self.assertEqual(evaluate_assignment(self.employee, self.candidate(15)).status, "OK")
        result = evaluate_assignment(self.employee, self.candidate(15, 1))
        self.assertIn("BREAK_INVALID", [issue.code for issue in result.issues])

    def test_pause_29_minutes_is_not_30_and_15_minutes_is_minimum_segment(self):
        for minutes, end_hour, ok in ((14, 14, False), (15, 14, True), (29, 17, False), (30, 17, True)):
            with self.subTest(minutes=minutes):
                candidate = self.candidate(end_hour, break_start=berlin_time(11, 24, 12),
                                           break_end=berlin_time(11, 24, 12) + timedelta(minutes=minutes))
                self.assertEqual(evaluate_assignment(self.employee, candidate).status == "OK", ok)

    def test_sufficient_pause_total_does_not_allow_more_than_six_hours_continuous_work(self):
        result = evaluate_assignment(self.employee, self.candidate(
            17, 30, break_start=berlin_time(11, 24, 15, 1), break_end=berlin_time(11, 24, 15, 31),
        ))
        self.assertTrue(any("liên tục quá 6 giờ" in issue.message for issue in result.issues))

    def test_over_nine_hours_requires_45_minutes_and_still_exceeds_m3_cap(self):
        result = evaluate_assignment(self.employee, self.candidate(
            19, break_start=berlin_time(11, 24, 12), break_end=berlin_time(11, 24, 12, 30),
        ))
        self.assertIn("HOURS_EXCEEDED", [issue.code for issue in result.issues])
        self.assertTrue(any("45 phút" in issue.message for issue in result.issues))

    def test_no_average_data_means_no_automatic_ten_hour_exception(self):
        result = evaluate_assignment(self.employee, self.candidate(
            18, break_start=berlin_time(11, 24, 12), break_end=berlin_time(11, 24, 12, 30),
        ))
        self.assertEqual([issue.code for issue in result.issues], ["HOURS_EXCEEDED"])

    def test_invalid_break_prevents_assignment_and_publication(self):
        candidate = self.candidate(17)
        candidate.save()
        with self.assertRaises(AssignmentRejected):
            assign_employee(self.manager, candidate.code, self.employee.code)
        self.assertFalse(candidate.assignment_set.exists())
        Assignment.objects.create(shift=candidate, employee=self.employee)
        with self.assertRaises(AssignmentRejected):
            publish_shift(self.manager, candidate.code)
        candidate.refresh_from_db()
        self.assertEqual(candidate.status, Shift.Status.DRAFT)

    def test_24_hour_limit_crosses_midnight_in_both_insertion_orders(self):
        for later_first in (False, True):
            with self.subTest(later_first=later_first), transaction.atomic():
                night = Shift.objects.create(
                    code="LEGAL-NIGHT", branch=self.shift.branch, position=self.shift.position, required_count=1,
                    start_at=berlin_time(11, 23, 22), end_at=berlin_time(11, 24, 6),
                    break_start=berlin_time(11, 23, 23, 45), break_end=berlin_time(11, 24, 0, 15),
                )
                later = self.candidate(17, 31)
                later.code = "LEGAL-LATER"
                later.start_at = berlin_time(11, 24, 17)
                later.save()
                first, second = (later, night) if later_first else (night, later)
                assign_employee(self.manager, first.code, self.employee.code)
                with self.assertRaises(AssignmentRejected) as error:
                    assign_employee(self.manager, second.code, self.employee.code)
                self.assertIn("HOURS_EXCEEDED", [issue.code for issue in error.exception.evaluation.issues])
                self.assertFalse(second.assignment_set.exists())
                transaction.set_rollback(True)

    @patch("lichca.compliance_rules.timezone", wraps=timezone)
    def test_midyear_sunday_quota_counts_only_dates_on_or_after_start(self, compliance_clock):
        # Assess the future 29 November shift before its potential rest debt is due.
        compliance_clock.now.return_value = berlin_time(11, 27, 8)
        self.employee.started_on = date(2026, 6, 1)
        self.employee.save()
        shift = Shift.objects.get(code="CA04")
        scoped, quota = sundays_in_employment_year(self.employee.started_on, 2026)
        self.assertEqual((len(scoped), quota), (30, 9))
        baseline = SundayBaseline.objects.filter(employee=self.employee)
        baseline.filter(sunday_date__lt=self.employee.started_on).delete()
        baseline.update(worked_elsewhere=True)
        baseline.filter(sunday_date__in=(*scoped[:8], date(2026, 11, 29))).update(worked_elsewhere=False)
        with self.assertRaises(AssignmentRejected) as error:
            assign_employee(self.manager, shift.code, self.employee.code)
        self.assertEqual(error.exception.evaluation.issues[0].code, "SUNDAY_QUOTA")
        self.assertFalse(shift.assignment_set.exists())
        baseline.filter(sunday_date=scoped[8]).update(worked_elsewhere=False)
        self.assertEqual(assign_employee(self.manager, shift.code, self.employee.code)[1], 1)


class LegalPrivacyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.receiver = get_user_model().objects.create_user(username="legal_cn02")
        cls.branch = Branch.objects.get(code="CN02")
        ManagerBranch.objects.create(user=cls.receiver, branch=cls.branch)

    def setUp(self):
        self.client.force_login(self.receiver)
        self.target = Shift.objects.create(
            code="LEGAL-REMOTE", branch=self.branch, position=self.shift.position, required_count=1,
            start_at=self.shift.start_at, end_at=self.shift.end_at,
            break_start=self.shift.break_start, break_end=self.shift.break_end,
        )

    def test_receiving_manager_sees_condition_status_without_private_evidence_facts(self):
        Evidence.objects.filter(reference="NV01-GIAY_BEP").update(valid_until=date(2026, 11, 22))
        url = reverse("lichca:shift_assign", args=[self.target.pk])
        response = self.client.post(url, {"employee": "NV01"})
        self.assertContains(response, "Liên hệ Nhân sự")
        for private in ("22/11/2026", "GIAY_BEP", "Gesundheitsamt mẫu"):
            self.assertNotContains(response, private)
        self.assertFalse(self.target.assignment_set.exists())

    def test_publication_and_published_review_also_hide_private_facts(self):
        assign_employee(self.receiver, self.target.code, "NV01")
        Evidence.objects.filter(reference="NV01-GIAY_BEP").update(valid_until=date(2026, 11, 22))
        response = self.client.post(reverse("lichca:shift_publish", args=[self.target.pk]))
        self.assertNotContains(response, "22/11/2026")
        self.target.refresh_from_db()
        self.assertEqual(self.target.status, Shift.Status.DRAFT)
        Shift.objects.filter(pk=self.target.pk).update(
            status=Shift.Status.PUBLISHED, published_by=self.receiver, published_at=berlin_time(11, 20, 9),
        )
        from unittest.mock import patch
        with patch("lichca.services.timezone.now", return_value=berlin_time(11, 20, 9)):
            response = self.client.get(reverse("lichca:shift_detail", args=[self.target.pk]))
        self.assertContains(response, "Liên hệ Nhân sự")
        self.assertNotContains(response, "22/11/2026")
