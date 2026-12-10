from datetime import UTC, date, datetime, timedelta
from io import StringIO
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse

from .compliance_rules import age_on, is_night_worker, night_days, period_total
from .compliance_services import (
    branch_token, catalog_token, claim_open_shift, decide_open_claim, record_token,
    save_branch_policy, save_custom_type, save_record,
)
from .holidays import STATES, easter, holidays
from .models import (
    Assignment, AveragingPeriod, Branch, CompensationDebt, Employee, Evidence, EvidenceType,
    ExternalWork, ManagerBranch, OpenShiftClaim, Position, ProtectedRest, Shift, SundayBaseline,
)
from .services import AssignmentRejected, adjust_published_shift, assign_employee, create_shift, evaluate_assignment, publish_shift, recheck_published_shifts
from .state_tokens import shift_adjustment_token
from .test_assignments import make_hr

ZONE = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 11, 20, 8, tzinfo=UTC)


def stamp(day, hour=0, minute=0):
    return datetime.combine(date.fromisoformat(day), datetime.min.time(), ZONE) + timedelta(hours=hour, minutes=minute)


class FederalHolidayTests(SimpleTestCase):
    def test_all_sixteen_states_have_nine_national_holidays(self):
        national = {date(2026, 1, 1), date(2026, 4, 3), date(2026, 4, 6), date(2026, 5, 1), date(2026, 5, 14), date(2026, 5, 25), date(2026, 10, 3), date(2026, 12, 25), date(2026, 12, 26)}
        self.assertEqual(len(STATES), 16)
        for state in STATES:
            with self.subTest(state=state):
                self.assertTrue(national <= holidays(2026, state).keys())

    def test_regional_holidays_are_scoped_to_the_correct_states(self):
        cases = [(date(2026, 1, 6), {"BW", "BY", "ST"}), (date(2026, 3, 8), {"BE", "MV"}),
                 (date(2026, 6, 4), {"BW", "BY", "HE", "NW", "RP", "SL"}), (date(2026, 8, 15), {"SL"}),
                 (date(2026, 9, 20), {"TH"}), (date(2026, 10, 31), {"BB", "HB", "HH", "MV", "NI", "SN", "ST", "SH", "TH"}),
                 (date(2026, 11, 1), {"BW", "BY", "NW", "RP", "SL"}), (date(2026, 11, 18), {"SN"})]
        for day, expected in cases:
            with self.subTest(day=day):
                self.assertEqual({state for state in STATES if day in holidays(day.year, state)}, expected)

    def test_municipal_holidays_need_explicit_location_flags(self):
        self.assertNotIn(date(2026, 8, 8), holidays(2026, "BY"))
        self.assertIn(date(2026, 8, 8), holidays(2026, "BY", augsburg_peace=True))
        self.assertIn(date(2026, 8, 15), holidays(2026, "BY", local_assumption=True))
        for state in ("SN", "TH"):
            self.assertIn(date(2026, 6, 4), holidays(2026, state, local_corpus_christi=True))

    def test_easter_and_one_time_holidays_do_not_spread_to_other_years(self):
        self.assertEqual(easter(2026), date(2026, 4, 5))
        self.assertIn(date(2025, 5, 8), holidays(2025, "BE"))
        self.assertNotIn(date(2026, 5, 8), holidays(2026, "BE"))
        self.assertIn(date(2026, 4, 5), holidays(2026, "BB"))
        self.assertNotIn(date(2026, 4, 5), holidays(2026, "BE"))

    def test_unknown_state_and_unverified_calendar_year_are_rejected(self):
        for year, state in ((2026, "XX"), (1900, "BE"), (2100, "BE")):
            with self.assertRaises(ValueError):
                holidays(year, state)

    def test_night_work_threshold_excludes_exactly_two_hours(self):
        branch = Branch(code="CLOCK", name="Đồng hồ", federal_state="BE")
        start = stamp("2026-11-23", 23)
        exact = Shift(branch=branch, start_at=start, end_at=start + timedelta(hours=2))
        self.assertEqual(night_days([exact]), set())
        exact.end_at += timedelta(minutes=1)
        self.assertEqual(night_days([exact]), {date(2026, 11, 23)})


class ExpandedComplianceTests(TestCase):
    def test_self_service_document_link_and_legacy_filter_offer_standard_types(self):
        employee = Employee.objects.get(code="NV02")
        employee.user = get_user_model().objects.create_user("document_self_service")
        employee.save(update_fields=["user"])
        self.client.force_login(employee.user)
        url = reverse("lichca:evidence_submit")
        self.assertContains(self.client.get(reverse("lichca:my_profile")), f'href="{url}"')
        legacy_url = url + "?category=DOCUMENT"
        form = self.client.get(legacy_url).context["form"]
        self.assertSetEqual(set(form.fields["evidence_type"].queryset.values_list("code", flat=True)),
                            {"IFSG_DAU", "IFSG_NHAC", "LMHV_SCHULUNG"})
        response = self.client.post(legacy_url, {
            "expected_state": form.initial["expected_state"],
            "evidence_type": EvidenceType.objects.get(code="LMHV_SCHULUNG").pk,
            "reference": "NV02-LMHV-TU-KHAI", "issuer_name": "Đơn vị mẫu",
            "issued_on": "2026-11-20", "valid_from": "2026-11-20",
        })
        self.assertRedirects(response, reverse("lichca:my_profile"))
        self.assertTrue(employee.evidence_submissions.filter(
            reference="NV02-LMHV-TU-KHAI", status="PENDING",
        ).exists())
        self.assertEqual(self.client.get("/doi-ca/").context["selected_status"], "")

    def test_branch_policy_index_and_evidence_edit_link_keep_hr_scope(self):
        index = "/nhan-su/chinh-sach/"
        employee = Employee.objects.get(code="NV02")
        evidence = employee.evidence_set.first()
        details = reverse("lichca:employee_detail", args=[employee.pk])
        edit = reverse("lichca:evidence_edit", args=[employee.pk, evidence.pk])
        self.client.force_login(self.hr)
        response = self.client.get(index)
        self.assertEqual(response.context["branches"], [self.branch])
        self.assertContains(response, reverse("lichca:branch_policy", args=[self.branch.pk]))
        self.assertContains(self.client.get(details), f'aria-label="Sửa minh chứng {evidence.reference}"')
        self.assertEqual(self.client.get(edit).status_code, 200)
        outsider = get_user_model().objects.create_user("policy_outsider")
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(index).status_code, 403)
        self.assertEqual(self.client.get(edit).status_code, 404)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(index).status_code, 200)
        self.assertEqual(self.client.get(edit).status_code, 200)

    @classmethod
    def setUpTestData(cls):
        cls.manager = get_user_model().objects.create_user("expanded_manager")
        call_command("seed_demo", manager=cls.manager.username, stdout=StringIO())
        cls.branch = Branch.objects.get(code="CN01")
        cls.hr = make_hr(cls.branch, username="expanded_hr")
        cls.operations = get_user_model().objects.create_user("expanded_operations")
        ManagerBranch.objects.create(user=cls.operations, branch=cls.branch, role="OPERATIONS")

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)
        self.employee = Employee.objects.get(code="NV01")
        self.branch.refresh_from_db()
        self.number = 0

    def shift(self, *, start=None, work=240, pause=None, required=1):
        self.number += 1
        start = start or stamp("2026-11-24", 9)
        pause = (45 if work > 540 else (30 if work > 360 else 0)) if pause is None else pause
        return create_shift(self.manager, code=f"EXP-{self.number}", branch=self.branch, position=Position.objects.get(code="BEP"),
            start_at=start, end_at=start + timedelta(minutes=work + pause), required_count=required,
            breaks=[(start + timedelta(minutes=work // 2), start + timedelta(minutes=work // 2 + pause))] if pause else [])

    def codes(self, shift, employee=None):
        return [issue.code for issue in evaluate_assignment(employee or self.employee, shift).issues]

    def period(self, kind="NORMAL_24W", complete=True):
        start = date(2026, 7, 1) if kind.startswith("NORMAL") else date(2026, 11, 1)
        end = start + timedelta(days=167 if kind == "NORMAL_24W" else 27)
        record = AveragingPeriod(employee=self.employee, kind=kind, start_on=start, end_on=end, external_data_complete=complete, reference="Khai báo hư cấu đã xác minh", verified_by=self.hr)
        record.full_clean()
        record.save()
        return record

    def save_rest(self, *, kind="SUNDAY", source="2026-11-29", rest="2026-12-01", hours=35, start_hour=0):
        values = dict(kind=kind, source_day=date.fromisoformat(source), rest_on=date.fromisoformat(rest),
                      start_at=stamp(rest, start_hour), end_at=stamp(rest, start_hour) + timedelta(hours=hours), reference="Khoảng nghỉ được HR xác minh")
        return save_record(self.hr, self.employee.pk, "rest", values, expected_state=record_token(self.employee))

    def sunday_shift(self):
        SundayBaseline.objects.filter(employee=self.employee, sunday_date=date(2026, 1, 4)).update(worked_elsewhere=False)
        return self.shift(start=stamp("2026-11-29", 9))

    def reopened_shift(self):
        shift = self.shift()
        assign_employee(self.manager, shift.code, self.employee.code)
        publish_shift(self.manager, shift.code)
        self.employee.active = False
        self.employee.save(update_fields=["active"])
        recheck_published_shifts()
        shift.refresh_from_db()
        row = shift.assignment_set.get(removed_at__isnull=True)
        adjust_published_shift(self.manager, shift.code, action="remove", assignment=row.pk,
                               expected_state=shift_adjustment_token(shift, list(shift.assignment_set.all()), shift.events.latest("pk").pk))
        shift.refresh_from_db()
        return shift

    def test_default_dataset_has_only_three_standard_certificates(self):
        self.assertSetEqual(set(EvidenceType.objects.values_list("code", flat=True)), {"IFSG_DAU", "IFSG_NHAC", "LMHV_SCHULUNG"})
        self.assertFalse(Evidence.objects.filter(reference__contains="GIAY_BEP").exists())
        nv02 = Employee.objects.get(code="NV02")
        self.assertIn("DOCUMENT_EXPIRED", self.codes(self.shift(), nv02))

    def test_nine_hours_requires_a_verified_complete_average_period(self):
        shift = self.shift(work=540)
        self.assertIn("HOURS_EXCEEDED", self.codes(shift))
        period = self.period(complete=False)
        self.assertIn("HOURS_EXCEEDED", self.codes(shift))
        period.external_data_complete = True
        period.save()
        self.assertEqual(self.codes(shift), [])
        assign_employee(self.manager, shift.code, self.employee.code)
        self.assertEqual(shift.assignment_set.count(), 1)

    def test_exactly_ten_hours_with_45_minute_pause_is_accepted(self):
        self.period()
        self.assertEqual(self.codes(self.shift(work=600)), [])
        self.assertIn("HOURS_EXCEEDED", self.codes(self.shift(start=stamp("2026-11-26", 7), work=601)))

    def test_over_nine_hours_still_requires_45_minutes_pause(self):
        self.period()
        self.assertIn("BREAK_INVALID", self.codes(self.shift(work=570, pause=30)))
        self.assertEqual(self.codes(self.shift(work=570, pause=45)), [])

    def test_night_worker_needs_the_shorter_average_period(self):
        self.employee.night_worker = True
        self.employee.save()
        self.period()
        shift = self.shift(work=540, start=stamp("2026-11-23", 23))
        self.assertIn("HOURS_EXCEEDED", self.codes(shift))
        self.period(kind="NIGHT_4W")
        self.assertEqual(self.codes(shift), [])

    def test_48_distinct_nights_trigger_night_worker_automatically(self):
        rows = []
        for number in range(48):
            start = stamp("2026-01-01", 23) + timedelta(days=number * 3)
            rows.append(Shift(branch=self.branch, start_at=start, end_at=start + timedelta(hours=3)))
        self.assertFalse(is_night_worker(self.employee, rows[:47], 2026))
        self.assertTrue(is_night_worker(self.employee, rows, 2026))
        self.assertEqual(len(night_days(rows)), 48)

    def test_month_period_must_match_calendar_boundaries(self):
        period = AveragingPeriod(employee=self.employee, kind="NIGHT_1M", start_on=date(2026, 11, 1), end_on=date(2026, 11, 30), reference="Test", verified_by=self.hr)
        period.full_clean()
        period.start_on = date(2026, 11, 2)
        with self.assertRaises(ValidationError):
            period.full_clean()

    def test_average_counts_outside_work_and_a_later_short_shift(self):
        period = self.period()
        rows = []
        day = period.start_on
        while day <= period.end_on:
            if day.weekday() < 6 and day != date(2026, 11, 24):
                rows.append(ExternalWork(employee=self.employee, start_at=stamp(day.isoformat(), 8), end_at=stamp(day.isoformat(), 16), federal_state="BE", reference="Khai báo đầy đủ", verified_by=self.hr))
            day += timedelta(days=1)
        ExternalWork.objects.bulk_create(rows)
        shift = self.shift(work=540)
        duration, limit = period_total(period, rows + [shift])
        self.assertEqual(duration - limit, timedelta(hours=1))
        self.assertIn("AVERAGE_EXCEEDED", self.codes(shift))

    def test_outside_work_blocks_overlap_and_preserves_assignment_count(self):
        data = dict(start_at=stamp("2026-11-24", 8), end_at=stamp("2026-11-24", 12), break_start=None, break_end=None, federal_state="BE", restaurant_rest_exception=False, reference="Khai báo nơi khác")
        save_record(self.hr, self.employee.pk, "external", data, expected_state=record_token(self.employee))
        shift = self.shift()
        self.assertIn("OVERLAP", self.codes(shift))
        with self.assertRaises(AssignmentRejected):
            assign_employee(self.manager, shift.code, self.employee.code)
        self.assertFalse(shift.assignment_set.exists())

    def test_ten_hour_rest_needs_branch_exception_and_creates_a_debt(self):
        first = self.shift(start=stamp("2026-11-23", 6))
        second = self.shift(start=stamp("2026-11-23", 20))
        assign_employee(self.manager, first.code, self.employee.code)
        self.assertIn("REST_SHORT", self.codes(second))
        self.branch.restaurant_rest_exception = True
        self.branch.save()
        self.assertEqual(self.codes(second), [])
        assign_employee(self.manager, second.code, self.employee.code)
        self.assertEqual(CompensationDebt.objects.get(employee=self.employee, kind="REST12").status, "OPEN")

    def test_twelve_hour_recovery_settles_short_rest_and_is_protected(self):
        self.branch.restaurant_rest_exception = True
        self.branch.save()
        first = self.shift(start=stamp("2026-11-23", 6))
        second = self.shift(start=stamp("2026-11-23", 20))
        assign_employee(self.manager, first.code, self.employee.code)
        assign_employee(self.manager, second.code, self.employee.code)
        self.save_rest(kind="REST12", source="2026-11-23", rest="2026-11-24", hours=12, start_hour=1)
        self.assertEqual(CompensationDebt.objects.get(employee=self.employee, kind="REST12").status, "FULFILLED")
        self.assertIn("PROTECTED_REST_CONFLICT", self.codes(self.shift(start=stamp("2026-11-24", 4), work=60)))

    def test_rest_shorter_than_ten_hours_is_never_granted_by_restaurant_flag(self):
        self.branch.restaurant_rest_exception = True
        self.branch.save()
        first = self.shift(start=stamp("2026-11-23", 6))
        assign_employee(self.manager, first.code, self.employee.code)
        self.assertIn("REST_SHORT", self.codes(self.shift(start=stamp("2026-11-23", 19, 59))))

    def test_sunday_debt_deadline_and_day_off_35_hours(self):
        shift = self.sunday_shift()
        assign_employee(self.manager, shift.code, self.employee.code)
        debt = CompensationDebt.objects.get(employee=self.employee, kind="SUNDAY")
        self.assertEqual(debt.due_at, stamp("2026-12-13").astimezone(UTC))
        rest = self.save_rest()
        debt.refresh_from_db()
        self.assertEqual((debt.status, debt.rest_id), ("FULFILLED", rest.pk))
        self.assertIn("PROTECTED_REST_CONFLICT", self.codes(self.shift(start=stamp("2026-12-01", 10))))

    def test_missing_day_off_is_tracked_then_blocks_after_due_date(self):
        shift = self.sunday_shift()
        assign_employee(self.manager, shift.code, self.employee.code)
        candidate = self.shift(start=stamp("2026-12-14", 10))
        with patch("django.utils.timezone.now", return_value=stamp("2026-12-13").astimezone(UTC)):
            self.assertIn("COMPENSATION_OVERDUE", self.codes(candidate))
            recheck_published_shifts()
        self.assertEqual(CompensationDebt.objects.get(employee=self.employee, kind="SUNDAY").status, "OVERDUE")

    def test_holiday_debt_uses_eight_weeks_and_state_calendar(self):
        shift = self.shift(start=stamp("2026-12-25", 10))
        assign_employee(self.manager, shift.code, self.employee.code)
        debt = CompensationDebt.objects.get(employee=self.employee, kind="HOLIDAY")
        self.assertEqual(debt.due_at, stamp("2027-02-19").astimezone(UTC))

    def test_invalid_short_rest_day_and_stale_hr_form_leave_database_unchanged(self):
        with self.assertRaises(ValidationError):
            self.save_rest(hours=34)
        self.assertFalse(ProtectedRest.objects.exists())
        token = record_token(self.employee)
        self.period()
        with self.assertRaises(ValidationError):
            save_record(self.hr, self.employee.pk, "rest", {}, expected_state=token)
        self.assertFalse(ProtectedRest.objects.exists())

    def test_rest_day_cannot_overlap_an_existing_external_work_declaration(self):
        ExternalWork.objects.create(employee=self.employee, start_at=stamp("2026-12-01", 10), end_at=stamp("2026-12-01", 12), federal_state="BE", reference="Nơi khác", verified_by=self.hr)
        with self.assertRaises(ValidationError):
            self.save_rest()
        self.assertFalse(ProtectedRest.objects.exists())

    def test_tariff_ten_sundays_requires_branch_and_employee_evidence(self):
        self.branch.sunday_minimum = 10
        with self.assertRaises(ValidationError):
            self.branch.full_clean()
        self.branch.tariff_reference = "Thỏa ước mẫu"
        self.branch.save()
        sundays = list(SundayBaseline.objects.filter(employee=self.employee).order_by("sunday_date"))
        SundayBaseline.objects.filter(employee=self.employee).update(worked_elsewhere=True)
        SundayBaseline.objects.filter(pk__in=[row.pk for row in sundays[-11:]]).update(worked_elsewhere=False)
        shift = self.shift(start=stamp("2026-11-29", 9))
        self.assertIn("SUNDAY_QUOTA", self.codes(shift))
        self.employee.tariff_reference = "Hợp đồng nhân viên thuộc thỏa ước mẫu"
        self.employee.save()
        self.assertNotIn("SUNDAY_QUOTA", self.codes(shift))

    def test_unknown_birth_date_does_not_default_to_adult_rules(self):
        self.employee.date_of_birth = None
        self.employee.save()
        self.assertIn("NEED_DATA", self.codes(self.shift()))

    def test_minor_seven_hour_shift_requires_an_hour_break(self):
        self.employee.date_of_birth = date(2010, 1, 1)
        self.employee.save()
        self.assertIn("BREAK_INVALID", self.codes(self.shift(work=420, pause=30)))
        self.assertEqual(self.codes(self.shift(work=420, pause=60)), [])

    def test_minor_five_hours_requires_30_minutes_and_12_hours_rest(self):
        self.employee.date_of_birth = date(2010, 1, 1)
        self.employee.save()
        self.assertIn("BREAK_INVALID", self.codes(self.shift(work=300, pause=0)))
        first = self.shift(start=stamp("2026-11-23", 9))
        assign_employee(self.manager, first.code, self.employee.code)
        self.assertIn("REST_SHORT", self.codes(self.shift(start=stamp("2026-11-24", 0))))

    def test_minor_daily_and_weekly_caps_and_night_limit(self):
        self.employee.date_of_birth = date(2010, 1, 1)
        self.employee.save()
        self.period()
        self.assertIn("HOURS_EXCEEDED", self.codes(self.shift(work=481, pause=60)))
        self.assertIn("MINOR_NIGHT", self.codes(self.shift(start=stamp("2026-11-24", 22), work=60)))
        for day in range(23, 28):
            shift = self.shift(start=stamp(f"2026-11-{day}", 9), work=480, pause=60)
            Assignment.objects.create(employee=self.employee, shift=shift)
        self.assertIn("MINOR_WEEK", self.codes(self.shift(start=stamp("2026-11-28", 9), work=60)))

    def test_minor_special_holidays_and_two_free_sundays(self):
        self.employee.date_of_birth = date(2010, 1, 1)
        self.employee.save()
        self.assertIn("MINOR_HOLIDAY", self.codes(self.shift(start=stamp("2026-12-25", 9))))
        self.assertIn("MINOR_HOLIDAY", self.codes(self.shift(start=stamp("2026-12-24", 13))))
        sundays = SundayBaseline.objects.filter(employee=self.employee, sunday_date__month=11)
        sundays.update(worked_elsewhere=True)
        self.assertIn("MINOR_SUNDAY", self.codes(self.shift(start=stamp("2026-11-29", 9))))

    def test_lmhv_equivalent_professional_qualification_is_recorded_by_hr(self):
        Evidence.objects.filter(employee=self.employee, evidence_type__code="LMHV_SCHULUNG").delete()
        shift = self.shift()
        self.assertIn("EVIDENCE_MISSING", self.codes(shift))
        self.employee.food_qualification_reference = "Bằng nghề tương ứng đã xác minh"
        self.employee.save()
        self.assertNotIn("EVIDENCE_MISSING", self.codes(shift))

    def test_hr_custom_certificate_is_scoped_and_cannot_modify_standard_types(self):
        values = dict(code="CUSTOM-TEST", name="Chứng từ riêng", branch=self.branch, category="DOCUMENT", expiry_required=True, active=True)
        custom = save_custom_type(self.hr, values, [Position.objects.get(code="BEP")], expected_state=catalog_token(self.hr))
        self.assertTrue(custom.is_custom)
        self.assertIn("EVIDENCE_MISSING", self.codes(self.shift()))
        outsider = get_user_model().objects.create_user("custom_outsider")
        with self.assertRaises(PermissionDenied):
            save_custom_type(outsider, values | {"code": "CUSTOM-OTHER"}, [], expected_state=catalog_token(outsider))
        custom_mgr = save_custom_type(self.manager, values | {"code": "CUSTOM-MGR"}, [], expected_state=catalog_token(self.manager))
        self.assertTrue(custom_mgr.is_custom)
        with self.assertRaises(ValidationError):
            save_custom_type(self.hr, values | {"code": "IFSG_DAU"}, [], expected_state=catalog_token(self.hr))

    def test_manager_cannot_reduce_or_cancel_but_operations_can(self):
        shift = self.reopened_shift()
        token = shift_adjustment_token(shift, list(shift.assignment_set.filter(removed_at__isnull=True)), shift.events.latest("pk").pk)
        outsider = get_user_model().objects.create_user("cancel_outsider")
        with self.assertRaises(PermissionDenied):
            adjust_published_shift(outsider, shift.code, action="cancel", expected_state=token, reason="Lý do vận hành")
        result = adjust_published_shift(self.manager, shift.code, action="cancel", expected_state=token, reason="Lý do vận hành")
        self.assertEqual(result.status, "CANCELLED")

    def test_open_claim_three_role_flow_and_capacity_recheck(self):
        shift = self.reopened_shift()
        users = []
        for code in ("NV04", "NV05"):
            employee = Employee.objects.get(code=code)
            user = get_user_model().objects.create_user("claim_" + code)
            employee.user = user
            employee.save(update_fields=["user"])
            users.append(user)
        first = claim_open_shift(users[0], shift.pk)
        self.assertEqual(claim_open_shift(users[0], shift.pk).pk, first.pk)
        second = claim_open_shift(users[1], shift.pk)
        decide_open_claim(self.manager, first.pk, approve=True)
        decide_open_claim(self.manager, first.pk, approve=True)
        self.assertEqual(shift.assignment_set.filter(removed_at__isnull=True).count(), 1)
        self.assertEqual(shift.assignment_set.get(removed_at__isnull=True).state, "PENDING")
        with self.assertRaises(AssignmentRejected):
            decide_open_claim(self.manager, second.pk, approve=True)
        second.refresh_from_db()
        self.assertEqual(second.status, "PENDING")

    def test_hr_pages_render_and_enforce_scope_csrf_and_stale_tokens(self):
        url = reverse("lichca:employee_compliance", args=[self.employee.pk])
        self.client.force_login(self.hr)
        for kind in ("average", "external", "rest"):
            self.assertContains(self.client.get(url, {"kind": kind}), "Giờ làm và nghỉ bù")
        self.assertEqual(self.client.get(reverse("lichca:custom_types")).status_code, 200)
        self.assertEqual(self.client.get(reverse("lichca:branch_policy", args=[self.branch.pk])).status_code, 200)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.hr)
        self.assertEqual(client.post(url, {"record_kind": "average"}).status_code, 403)
        outsider = get_user_model().objects.create_user("hr_page_outsider")
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(reverse("lichca:custom_types")).status_code, 403)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(reverse("lichca:custom_types")).status_code, 200)

    def test_branch_policy_requires_current_snapshot_and_hr_scope(self):
        token = branch_token(self.branch)
        data = dict(federal_state="BY", restaurant_rest_exception=True)
        outsider = get_user_model().objects.create_user("policy_save_outsider")
        with self.assertRaises(PermissionDenied):
            save_branch_policy(outsider, self.branch.pk, data, expected_state=token)
        save_branch_policy(self.manager, self.branch.pk, data, expected_state=token)
        with self.assertRaises(ValidationError):
            save_branch_policy(self.hr, self.branch.pk, dict(federal_state="BE"), expected_state=token)
        self.assertEqual(Branch.objects.get(pk=self.branch.pk).federal_state, "BY")

    def test_manager_cannot_verify_employee_submitted_evidence(self):
        from .profile_services import decide_evidence, review_token, submission_token, submit_evidence
        user = get_user_model().objects.create_user("legal_submitter")
        self.employee.user = user
        self.employee.save(update_fields=["user"])
        item = submit_evidence(user, expected_state=submission_token(self.employee), evidence_type=EvidenceType.objects.get(code="LMHV_SCHULUNG"),
            issued_on=date(2026, 11, 19), valid_from=date(2026, 11, 19), valid_until=None, reference="LEGAL-SELF-TRAINING", issuer_name="Đơn vị đào tạo mẫu")
        with self.assertRaises(PermissionDenied):
            decide_evidence(user, item.pk, action="approve", expected_state=review_token(item))
        self.assertFalse(Evidence.objects.filter(reference=item.reference).exists())
        decide_evidence(self.manager, item.pk, action="approve", expected_state=review_token(item))
        self.assertEqual(Evidence.objects.get(reference=item.reference).verified_by_id, self.manager.pk)

    def test_compensation_write_failure_rolls_back_the_assignment(self):
        shift = self.sunday_shift()
        with patch("lichca.compliance_rules.CompensationDebt.objects.update_or_create", side_effect=RuntimeError("injected debt failure")), self.assertRaises(RuntimeError):
            assign_employee(self.manager, shift.code, self.employee.code)
        self.assertFalse(shift.assignment_set.exists())
        self.assertFalse(CompensationDebt.objects.exists())

    def test_removing_source_assignment_voids_debt_without_reserving_old_day_off(self):
        from .services import remove_assignment
        shift = self.sunday_shift()
        assignment, _ = assign_employee(self.manager, shift.code, self.employee.code)
        self.save_rest()
        remove_assignment(self.manager, shift.code, assignment.pk)
        self.assertEqual(CompensationDebt.objects.get(employee=self.employee, kind="SUNDAY").status, "VOID")
        self.assertNotIn("PROTECTED_REST_CONFLICT", self.codes(self.shift(start=stamp("2026-12-01", 10))))

    def test_new_outside_work_preserves_truth_and_blocks_then_restores_published_work(self):
        shift = self.shift()
        assignment, _ = assign_employee(self.manager, shift.code, self.employee.code)
        publish_shift(self.manager, shift.code)
        values = dict(start_at=stamp("2026-11-24", 10), end_at=stamp("2026-11-24", 11), break_start=None, break_end=None,
                      federal_state="BE", restaurant_rest_exception=False, reference="Khai báo bổ sung đã kiểm")
        record = save_record(self.hr, self.employee.pk, "external", values, expected_state=record_token(self.employee))
        assignment.refresh_from_db()
        self.assertEqual(assignment.state, "ACTION_REQUIRED")
        save_record(self.hr, self.employee.pk, "external", {}, expected_state=record_token(self.employee), record_id=record.pk, delete=True)
        assignment.refresh_from_db()
        self.assertEqual(assignment.state, "ACTIVE")

    def test_hr_of_other_branch_cannot_write_even_with_a_valid_snapshot(self):
        other = make_hr(Branch.objects.get(code="CN02"), username="legal_other_hr")
        with self.assertRaises(PermissionDenied):
            save_record(other, self.employee.pk, "average", {}, expected_state=record_token(self.employee))
        self.assertFalse(AveragingPeriod.objects.exists())

    def test_day_off_uses_elapsed_hours_through_spring_clock_change(self):
        rest = ProtectedRest(employee=self.employee, kind="SUNDAY", source_day=date(2026, 3, 22), rest_on=date(2026, 3, 29),
            start_at=stamp("2026-03-28", 12), end_at=stamp("2026-03-30", 0), reference="35 giờ thực", verified_by=self.hr)
        self.assertEqual(rest.end_at.astimezone(UTC) - rest.start_at.astimezone(UTC), timedelta(hours=35))
        rest.full_clean()
        rest.end_at -= timedelta(minutes=1)
        with self.assertRaises(ValidationError):
            rest.full_clean()

    def test_malformed_rest_kind_is_a_form_error_and_never_a_server_error(self):
        self.client.force_login(self.hr)
        url = reverse("lichca:employee_compliance", args=[self.employee.pk])
        token = self.client.get(url, {"kind": "rest"}).context["expected_state"]
        response = self.client.post(url, {"record_kind": "rest", "expected_state": token, "source_day": "2026-11-29",
            "rest_on": "2026-12-01", "start_at": "2026-12-01T00:00", "end_at": "2026-12-02T11:00", "reference": "Test"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("kind", response.context["form"].errors)
        self.assertFalse(ProtectedRest.objects.exists())

    def test_hr_form_saves_average_period_with_distinct_record_and_policy_kinds(self):
        self.client.force_login(self.hr)
        url = reverse("lichca:employee_compliance", args=[self.employee.pk])
        token = self.client.get(url).context["expected_state"]
        response = self.client.post(url, {"record_kind": "average", "kind": "NIGHT_1M", "start_on": "2026-11-01",
            "end_on": "2026-11-30", "external_data_complete": "on", "reference": "Đã xác minh", "expected_state": token})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(AveragingPeriod.objects.get(employee=self.employee).kind, "NIGHT_1M")

    def test_minor_evening_exception_needs_verified_school_clearance_for_the_date(self):
        self.employee.date_of_birth = date(2010, 1, 1)
        self.employee.save()
        shift = self.shift(start=stamp("2026-11-24", 19), work=120)
        self.assertIn("MINOR_NIGHT", self.codes(shift))
        self.employee.minor_evening_from = date(2026, 11, 1)
        self.employee.minor_evening_until = date(2026, 11, 30)
        self.employee.minor_evening_reference = "HR đã kiểm lịch học, không có học nghề trước 09:00 hôm sau trong kỳ này"
        self.employee.full_clean()
        self.employee.save()
        self.assertNotIn("MINOR_NIGHT", self.codes(shift))
        self.assertIn("MINOR_NIGHT", self.codes(self.shift(start=stamp("2026-12-01", 19), work=120)))

    def test_date_upper_bound_is_a_validation_error_instead_of_overflow(self):
        period = AveragingPeriod(employee=self.employee, kind="NORMAL_24W", start_on=date(9999, 12, 1), end_on=date(9999, 12, 31),
                                 reference="Test", verified_by=self.hr)
        with self.assertRaises(ValidationError):
            period.full_clean()
        rest = ProtectedRest(employee=self.employee, kind="SUNDAY", source_day=date(9999, 12, 26), rest_on=date(9999, 12, 31),
            start_at=stamp("9999-12-30", 0), end_at=stamp("9999-12-31", 12), reference="Test", verified_by=self.hr)
        with self.assertRaises(ValidationError):
            rest.full_clean()
