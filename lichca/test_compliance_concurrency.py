from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from io import StringIO
from threading import Barrier
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connections
from django.test import TransactionTestCase

from .compliance_services import claim_open_shift, decide_open_claim, record_token, save_record
from .models import Assignment, Employee, ExternalWork, OpenShiftClaim, ScheduleGate, Shift
from .services import AssignmentRejected, adjust_published_shift, assign_employee, create_shift, publish_shift, recheck_published_shifts
from .state_tokens import shift_adjustment_token
from .test_assignments import make_hr

NOW = datetime(2026, 11, 20, 8, tzinfo=UTC)


class ComplianceConcurrencyTests(TransactionTestCase):
    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)
        # TransactionTestCase flushes data migrations between test methods.
        ScheduleGate.objects.get_or_create(pk=1)
        users = get_user_model().objects
        self.manager = users.create_user("legal_concurrency_manager")
        call_command("seed_demo", manager=self.manager.username, stdout=StringIO())
        sample = Shift.objects.get(code="CA01")
        self.hr = make_hr(sample.branch, username="legal_concurrency_hr")
        self.employee = Employee.objects.get(code="NV01")
        zone = ZoneInfo("Europe/Berlin")
        self.shift = create_shift(self.manager, code="LEGAL-CONCURRENT", branch=sample.branch, position=sample.position,
            start_at=datetime(2026, 11, 24, 9, tzinfo=zone), end_at=datetime(2026, 11, 24, 13, tzinfo=zone), required_count=1)
        row, _ = assign_employee(self.manager, self.shift.code, self.employee.code)
        publish_shift(self.manager, self.shift.code)
        self.employee.active = False
        self.employee.save(update_fields=["active"])
        recheck_published_shifts()
        self.shift.refresh_from_db()
        row.refresh_from_db()
        token = shift_adjustment_token(self.shift, [row], self.shift.events.latest("pk").pk)
        adjust_published_shift(self.manager, self.shift.code, action="remove", assignment=row.pk, expected_state=token)
        self.candidates = []
        for code in ("NV04", "NV05"):
            employee = Employee.objects.get(code=code)
            user = users.create_user("concurrent_claim_" + code)
            employee.user = user
            employee.save(update_fields=["user"])
            self.candidates.append(user)

    def concurrently(self, values, operation):
        barrier = Barrier(2, timeout=30)

        def worker(value):
            connections.close_all()
            try:
                barrier.wait()
                return operation(value)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(worker, values))

    def test_two_clicks_create_one_pending_open_claim(self):
        user_id = self.candidates[0].pk

        def request(_):
            actor = get_user_model().objects.get(pk=user_id)
            return claim_open_shift(actor, self.shift.pk).pk

        results = self.concurrently([0, 1], request)
        self.assertEqual(results[0], results[1])
        self.assertEqual(OpenShiftClaim.objects.count(), 1)

    def test_two_managers_cannot_give_the_last_place_to_two_claimants(self):
        claims = [claim_open_shift(user, self.shift.pk) for user in self.candidates]

        def approve(claim_id):
            actor = get_user_model().objects.get(pk=self.manager.pk)
            try:
                return decide_open_claim(actor, claim_id, approve=True).status
            except AssignmentRejected as error:
                return error.evaluation.issues[0].code

        results = self.concurrently([row.pk for row in claims], approve)
        self.assertCountEqual(results, ["APPROVED", "CAPACITY_FULL"])
        self.assertEqual(Assignment.objects.filter(shift=self.shift, removed_at__isnull=True).count(), 1)
        self.assertEqual(OpenShiftClaim.objects.filter(status="PENDING").count(), 1)

    def test_two_hr_writers_using_one_snapshot_only_commit_once(self):
        employee = Employee.objects.get(code="NV04")
        token = record_token(employee)

        def save(hour):
            actor = get_user_model().objects.get(pk=self.hr.pk)
            values = dict(start_at=datetime(2026, 11, 26, hour, tzinfo=UTC), end_at=datetime(2026, 11, 26, hour + 1, tzinfo=UTC),
                          break_start=None, break_end=None, federal_state="BE", restaurant_rest_exception=False, reference="Khai báo kiểm đồng thời")
            try:
                save_record(actor, employee.pk, "external", values, expected_state=token)
                return "SAVED"
            except ValidationError as error:
                return error.code

        self.assertCountEqual(self.concurrently([9, 11], save), ["SAVED", "COMPLIANCE_CONFLICT"])
        self.assertEqual(ExternalWork.objects.filter(employee=employee).count(), 1)
