from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import CommandError
from .test_support import call_command
from django.db import connection, transaction
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Assignment, Branch, Employee, Evidence, ManagerBranch, ScheduleGate, Shift, ShiftEvent
from .schedule_lock import lock_schedule
from .services import AssignmentRejected, assign_employee, publish_shift
from .state_tokens import evidence_edit_token
from .test_assignments import berlin_time, make_hr, seed_ca01


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class PublicationAcceptanceTests(TransactionTestCase):
    password = "dt05-publication-test-account"

    def login_client(self, user, destination):
        client = Client(enforce_csrf_checks=True)
        login = reverse("lichca:login")
        client.get(login)
        response = self.post(client, login, username=user.get_username(), password=self.password)
        self.assertRedirects(response, reverse("lichca:home"), fetch_redirect_response=False)
        return client

    def post(self, client, url, **fields):
        return client.post(url, {**fields, "csrfmiddlewaretoken": client.cookies["csrftoken"].value})

    def assert_draft(self, shift, headcount):
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.DRAFT)
        self.assertIsNone(shift.published_at)
        self.assertIsNone(shift.published_by_id)
        self.assertEqual(shift.assignment_set.count(), headcount)

    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9))
    def test_m3_rehearsal_blocks_ineligible_staff_then_publishes_ca01(self, _clock):
        ScheduleGate.objects.get_or_create(id=1)
        call_command("seed_demo", full=True, stdout=StringIO())
        manager = get_user_model().objects.get(username="quanly01")
        shift = Shift.objects.get(code="CA01")
        employees = {
            employee.code: employee
            for employee in Employee.objects.select_related("user").order_by("code")
        }
        for user in [manager, *(employee.user for employee in employees.values())]:
            user.set_password(self.password)
            user.save(update_fields=["password"])

        personal = reverse("lichca:personal_schedule")
        detail = reverse("lichca:shift_detail", args=[shift.pk])
        assign = reverse("lichca:shift_assign", args=[shift.pk])
        publish = reverse("lichca:shift_publish", args=[shift.pk])
        week = {"tuan": "2026-11-23"}
        manager_client = self.login_client(manager, reverse("lichca:shift_list"))
        nv01_client = self.login_client(employees["NV01"].user, personal)
        nv05_client = self.login_client(employees["NV05"].user, personal)

        response = manager_client.get(detail)
        self.assertContains(response, "0/2 người")
        self.assertNotContains(response, f'action="{publish}"')
        response = self.post(manager_client, assign, employee="NV02")
        self.assertContains(response, "GIAY_BEP của NV02 hết hạn ngày 22/11/2026")
        self.assert_draft(shift, 0)
        response = self.post(manager_client, assign, employee="NV03")
        self.assertContains(response, "NV03 thiếu minh chứng IFSG_NHAC")
        self.assert_draft(shift, 0)

        response = self.post(manager_client, assign, employee="NV01")
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        self.assertContains(manager_client.get(detail), "1/2 người")
        self.assertNotContains(nv01_client.get(personal, week), "CA01")

        expected = manager_client.get(detail).context["publication_token"]
        response = self.post(manager_client, publish, expected_state=expected)
        self.assertContains(response, "CA01 đang có 1/2 người")
        self.assertEqual([issue.code for issue in response.context["publication_issues"]], ["HEADCOUNT_MISMATCH"])
        self.assert_draft(shift, 1)

        response = self.post(manager_client, assign, employee="NV05")
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        response = manager_client.get(detail)
        self.assertContains(response, "2/2 người")
        self.assertContains(response, f'action="{publish}"')
        self.assertEqual(manager_client.get(publish).status_code, 405)
        self.assertEqual(manager_client.post(publish).status_code, 403)
        self.assertEqual(self.post(nv01_client, publish).status_code, 404)
        before = list(shift.assignment_set.order_by("pk").values_list("pk", "employee_id"))

        evidence = Evidence.objects.filter(reference="NV05-GIAY_BEP")
        original_expiry = evidence.get().valid_until
        with transaction.atomic():
            lock_schedule()
            evidence.update(valid_until=date(2026, 11, 22))
        expected = manager_client.get(detail).context["publication_token"]
        response = self.post(manager_client, publish, expected_state=expected)
        issues = response.context["publication_issues"]
        self.assertEqual([(issue.code, issue.employee) for issue in issues], [("DOCUMENT_EXPIRED", "NV05")])
        self.assertContains(response, "GIAY_BEP của NV05 hết hạn ngày 22/11/2026")
        self.assertContains(response, "2/2 người")
        self.assert_draft(shift, 2)
        self.assertEqual(list(shift.assignment_set.order_by("pk").values_list("pk", "employee_id")), before)
        for client in (nv01_client, nv05_client):
            self.assertNotContains(client.get(personal, week), "CA01")

        with transaction.atomic():
            lock_schedule()
            evidence.update(valid_until=original_expiry)
        started = timezone.now()
        response = self.post(
            manager_client, publish, expected_state=manager_client.get(detail).context["publication_token"],
        )
        finished = timezone.now()
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        connection.close()
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.Status.PUBLISHED)
        self.assertEqual(shift.published_by_id, manager.pk)
        self.assertLessEqual(started, shift.published_at)
        self.assertLessEqual(shift.published_at, finished)
        self.assertEqual(list(shift.assignment_set.order_by("pk").values_list("pk", "employee_id")), before)
        response = manager_client.get(detail)
        self.assertContains(response, "Đã công bố")
        self.assertNotContains(response, f'action="{publish}"')

        clients = {"NV01": nv01_client, "NV05": nv05_client}
        for code, employee in employees.items():
            with self.subTest(employee=code):
                if code not in clients:
                    clients[code] = self.login_client(employee.user, personal)
                client = clients[code]
                # The account owns the result even when a different employee ID is supplied.
                response = client.get(personal, {**week, "employee_id": employees["NV01"].pk})
                if code in {"NV01", "NV05"}:
                    # The same code can also appear in the swap link URL; count assigned rows.
                    self.assertEqual([row.code for row in response.context["shifts"]], ["CA01"])
                    self.assertContains(response, '<th scope="row">CA01</th>', count=1, html=True)
                    self.assertContains(response, "23/11/2026 09:00")
                    self.assertNotContains(client.get(personal, {"tuan": "2026-11-30"}), "CA01")
                else:
                    self.assertNotContains(response, "CA01")
                    if code == "NV04":
                        self.assertContains(response, "CA03")
                self.assertEqual(client.get(detail).status_code, 404)

        self.assertEqual(clients["NV02"].get(f"{personal}{employees['NV01'].pk}/", week).status_code, 404)

    def test_q4_hr_blocks_then_restores_the_published_assignment_before_start(self):
        ScheduleGate.objects.get_or_create(id=1)
        manager, shift = seed_ca01(self.password)
        detail = reverse("lichca:shift_detail", args=[shift.pk])
        publish = reverse("lichca:shift_publish", args=[shift.pk])
        manager_client = self.login_client(manager, reverse("lichca:shift_list"))
        hr = make_hr(shift.branch, password=self.password)
        hr_client = self.login_client(hr, reverse("lichca:employee_list"))
        warning = "Ca đã công bố cần rà soát"
        nv01 = Employee.objects.get(code="NV01")
        nv01.user = get_user_model().objects.create_user(username="demo_nv01", password=self.password)
        nv01.save(update_fields=["user"])
        personal = reverse("lichca:personal_schedule")
        nv01_client = self.login_client(nv01.user, personal)

        with patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9)) as now:
            for code in ("NV01", "NV05"):
                assign_employee(manager, shift.code, code)
            self.assertNotContains(manager_client.get(detail), warning)
            expected = manager_client.get(detail).context["publication_token"]
            self.assertRedirects(self.post(manager_client, publish, expected_state=expected), detail)
            self.assertNotContains(manager_client.get(detail), warning)
            state = Shift.objects.filter(pk=shift.pk).values()
            roster = shift.assignment_set.order_by("pk").values()
            published_state, published_roster = state.get(), list(roster)
            self.assertEqual(published_state["status"], Shift.Status.PUBLISHED)
            self.assertEqual(published_state["published_at"], now.return_value)
            self.assertEqual(published_state["published_by_id"], manager.pk)

            now.return_value = berlin_time(11, 20, 10)
            document = nv01.evidence_set.get(reference="NV01-GIAY_BEP")
            evidence_edit = reverse("lichca:evidence_edit", args=[nv01.pk, document.pk])
            employee_detail = reverse("lichca:employee_detail", args=[nv01.pk])
            hr_client.get(evidence_edit)
            self.assertRedirects(self.post(
                hr_client, evidence_edit, evidence_type=document.evidence_type_id,
                issued_on=document.issued_on.isoformat(), valid_from=document.valid_from.isoformat(),
                valid_until="2026-11-22",
                expected_state=evidence_edit_token(document),
            ), employee_detail, fetch_redirect_response=False)

            connection.close()
            document.refresh_from_db()
            self.assertEqual(document.valid_until, date(2026, 11, 22))
            response = manager_client.get(detail)
            self.assertContains(response, warning)
            self.assertContains(response, "GIAY_BEP của NV01 hết hạn ngày 22/11/2026")
            self.assertContains(response, "Đã công bố")
            self.assertContains(response, "1/2 người")
            self.assertEqual([(issue.code, issue.employee) for issue in response.context["review_issues"]], [
                ("DOCUMENT_EXPIRED", "NV01"),
            ])
            self.assertEqual(state.get(), published_state)
            self.assertEqual(shift.assignment_set.get(employee=nv01).state, Assignment.State.ACTION_REQUIRED)
            self.assertContains(manager_client.get(reverse("lichca:shift_list")), "Ca cần xử lý")
            self.assertEqual(shift.events.get(kind=ShiftEvent.Kind.BLOCKED).actor_id, hr.pk)

            personal_response = nv01_client.get(personal, {"tuan": "2026-11-23"})
            self.assertContains(personal_response, "CA01")
            self.assertContains(personal_response, "Không được làm ca này")
            self.assertEqual(personal_response.context["shifts"], [])
            self.assertNotContains(personal_response, "GIAY_BEP")
            self.assertEqual(nv01_client.get(detail).status_code, 404)
            manager_cn02 = get_user_model().objects.create_user(username="manager_cn02", password=self.password)
            ManagerBranch.objects.create(user=manager_cn02, branch=Branch.objects.get(code="CN02"))
            other_client = self.login_client(manager_cn02, reverse("lichca:shift_list"))
            self.assertEqual(other_client.get(detail).status_code, 404)

            evidence_add = reverse("lichca:evidence_add", args=[nv01.pk])
            self.assertRedirects(self.post(
                hr_client, evidence_add, evidence_type=document.evidence_type_id,
                issued_on="2026-11-20", valid_from="2026-11-20", valid_until="2026-11-23",
                reference="NV01-GIAY_BEP-Q4-GIAHAN",
            ), employee_detail, fetch_redirect_response=False)
            self.assertNotContains(manager_client.get(detail), warning)
            self.assertEqual(state.get(), published_state)
            self.assertEqual(list(roster.all()), published_roster)
            self.assertTrue(shift.events.filter(kind=ShiftEvent.Kind.RESTORED).exists())
        restored_page = nv01_client.get(personal, {"tuan": "2026-11-23"})
        self.assertEqual([shift.code for shift in restored_page.context["shifts"]], ["CA01"])
        self.assertContains(restored_page, '<th scope="row">CA01</th>', count=1, html=True)


class PublicationRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        for code in ("NV01", "NV05"):
            assign_employee(cls.manager, cls.shift.code, code)

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9))
        clock.start()
        self.addCleanup(clock.stop)

    def test_publication_reports_invalid_evidence_for_both_assigned_employees(self):
        Evidence.objects.filter(reference__in=["NV01-GIAY_BEP", "NV05-GIAY_BEP"]).update(
            valid_until=date(2026, 11, 22),
        )

        with self.assertRaises(AssignmentRejected) as rejected:
            publish_shift(self.manager, self.shift.code)

        self.assertEqual([(issue.employee, issue.code) for issue in rejected.exception.evaluation.issues], [
            ("NV01", "DOCUMENT_EXPIRED"), ("NV05", "DOCUMENT_EXPIRED"),
        ])
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.DRAFT)
        self.assertIsNone(self.shift.published_at)
        self.assertIsNone(self.shift.published_by_id)
        self.assertEqual(self.shift.assignment_set.count(), 2)

    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9))
    def test_publication_rechecks_demo_rules_after_a_schedule_change(self, _clock):
        other_shift = Shift.objects.create(
            code="REST-CN02", branch=Branch.objects.get(code="CN02"), position=self.shift.position,
            start_at=berlin_time(11, 22, 20), end_at=berlin_time(11, 22, 22, 1), required_count=1,
        )
        Assignment.objects.create(shift=other_shift, employee=Employee.objects.get(code="NV01"))

        with self.assertRaises(AssignmentRejected) as rejected:
            publish_shift(self.manager, self.shift.code)

        self.assertEqual([(issue.employee, issue.code) for issue in rejected.exception.evaluation.issues], [
            ("NV01", "REST_SHORT"), ("NV01", "HOURS_EXCEEDED"),
        ])
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.DRAFT)

    def test_manager_of_another_branch_cannot_publish(self):
        manager = get_user_model().objects.create_user(username="manager_cn02")
        ManagerBranch.objects.create(user=manager, branch=Branch.objects.get(code="CN02"))
        self.client.force_login(manager)
        url = reverse("lichca:shift_publish", args=[self.shift.pk])

        self.assertEqual(self.client.post(url).status_code, 404)
        with self.assertRaises(PermissionDenied):
            publish_shift(manager, self.shift.code)
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.DRAFT)

    def test_overstaffed_shift_requires_exact_headcount(self):
        Assignment.objects.create(shift=self.shift, employee=Employee.objects.get(code="NV04"))

        with self.assertRaises(AssignmentRejected) as rejected:
            publish_shift(self.manager, self.shift.code)

        self.assertEqual([issue.code for issue in rejected.exception.evaluation.issues], ["HEADCOUNT_MISMATCH"])
        self.shift.refresh_from_db()
        self.assertEqual(self.shift.status, Shift.Status.DRAFT)
        self.assertEqual(self.shift.assignment_set.count(), 3)

    def test_repeated_publication_preserves_original_actor_and_time(self):
        first = publish_shift(self.manager, self.shift.code)
        another_manager = get_user_model().objects.create_user(username="another_manager_cn01")
        ManagerBranch.objects.create(user=another_manager, branch=self.shift.branch)

        repeated = publish_shift(another_manager, self.shift.code)

        self.assertEqual(repeated.published_at, first.published_at)
        self.assertEqual(repeated.published_by_id, self.manager.pk)

    def test_q4_live_review_applies_to_published_work_through_the_end_of_the_shift(self):
        self.client.force_login(self.manager)
        detail = reverse("lichca:shift_detail", args=[self.shift.pk])
        evidence = Evidence.objects.filter(reference="NV01-GIAY_BEP")

        with patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 9)) as now:
            original_expiry = evidence.get().valid_until
            evidence.update(valid_until=date(2026, 11, 22))
            self.assertNotContains(self.client.get(detail), "Ca đã công bố cần rà soát")
            evidence.update(valid_until=original_expiry)
            publish_shift(self.manager, self.shift.code)
            evidence.update(valid_until=date(2026, 11, 22))
            now.return_value = self.shift.start_at
            self.assertContains(self.client.get(detail), "Ca đã công bố cần rà soát")
            now.return_value = self.shift.end_at

            response = self.client.get(detail)
            self.assertNotContains(response, "Ca đã công bố cần rà soát")
            self.assertContains(response, "Đã công bố")

    def test_published_demo_still_detects_changes_to_other_shift_fields(self):
        publish_shift(self.manager, self.shift.code)
        options = {"manager": self.manager.username, "stdout": StringIO()}
        with self.assertRaisesRegex(CommandError, "Shift:CA01: .* differs from the sample"):
            call_command("seed_demo", **options)

        Shift.objects.filter(pk=self.shift.pk).update(end_at=berlin_time(11, 23, 17, 31))
        with self.assertRaisesMessage(CommandError, "Shift:CA01: end_at differs from the sample"):
            call_command("seed_demo", allow_published_drafts=True, **options)


class PersonalScheduleWeekTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.employee = Employee.objects.get(code="NV01")
        cls.employee.user = get_user_model().objects.create_user(username="demo_nv01")
        cls.employee.save(update_fields=["user"])

    def test_personal_week_uses_half_open_berlin_boundaries(self):
        for code, start, end in (
            ("ENDS-MONDAY", berlin_time(11, 22, 21), berlin_time(11, 23, 0)),
            ("CROSSES-MONDAY", berlin_time(11, 29, 23), berlin_time(11, 30, 2)),
        ):
            shift = Shift.objects.create(
                code=code, branch=self.shift.branch, position=self.shift.position, required_count=1,
                start_at=start, end_at=end, status=Shift.Status.PUBLISHED,
                published_at=berlin_time(11, 20, 8), published_by=self.manager,
            )
            Assignment.objects.create(shift=shift, employee=self.employee)
        personal = reverse("lichca:personal_schedule")
        self.client.force_login(self.employee.user)

        response = self.client.get(personal, {"tuan": "2026-11-25"})
        self.assertContains(response, "23/11/2026 – 29/11/2026")
        self.assertNotContains(response, "ENDS-MONDAY")
        self.assertContains(response, "CROSSES-MONDAY")
        self.assertContains(self.client.get(personal, {"tuan": "2026-11-30"}), "CROSSES-MONDAY")

    def test_personal_schedule_requires_linked_account_and_handles_invalid_week(self):
        personal = reverse("lichca:personal_schedule")
        self.assertRedirects(self.client.get(personal), f"{reverse('lichca:login')}?next={personal}")
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(personal).status_code, 404)

        self.client.force_login(self.employee.user)
        for week in ("sai-ngay", "0001-01-01", "9999-12-31"):
            with self.subTest(week=week):
                response = self.client.get(personal, {"tuan": week})
                self.assertEqual(response.status_code, 200)
                self.assertIn("tuan", response.context["form"].errors)
