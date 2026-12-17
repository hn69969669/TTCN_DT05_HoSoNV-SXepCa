from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from .test_support import call_command
from django.db import connection, connections, transaction
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, Evidence, ManagerBranch, ScheduleGate, Shift, SundayBaseline
from .services import AssignmentRejected, assign_employee, evaluate_assignment, publish_shift


def seed_ca01(password=None):
    manager = get_user_model().objects.create_user(username="manager_cn01", password=password)
    call_command("seed_demo", manager=manager.username, stdout=StringIO())
    return manager, Shift.objects.get(code="CA01")


def make_hr(*branches, username="hr_cn01", password=None):
    user = get_user_model().objects.create_user(username=username, password=password)
    for branch in branches:
        ManagerBranch.objects.create(user=user, branch=branch, role=ManagerBranch.Role.MANAGER)
    return user


def employee_errors(response):
    return [error.code for error in response.context["form"].errors.as_data()["employee"]]


def berlin_time(month, day, hour, minute=0):
    return datetime(2026, month, day, hour, minute, tzinfo=ZoneInfo("Europe/Berlin"))


class CA01CommitTests(TransactionTestCase):
    def test_expired_nv02_keeps_zero_then_nv01_persists_after_reload(self):
        ScheduleGate.objects.get_or_create(id=1)
        password = "ca01-test-manager-password"
        manager, shift = seed_ca01(password)
        client = Client(enforce_csrf_checks=True)
        login = reverse("lichca:login")
        shifts = reverse("lichca:shift_list")
        detail = reverse("lichca:shift_detail", args=[shift.pk])
        assign = reverse("lichca:shift_assign", args=[shift.pk])

        self.assertRedirects(client.get(detail), f"{login}?next={detail}")
        client.get(login)
        self.assertRedirects(client.post(login, {
            "username": manager.username,
            "password": password,
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        }), reverse("lichca:home"))
        demo_week = f"{shifts}?tuan=2026-11-23"
        return_query = urlencode({"next": demo_week})
        self.assertContains(client.get(demo_week), f'href="{detail}?{return_query}">CA01</a>')
        response = client.get(detail)
        self.assertContains(response, "0/2 người")
        self.assertContains(response, "23/11/2026 09:00")
        self.assertContains(response, "23/11/2026 17:30")
        self.assertEqual(client.post(assign, {"employee": "NV01"}).status_code, 403)
        self.assertEqual(client.get(assign).status_code, 405)
        token = client.cookies["csrftoken"].value

        response = client.post(assign, {"employee": "NV02", "csrfmiddlewaretoken": token})
        self.assertEqual(employee_errors(response), ["DOCUMENT_EXPIRED"])
        self.assertContains(response, "GIAY_BEP của NV02 hết hạn ngày 22/11/2026")
        self.assertContains(response, "0/2 người")
        self.assertFalse(shift.assignment_set.exists())
        self.assertContains(client.get(detail), "0/2 người")

        response = client.post(assign, {"employee": "NV01", "csrfmiddlewaretoken": token})
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        connection.close()
        self.assertContains(client.get(detail), "1/2 người")
        self.assertContains(client.get(detail), "1/2 người")
        self.assertEqual(list(shift.assignment_set.values_list("employee__code", flat=True)), ["NV01"])

    def test_two_sql_sessions_compete_for_last_place(self):
        ScheduleGate.objects.get_or_create(id=1)
        manager, shift = seed_ca01()
        assign_employee(manager, shift.code, "NV01")
        starting_line = Barrier(2, timeout=10)

        def compete(employee_code):
            try:
                actor = get_user_model().objects.get(pk=manager.pk)
                starting_line.wait()
                _, headcount = assign_employee(actor, shift.code, employee_code)
                return "OK", headcount
            except AssignmentRejected as error:
                return error.evaluation.issues[0].code, None
            finally:
                connections["default"].close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(compete, ["NV04", "NV05"]))

        self.assertCountEqual(results, [("OK", 2), ("CAPACITY_FULL", None)])
        self.assertEqual(shift.assignment_set.count(), 2)


class AssignmentRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.manager_cn02 = get_user_model().objects.create_user(username="manager_cn02")
        ManagerBranch.objects.create(user=cls.manager_cn02, branch=Branch.objects.get(code="CN02"))

    def test_renewal_covers_last_day_and_preserves_expired_evidence(self):
        expired = Evidence.objects.get(reference="NV02-GIAY_BEP")
        Evidence.objects.create(
            employee=expired.employee, evidence_type=expired.evidence_type,
            issued_on=date(2026, 11, 20), valid_from=date(2026, 11, 20), valid_until=date(2026, 11, 23),
            reference="NV02-GIAY_BEP-RENEWAL", verified_by=self.manager,
        )

        assignment, headcount = assign_employee(self.manager, self.shift.code, "NV02")

        self.assertEqual(assignment.employee.code, "NV02")
        self.assertEqual(headcount, 1)
        expired.refresh_from_db()
        self.assertEqual(expired.valid_until, date(2026, 11, 22))

    def test_missing_training_is_named_and_keeps_shift_empty(self):
        self.client.force_login(self.manager)
        url = reverse("lichca:shift_assign", args=[self.shift.pk])

        response = self.client.post(url, {"employee": "NV03"})

        self.assertEqual(employee_errors(response), ["EVIDENCE_MISSING"])
        self.assertContains(response, "NV03 thiếu minh chứng IFSG_NHAC")
        self.assertContains(response, "0/2 người")
        self.assertFalse(self.shift.assignment_set.exists())

    def test_missing_required_expiry_blocks_writes_and_keeps_other_issues(self):
        Evidence.objects.filter(reference__in=["NV02-GIAY_BEP", "NV03-GIAY_BEP"]).update(valid_until=None)
        with self.assertRaises(AssignmentRejected) as raised:
            assign_employee(self.manager, self.shift.code, "NV02")
        self.assertEqual(raised.exception.evaluation.status, "NEED_DATA")
        self.assertEqual(raised.exception.evaluation.issues[0].field, "valid_until")

        result = evaluate_assignment(Employee.objects.get(code="NV03"), self.shift)
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual([issue.code for issue in result.issues], ["NEED_DATA", "EVIDENCE_MISSING"])
        self.assertFalse(self.shift.assignment_set.exists())

    def test_t13_expiry_uses_the_last_working_day_in_berlin(self):
        document = Evidence.objects.filter(reference="NV01-GIAY_BEP")
        document.update(valid_until=date(2026, 11, 23))
        self.client.force_login(self.manager)
        assign = reverse("lichca:shift_assign", args=[self.shift.pk])
        detail = reverse("lichca:shift_detail", args=[self.shift.pk])

        self.shift.start_at = berlin_time(11, 23, 22)
        self.shift.end_at = berlin_time(11, 24, 0)
        self.shift.break_start = self.shift.break_end = None
        self.shift.save()
        with transaction.atomic():
            response = self.client.post(assign, {"employee": "NV01"})
            self.assertRedirects(response, detail, fetch_redirect_response=False)
            self.assertContains(self.client.get(detail), "1/2 người")
            transaction.set_rollback(True)

        self.shift.end_at = berlin_time(11, 24, 6)
        self.shift.break_start = berlin_time(11, 23, 23, 45)
        self.shift.break_end = berlin_time(11, 24, 0, 15)
        self.shift.save()
        response = self.client.post(assign, {"employee": "NV01"})
        self.assertEqual(employee_errors(response), ["DOCUMENT_EXPIRED"])
        self.assertContains(response, "hết hạn ngày 23/11/2026")
        self.assertContains(response, "hiệu lực đến hết ngày 24/11/2026")
        self.assertFalse(self.shift.assignment_set.exists())

        document.update(valid_until=date(2026, 11, 24))
        response = self.client.post(assign, {"employee": "NV01"})
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        response = self.client.get(detail)
        for value in ("1/2 người", "23/11/2026 22:00", "23/11/2026 23:45", "24/11/2026 00:15", "24/11/2026 06:00"):
            self.assertContains(response, value)
        self.assertEqual(self.shift.assignment_set.get().employee.code, "NV01")

    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 8))
    def test_cross_branch_manager_can_pick_employee_without_access_to_main_profile(self, _now):
        nv01 = Employee.objects.get(code="NV01")
        nv02 = Employee.objects.get(code="NV02")
        ca02 = Shift.objects.get(code="CA02")
        ca01_url = reverse("lichca:shift_detail", args=[self.shift.pk])
        ca02_url = reverse("lichca:shift_detail", args=[ca02.pk])
        assign_ca01 = reverse("lichca:shift_assign", args=[self.shift.pk])
        assign_ca02 = reverse("lichca:shift_assign", args=[ca02.pk])
        nv01_url = reverse("lichca:employee_detail", args=[nv01.pk])
        nv02_url = reverse("lichca:employee_detail", args=[nv02.pk])

        self.client.force_login(self.manager)
        self.assertContains(self.client.get(nv02_url), "22/11/2026")

        self.client.force_login(self.manager_cn02)
        self.assertEqual(self.client.get(nv01_url).status_code, 404)
        self.assertEqual(self.client.get(nv02_url).status_code, 404)
        self.assertEqual(self.client.get(ca01_url).status_code, 404)
        self.assertEqual(self.client.post(assign_ca01, {"employee": "NV01"}).status_code, 404)
        with self.assertRaises(PermissionDenied):
            assign_employee(self.manager_cn02, self.shift.code, "NV01")
        self.assertFalse(self.shift.assignment_set.exists())

        shifts = self.client.get(reverse("lichca:shift_list"), {"tuan": "2026-11-23"})
        self.assertContains(shifts, "CA02")
        self.assertNotContains(shifts, "CA01")
        self.assertContains(self.client.get(ca02_url), 'value="NV01"')
        response = self.client.post(assign_ca02, {"employee": "NV02"})
        self.assertEqual(employee_errors(response), ["BRANCH_NOT_ALLOWED"])
        self.assertFalse(ca02.assignment_set.exists())

    def test_overlap_is_blocked_across_branches_without_exposing_other_shift(self):
        assign_employee(self.manager, self.shift.code, "NV01")
        ca02 = Shift.objects.get(code="CA02")
        self.client.force_login(self.manager_cn02)
        url = reverse("lichca:shift_assign", args=[ca02.pk])

        response = self.client.post(url, {"employee": "NV01"})

        self.assertEqual(employee_errors(response), ["OVERLAP"])
        self.assertNotContains(response, "CA01")
        self.assertFalse(ca02.assignment_set.exists())

    def test_stale_post_for_inactive_employee_keeps_shift_empty(self):
        self.client.force_login(self.manager)
        url = reverse("lichca:shift_assign", args=[self.shift.pk])
        Employee.objects.filter(code="NV05").update(active=False)

        response = self.client.post(url, {"employee": "NV05"})

        self.assertEqual(employee_errors(response), ["EMPLOYEE_INACTIVE"])
        self.assertFalse(self.shift.assignment_set.exists())

    def test_duplicate_and_published_shift_posts_do_not_write(self):
        self.client.force_login(self.manager)
        assign_employee(self.manager, self.shift.code, "NV01")
        ca03 = Shift.objects.get(code="CA03")

        duplicate = self.client.post(reverse("lichca:shift_assign", args=[self.shift.pk]), {"employee": "NV01"})
        published = self.client.post(reverse("lichca:shift_assign", args=[ca03.pk]), {"employee": "NV05"})

        self.assertEqual(employee_errors(duplicate), ["DUPLICATE_ASSIGNMENT"])
        self.assertEqual(employee_errors(published), ["SHIFT_NOT_DRAFT"])
        self.assertContains(published, "Chỉ có thể phân công vào ca nháp.")
        self.assertNotContains(published, "Lưu phân công")
        self.assertEqual(Assignment.objects.count(), 2)

    @patch("django.utils.timezone.now", return_value=berlin_time(11, 20, 8))
    def test_rejected_assignment_shows_publication_from_a_concurrent_request(self, _now):
        self.client.force_login(self.manager)
        assign_employee(self.manager, self.shift.code, "NV01")
        assign_employee(self.manager, self.shift.code, "NV05")

        def publish_then_assign(actor, shift_code, employee_code):
            publish_shift(actor, shift_code)
            return assign_employee(actor, shift_code, employee_code)

        assign = reverse("lichca:shift_assign", args=[self.shift.pk])
        with patch("lichca.views.assign_employee", side_effect=publish_then_assign):
            response = self.client.post(assign, {"employee": "NV04"})

        self.assertEqual(employee_errors(response), ["SHIFT_NOT_DRAFT"])
        self.assertContains(response, "Đã công bố")
        self.assertNotContains(response, "Lưu phân công")
        self.assertCountEqual(self.shift.assignment_set.values_list("employee__code", flat=True), ["NV01", "NV05"])


class DemoScheduleRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.ca01 = seed_ca01()
        cls.nv01 = Employee.objects.get(code="NV01")
        cls.ca04 = Shift.objects.get(code="CA04")

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=datetime(2026, 1, 1, tzinfo=UTC))
        clock.start()
        self.addCleanup(clock.stop)
        self.client.force_login(self.manager)

    def make_shift(self, code, start, end, **fields):
        values = {
            "branch_id": self.ca01.branch_id,
            "position_id": self.ca01.position_id,
            "required_count": 1,
        }
        return Shift.objects.create(code=code, start_at=start, end_at=end, **(values | fields))

    def submit(self, shift, employee="NV01"):
        return self.client.post(reverse("lichca:shift_assign", args=[shift.pk]), {"employee": employee})

    def assert_saved(self, shift, response, employee="NV01"):
        detail = reverse("lichca:shift_detail", args=[shift.pk])
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        self.assertContains(self.client.get(detail), f"1/{shift.required_count} người")
        self.assertEqual(list(shift.assignment_set.values_list("employee__code", flat=True)), [employee])

    def test_t05_rest_boundary_in_both_insertion_orders(self):
        for insert_later_first in (False, True):
            for later_start in (berlin_time(11, 24, 8, 59), berlin_time(11, 24, 9)):
                with self.subTest(later_start=later_start, insert_later_first=insert_later_first), transaction.atomic():
                    earlier = self.make_shift("T05-A", berlin_time(11, 23, 18), berlin_time(11, 23, 22))
                    later = self.make_shift("T05-B", later_start, later_start + timedelta(hours=4))
                    first, second = (later, earlier) if insert_later_first else (earlier, later)

                    self.assert_saved(first, self.submit(first))
                    response = self.submit(second)

                    if later_start.minute == 59:
                        self.assertEqual(employee_errors(response), ["REST_SHORT"])
                        self.assertContains(response, "659 phút")
                        self.assertContains(response, "ít nhất 660 phút")
                        self.assertContains(response, "0/1 người")
                        self.assertFalse(second.assignment_set.exists())
                        self.assertEqual(first.assignment_set.count(), 1)
                    else:
                        self.assert_saved(second, response)
                    transaction.set_rollback(True)

    def test_t06_per_shift_boundary_after_subtracting_break(self):
        with transaction.atomic():
            self.assert_saved(self.ca01, self.submit(self.ca01))
            transaction.set_rollback(True)

        self.ca01.end_at = berlin_time(11, 23, 17, 31)
        self.ca01.save(update_fields=["end_at"])
        response = self.submit(self.ca01)

        self.assertEqual(employee_errors(response), ["HOURS_EXCEEDED"])
        self.assertContains(response, "481 phút làm thực")
        self.assertContains(response, "480 phút")
        self.assertContains(response, "0/2 người")
        self.assertFalse(self.ca01.assignment_set.exists())

    def test_t06_daily_total_includes_published_shift_in_another_branch(self):
        earlier = self.make_shift(
            "T06-CN02", berlin_time(11, 24, 0), berlin_time(11, 24, 4, 30),
            branch_id=Branch.objects.get(code="CN02").pk, status=Shift.Status.PUBLISHED,
            published_at=berlin_time(11, 20, 8), published_by=self.manager,
        )
        Assignment.objects.create(employee=self.nv01, shift=earlier)
        later = self.make_shift("T06-CN01", berlin_time(11, 24, 15, 30), berlin_time(11, 24, 19, 1))

        response = self.submit(later)

        self.assertEqual(employee_errors(response), ["HOURS_EXCEEDED"])
        self.assertContains(response, "481 phút")
        self.assertContains(response, "480 phút")
        self.assertNotContains(response, "T06-CN02")
        self.assertFalse(later.assignment_set.exists())
        self.assertEqual(earlier.assignment_set.count(), 1)

        later.end_at = berlin_time(11, 24, 19)
        later.save(update_fields=["end_at"])
        self.assert_saved(later, self.submit(later))

    def test_t07_sunday_quota_blocks_when_only_14_days_off_would_remain(self):
        response = self.submit(self.ca04)

        self.assertEqual(employee_errors(response), ["SUNDAY_QUOTA"])
        self.assertContains(response, "còn 14 Chủ nhật nghỉ trong năm 2026")
        self.assertContains(response, "ít nhất 15 Chủ nhật nghỉ")
        self.assertContains(response, "0/1 người")
        self.assertFalse(self.ca04.assignment_set.exists())

    def test_t07_sunday_quota_allows_exactly_15_days_off(self):
        SundayBaseline.objects.filter(employee=self.nv01, sunday_date=date(2026, 1, 4)).update(worked_elsewhere=False)

        self.assert_saved(self.ca04, self.submit(self.ca04))

    def test_t07_missing_one_sunday_row_needs_data_and_keeps_ca04_empty(self):
        SundayBaseline.objects.get(employee=self.nv01, sunday_date=date(2026, 1, 4)).delete()
        result = evaluate_assignment(self.nv01, self.ca04)
        self.assertEqual(result.status, "NEED_DATA")
        self.assertEqual([issue.code for issue in result.issues], ["SUNDAY_DATA_MISSING"])
        self.assertEqual(result.issues[0].actual, "2026-01-04")

        response = self.submit(self.ca04)
        self.assertEqual(employee_errors(response), ["SUNDAY_DATA_MISSING"])
        self.assertContains(response, "bổ sung lịch nền của NV01 cho 1 Chủ nhật năm 2026")
        self.assertContains(response, "04/01/2026")
        self.assertContains(response, "0/1 người")
        self.assertFalse(self.ca04.assignment_set.exists())

        self.ca04.end_at = berlin_time(11, 29, 17, 1)
        result = evaluate_assignment(self.nv01, self.ca04)
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual([issue.code for issue in result.issues], ["HOURS_EXCEEDED", "BREAK_INVALID", "BREAK_INVALID", "SUNDAY_DATA_MISSING"])

    def test_daily_work_subtracts_overnight_break_in_a_24_hour_window(self):
        overnight = self.make_shift(
            "NIGHT", berlin_time(11, 23, 22), berlin_time(11, 24, 6),
            break_start=berlin_time(11, 23, 23, 45), break_end=berlin_time(11, 24, 0, 15),
        )
        self.assert_saved(overnight, self.submit(overnight))
        later = self.make_shift("AFTER-NIGHT", berlin_time(11, 24, 17), berlin_time(11, 24, 17, 31))

        response = self.submit(later)

        self.assertEqual(employee_errors(response), ["HOURS_EXCEEDED"])
        self.assertContains(response, "481 phút")
        self.assertFalse(later.assignment_set.exists())
        later.end_at = berlin_time(11, 24, 17, 30)
        later.save(update_fields=["end_at"])
        self.assert_saved(later, self.submit(later))

    def test_work_and_rest_use_elapsed_time_across_berlin_clock_changes(self):
        spring = self.make_shift("SPRING", berlin_time(3, 29, 0), berlin_time(3, 29, 9, 30),
                                 break_start=berlin_time(3, 29, 4), break_end=berlin_time(3, 29, 4, 30))
        self.assert_saved(spring, self.submit(spring))  # Eight elapsed hours.

        SundayBaseline.objects.filter(employee=self.nv01, sunday_date=date(2026, 1, 4)).update(worked_elsewhere=False)
        saturday = self.make_shift("FALL-A", berlin_time(10, 24, 18), berlin_time(10, 24, 22))
        sunday = self.make_shift("FALL-B", berlin_time(10, 25, 8), berlin_time(10, 25, 12))
        self.assert_saved(saturday, self.submit(saturday))
        self.assert_saved(sunday, self.submit(sunday))  # Eleven elapsed hours since FALL-A.

    def test_sunday_is_counted_once_across_multiple_shifts_and_baseline(self):
        cn02 = Branch.objects.get(code="CN02")
        first = self.make_shift(
            "SUN-CN02", berlin_time(1, 4, 1), berlin_time(1, 4, 2),
            branch_id=cn02.pk, status=Shift.Status.PUBLISHED,
            published_at=berlin_time(1, 2, 8), published_by=self.manager,
        )
        second = self.make_shift("SUN-CN01", berlin_time(1, 4, 14), berlin_time(1, 4, 15))
        for shift in (first, second):
            Assignment.objects.create(employee=self.nv01, shift=shift)

        baseline = SundayBaseline.objects.filter(employee=self.nv01)
        baseline.filter(sunday_date=date(2026, 1, 18)).update(worked_elsewhere=False)
        self.assertEqual(evaluate_assignment(self.nv01, self.ca04).status, "OK")

        baseline.filter(sunday_date=date(2026, 1, 4)).update(worked_elsewhere=False)
        baseline.filter(sunday_date=date(2026, 1, 18)).update(worked_elsewhere=True)
        result = evaluate_assignment(self.nv01, self.ca04)
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual([(issue.code, issue.actual) for issue in result.issues], [("SUNDAY_QUOTA", "14")])

    def test_end_break_cannot_extend_a_shift_into_sunday(self):
        saturday = self.make_shift(
            "SAT", berlin_time(11, 28, 22), berlin_time(11, 29, 1),
            break_start=berlin_time(11, 29, 0), break_end=berlin_time(11, 29, 1),
        )

        response = self.submit(saturday, "NV05")
        self.assertEqual(employee_errors(response), ["BREAK_INVALID"])
        self.assertFalse(saturday.assignment_set.exists())
        saturday.end_at = saturday.break_start
        saturday.break_start = saturday.break_end = None
        saturday.save()
        self.assert_saved(saturday, self.submit(saturday, "NV05"), employee="NV05")
