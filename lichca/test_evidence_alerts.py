"""Warnings must describe the evidence usable today, including verified IfSG rules."""

from datetime import date
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from .models import Employee, Evidence
from .services import classify_evidence_record, collect_evidence_alerts, evaluate_assignment
from .test_assignments import seed_ca01


class EvidenceAlertConsistencyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()

    today = date(2026, 11, 23)

    def setUp(self):
        self.employee = Employee.objects.get(code="NV02")
        self.paper = Evidence.objects.get(reference="NV02-GIAY_BEP")

    def alerts(self, employee=None):
        return collect_evidence_alerts(
            Employee.objects.filter(pk=(employee or self.employee).pk), today=self.today,
        )

    def renewal(self, **changes):
        values = dict(
            employee=self.employee, evidence_type=self.paper.evidence_type,
            issued_on=self.today, valid_from=date(2026, 12, 1),
            valid_until=date(2027, 12, 1), reference="NV02-FUTURE-PAPER",
            verified_by=self.manager,
        )
        return Evidence.objects.create(**(values | changes))

    def test_future_renewal_keeps_current_expired_warning_on_profile(self):
        self.renewal()
        alert = next(row for row in self.alerts() if row["record"].evidence_type_id == self.paper.evidence_type_id)
        self.assertEqual((alert["code"], alert["record"].pk), ("EXPIRED", self.paper.pk))
        self.client.force_login(self.manager)
        with patch("lichca.views.timezone.localdate", return_value=self.today):
            response = self.client.get(reverse("lichca:employee_detail", args=[self.employee.pk]))
        self.assertContains(response, "Đã hết hạn (22/11/2026)")
        self.assertIn("DOCUMENT_EXPIRED", [issue.code for issue in evaluate_assignment(self.employee, self.shift).issues])

    def test_future_renewal_keeps_the_current_expiring_warning(self):
        self.paper.valid_until = date(2026, 11, 30)
        self.paper.save(update_fields=["valid_until"])
        self.renewal()
        alert = next(row for row in self.alerts() if row["record"].pk == self.paper.pk)
        self.assertEqual(alert["code"], "EXPIRING_SOON")

    def test_only_future_evidence_is_not_labelled_valid(self):
        self.paper.delete()
        record = self.renewal()
        self.assertEqual(classify_evidence_record(record, today=self.today)[0], "NOT_YET_VALID")
        self.assertIn("NOT_YET_VALID", [row["code"] for row in self.alerts()])

    def test_ifsg_refresher_warning_uses_24_month_limit_without_rewriting_record(self):
        record = Evidence.objects.get(reference="NV01-IFSG_NHAC")
        record.issued_on = record.valid_from = date(2024, 11, 22)
        record.valid_until = date(2030, 1, 1)
        record.save()
        original_expiry = record.valid_until
        code, label, _ = classify_evidence_record(record, today=self.today)
        self.assertEqual(code, "EXPIRED")
        self.assertIn("22/11/2026", label)
        self.assertEqual(record.valid_until, original_expiry)
        self.assertIn("EXPIRED", [row["code"] for row in self.alerts(record.employee)])
        self.assertIn("DOCUMENT_EXPIRED", [issue.code for issue in evaluate_assignment(record.employee, self.shift).issues])
        record.refresh_from_db()
        self.assertEqual(record.valid_until, original_expiry)

    def test_unverified_refresher_does_not_hide_expired_verified_record(self):
        record = Evidence.objects.get(reference="NV01-IFSG_NHAC")
        record.valid_until = date(2026, 11, 22)
        record.save(update_fields=["valid_until"])
        replacement = self.renewal(
            employee=record.employee, evidence_type=record.evidence_type,
            valid_from=self.today, issuer_kind=Evidence.IssuerKind.EMPLOYER,
            issuer_name="Đơn vị thử", participation_documented=False,
        )
        self.assertEqual(classify_evidence_record(replacement, today=self.today)[0], "NEED_DATA")
        alert = next(row for row in self.alerts(record.employee) if row["record"].evidence_type_id == record.evidence_type_id)
        self.assertEqual((alert["code"], alert["record"].pk), ("EXPIRED", record.pk))

    def test_initial_certificate_with_unknown_first_activity_needs_data(self):
        record = Evidence.objects.get(reference="NV01-IFSG_DAU")
        record.employee.first_food_activity_on = None
        record.employee.save(update_fields=["first_food_activity_on"])
        self.assertEqual(classify_evidence_record(record, today=self.today)[0], "NEED_DATA")
        self.assertIn("NEED_DATA", [row["code"] for row in self.alerts(record.employee)])

    def test_wrong_ifsg_source_is_not_labelled_valid(self):
        record = Evidence.objects.get(reference="NV01-IFSG_DAU")
        record.issuer_kind = Evidence.IssuerKind.OTHER
        record.save(update_fields=["issuer_kind"])
        self.assertEqual(classify_evidence_record(record, today=self.today)[0], "INVALID_EVIDENCE")

    def test_usable_renewal_suppresses_old_expired_and_future_records(self):
        self.renewal()
        self.renewal(reference="NV02-CURRENT-PAPER", valid_from=self.today)
        self.assertFalse(any(row["record"].evidence_type_id == self.paper.evidence_type_id for row in self.alerts()))
        self.assertEqual(evaluate_assignment(self.employee, self.shift).status, "OK")

    def test_expiry_is_inclusive_and_missing_expiry_is_still_unknown(self):
        self.paper.valid_until = self.today
        self.assertEqual(classify_evidence_record(self.paper, today=self.today)[0], "EXPIRING_SOON")
        self.paper.valid_until = None
        self.assertEqual(classify_evidence_record(self.paper, today=self.today)[0], "MISSING_EXPIRY")

    def test_future_open_ended_record_does_not_hide_missing_expiry(self):
        self.paper.valid_until = None
        self.paper.save(update_fields=["valid_until"])
        self.renewal(valid_until=None)
        alert = next(row for row in self.alerts() if row["record"].pk == self.paper.pk)
        self.assertEqual(alert["code"], "MISSING_EXPIRY")
