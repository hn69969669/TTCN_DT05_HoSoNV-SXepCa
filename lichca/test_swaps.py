from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from io import StringIO
from threading import Barrier
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import Assignment, Branch, Employee, Evidence, ManagerBranch, Position, ScheduleGate, Shift, SwapRequest
from .services import (
    AssignmentRejected, assign_employee, decide_swap, publish_shift, request_swap, respond_swap, share_assignment,
)


def berlin_time(month, day, hour, minute=0):
    return datetime(2026, month, day, hour, minute, tzinfo=ZoneInfo("Europe/Berlin"))


def setup_published_ca01_and_ca03():
    User = get_user_model()
    manager = User.objects.create_user(username="manager_cn01")
    call_command("seed_demo", manager=manager.username, stdout=StringIO())

    nv01 = Employee.objects.get(code="NV01")
    nv05 = Employee.objects.get(code="NV05")
    user_nv01 = User.objects.create_user(username="user_nv01")
    user_nv05 = User.objects.create_user(username="user_nv05")
    nv01.user = user_nv01
    nv01.save(update_fields=["user"])
    nv05.user = user_nv05
    nv05.save(update_fields=["user"])

    ca01 = Shift.objects.get(code="CA01")
    ca03 = Shift.objects.get(code="CA03")
    a_nv01, _ = assign_employee(manager, ca01.code, "NV01")
    a_nv05, _ = assign_employee(manager, ca01.code, "NV05")
    publish_shift(manager, ca01.code)
    a_nv04 = Assignment.objects.get(shift=ca03, employee__code="NV04")
    partner = User.objects.create_user(username="partner_main")
    a_nv04.employee.user = partner
    a_nv04.employee.save(update_fields=["user"])
    Assignment.objects.filter(pk__in=[a_nv01.pk, a_nv05.pk, a_nv04.pk]).update(swap_available=True)
    return manager, user_nv01, user_nv05, ca01, ca03, a_nv01, a_nv05, a_nv04


def confirmed_swap(actor, code_a, code_b):
    """Prepare the consent required by the merged M4 contract before testing decisions."""
    target = Assignment.objects.select_related("employee__user").get(public_code=code_b)
    share_assignment(target.employee.user, code_b, available=True)
    swap = request_swap(actor, code_a, code_b)
    respond_swap(target.employee.user, swap.pk, accept=True)
    swap.refresh_from_db()
    return swap


class SwapServiceTests(TestCase):
    def setUp(self):
        ScheduleGate.objects.get_or_create(id=1)

    def test_t09_request_approve_and_idempotent_reapprove(self):
        manager, user_nv01, _, ca01, ca03, a_nv01, _, a_nv04 = setup_published_ca01_and_ca03()

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            swap = confirmed_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)

        self.assertEqual(swap.status, SwapRequest.Status.PENDING)
        self.assertEqual(swap.original_a_employee.code, "NV01")
        self.assertEqual(swap.original_b_employee.code, "NV04")
        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV01", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV04"])

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 11, 0)
            decided = decide_swap(manager, swap.pk, SwapRequest.Status.APPROVED)

        self.assertEqual(decided.status, SwapRequest.Status.APPROVED)
        self.assertEqual(decided.decided_by_id, manager.pk)
        self.assertIsNotNone(decided.decided_at)
        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV04", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV01"])

        reapproved = decide_swap(manager, swap.pk, SwapRequest.Status.APPROVED)
        self.assertEqual(reapproved.status, SwapRequest.Status.APPROVED)
        self.assertEqual(reapproved.decided_at, decided.decided_at)
        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV04", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV01"])

    def test_t10_approve_fails_when_evidence_expired_then_reject_with_reason(self):
        manager, user_nv01, _, ca01, ca03, a_nv01, _, a_nv04 = setup_published_ca01_and_ca03()

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            swap = confirmed_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)

        Evidence.objects.filter(employee__code="NV04", evidence_type__code="GIAY_BEP").update(
            valid_until=berlin_time(11, 22, 0, 0).date(),
        )

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 11, 0)
            with self.assertRaises(AssignmentRejected) as raised:
                decide_swap(manager, swap.pk, SwapRequest.Status.APPROVED)

        self.assertEqual(raised.exception.evaluation.issues[0].code, "DOCUMENT_EXPIRED")
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.PENDING)
        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV01", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV04"])

        with self.assertRaises(ValidationError):
            decide_swap(manager, swap.pk, SwapRequest.Status.REJECTED, reason="   ")

        rejected = decide_swap(
            manager, swap.pk, SwapRequest.Status.REJECTED, reason="NV04 hết hạn GIAY_BEP.",
        )
        self.assertEqual(rejected.status, SwapRequest.Status.REJECTED)
        self.assertEqual(rejected.reason, "NV04 hết hạn GIAY_BEP.")
        self.assertEqual(rejected.decided_by_id, manager.pk)
        self.assertIsNotNone(rejected.decided_at)

    def test_t15a_rejects_wrong_owner_draft_cross_branch_past_and_duplicate(self):
        manager, user_nv01, _, ca01, ca03, a_nv01, a_nv05, a_nv04 = setup_published_ca01_and_ca03()
        ca02 = Shift.objects.get(code="CA02")
        Assignment.objects.create(shift=ca02, employee=Employee.objects.get(code="NV01"))

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            with self.assertRaises(PermissionDenied):
                request_swap(user_nv01, a_nv05.public_code, a_nv04.public_code)
            with self.assertRaises(PermissionDenied):
                request_swap(user_nv01, a_nv04.public_code, a_nv01.public_code)

            ca02.status = Shift.Status.PUBLISHED
            ca02.published_by = manager
            ca02.published_at = berlin_time(11, 20, 9, 0)
            ca02.save(update_fields=["status", "published_by", "published_at"])
            nv02 = Employee.objects.get(code="NV02")
            a_ca02_nv02 = Assignment.objects.create(shift=ca02, employee=nv02)
            with self.assertRaises(AssignmentRejected) as cross_err:
                request_swap(user_nv01, a_nv01.public_code, a_ca02_nv02.public_code)
            self.assertEqual(cross_err.exception.evaluation.issues[0].code, "SWAP_CROSS_BRANCH")

            with self.assertRaises(AssignmentRejected) as same_shift_err:
                request_swap(user_nv01, a_nv01.public_code, a_nv05.public_code)
            self.assertEqual(same_shift_err.exception.evaluation.issues[0].code, "SWAP_SAME_SHIFT")

            user_nv04 = get_user_model().objects.create_user(username="user_nv04")
            nv04 = Employee.objects.get(code="NV04")
            nv04.user = user_nv04
            nv04.save(update_fields=["user"])
            request_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)
            with self.assertRaises(AssignmentRejected) as dup_err:
                request_swap(user_nv04, a_nv04.public_code, a_nv01.public_code)
            self.assertEqual(dup_err.exception.evaluation.issues[0].code, "SWAP_DUPLICATE")

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 24, 10, 0)
            with self.assertRaises(AssignmentRejected) as past_err:
                request_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)
            self.assertEqual(past_err.exception.evaluation.issues[0].code, "SHIFT_ALREADY_STARTED")

        ca01.status = Shift.Status.DRAFT
        ca01.published_by = None
        ca01.published_at = None
        ca01.save(update_fields=["status", "published_by", "published_at"])
        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            with self.assertRaises(AssignmentRejected) as draft_err:
                request_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)
            self.assertEqual(draft_err.exception.evaluation.issues[0].code, "SHIFT_NOT_PUBLISHED")

        self.assertEqual(SwapRequest.objects.count(), 1)

    def test_t15b_second_swap_becomes_stale_after_first_approved(self):
        manager, user_nv01, user_nv05, ca01, ca03, a_nv01, a_nv05, a_nv04 = setup_published_ca01_and_ca03()

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            swap1 = confirmed_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)
            swap2 = confirmed_swap(user_nv05, a_nv05.public_code, a_nv04.public_code)

            clock.now.return_value = berlin_time(11, 20, 11, 0)
            decide_swap(manager, swap1.pk, SwapRequest.Status.APPROVED)

            with self.assertRaises(AssignmentRejected) as stale_err:
                decide_swap(manager, swap2.pk, SwapRequest.Status.APPROVED)

        self.assertEqual(stale_err.exception.evaluation.issues[0].code, "SWAP_STALE")
        swap2.refresh_from_db()
        self.assertEqual(swap2.status, SwapRequest.Status.PENDING)
        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV04", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV01"])

    def test_projected_schedule_excludes_source_shift_and_blocks_duplicate_in_target(self):
        manager, user_nv01, _, ca01, _, a_nv01, _, a_nv04 = setup_published_ca01_and_ca03()

        other_manager = get_user_model().objects.create_user(username="manager_cn02")
        ManagerBranch.objects.create(user=other_manager, branch=Branch.objects.get(code="CN02"))

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            swap = confirmed_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)

            with self.assertRaises(PermissionDenied):
                decide_swap(other_manager, swap.pk, SwapRequest.Status.APPROVED)

            ca01.required_count = 3
            ca01.save(update_fields=["required_count"])
            Assignment.objects.create(shift=ca01, employee=a_nv04.employee)

            with self.assertRaises(AssignmentRejected) as dup_target:
                decide_swap(manager, swap.pk, SwapRequest.Status.APPROVED)
            self.assertEqual(dup_target.exception.evaluation.issues[0].code, "DUPLICATE_ASSIGNMENT")

    def test_swap_between_adjacent_shifts_ignores_own_old_shift_overlap(self):
        manager, user_nv01, _, _, _, _, _, _ = setup_published_ca01_and_ca03()
        cn01 = Branch.objects.get(code="CN01")
        bep = Position.objects.get(code="BEP")
        nv01 = Employee.objects.get(code="NV01")
        nv04 = Employee.objects.get(code="NV04")
        user_nv04 = get_user_model().objects.create_user(username="user_nv04_adj")
        nv04.user = user_nv04
        nv04.save(update_fields=["user"])

        s1 = Shift.objects.create(
            code="CA_S1", branch=cn01, position=bep,
            start_at=berlin_time(11, 27, 8, 0), end_at=berlin_time(11, 27, 12, 0),
            required_count=1, status=Shift.Status.PUBLISHED,
            published_by=manager, published_at=berlin_time(11, 20, 8, 0),
        )
        s2 = Shift.objects.create(
            code="CA_S2", branch=cn01, position=bep,
            start_at=berlin_time(11, 27, 13, 0), end_at=berlin_time(11, 27, 17, 0),
            required_count=1, status=Shift.Status.PUBLISHED,
            published_by=manager, published_at=berlin_time(11, 20, 8, 0),
        )
        a1 = Assignment.objects.create(shift=s1, employee=nv01)
        a2 = Assignment.objects.create(shift=s2, employee=nv04)

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            share_assignment(user_nv04, a2.public_code, available=True)
            swap = confirmed_swap(user_nv01, a1.public_code, a2.public_code)
            decided = decide_swap(manager, swap.pk, SwapRequest.Status.APPROVED)

        self.assertEqual(decided.status, SwapRequest.Status.APPROVED)
        a1.refresh_from_db()
        a2.refresh_from_db()
        self.assertEqual(a1.employee_id, nv04.pk)
        self.assertEqual(a2.employee_id, nv01.pk)


class SwapConcurrencyAndRollbackTests(TransactionTestCase):
    def test_t14b_concurrent_approve_applies_swap_once(self):
        ScheduleGate.objects.get_or_create(id=1)
        manager, user_nv01, _, ca01, ca03, a_nv01, _, a_nv04 = setup_published_ca01_and_ca03()
        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            swap = confirmed_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)

        starting_line = Barrier(2, timeout=10)

        def approve_worker():
            try:
                actor = get_user_model().objects.get(pk=manager.pk)
                starting_line.wait()
                result = decide_swap(actor, swap.pk, SwapRequest.Status.APPROVED)
                return result.status, result.decided_at
            finally:
                connections["default"].close()

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 11, 0)
            with ThreadPoolExecutor(max_workers=2) as pool:
                res1, res2 = list(pool.map(lambda _: approve_worker(), range(2)))

        self.assertEqual(res1[0], SwapRequest.Status.APPROVED)
        self.assertEqual(res2[0], SwapRequest.Status.APPROVED)
        self.assertEqual(res1[1], res2[1])
        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV04", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV01"])

    def test_t14c_failure_between_assignment_writes_rolls_back_both_and_swap(self):
        ScheduleGate.objects.get_or_create(id=1)
        manager, user_nv01, _, ca01, ca03, a_nv01, _, a_nv04 = setup_published_ca01_and_ca03()
        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 10, 0)
            swap = confirmed_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)

        original_save = Assignment.save
        calls = 0

        def fail_second_save(instance, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError("Simulated mid-swap DB failure")
            return original_save(instance, *args, **kwargs)

        with patch("lichca.services.timezone", wraps=timezone) as clock:
            clock.now.return_value = berlin_time(11, 20, 11, 0)
            with patch.object(Assignment, "save", autospec=True, side_effect=fail_second_save):
                with self.assertRaises(RuntimeError):
                    decide_swap(manager, swap.pk, SwapRequest.Status.APPROVED)

        swap.refresh_from_db()
        a_nv01.refresh_from_db()
        a_nv04.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.PENDING)
        self.assertEqual(a_nv01.employee.code, "NV01")
        self.assertEqual(a_nv04.employee.code, "NV04")
        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV01", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV04"])


class SwapWebViewTests(TestCase):
    def setUp(self):
        ScheduleGate.objects.get_or_create(id=1)

    def _login(self, client, username, password):
        login_url = reverse("lichca:login")
        client.get(login_url)
        return client.post(login_url, {
            "username": username,
            "password": password,
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        })

    def test_employee_requests_swap_and_manager_approves_via_web(self):
        manager, user_nv01, _, ca01, ca03, a_nv01, _, a_nv04 = setup_published_ca01_and_ca03()
        pw = "swap-web-pass-123"
        manager.set_password(pw)
        manager.save(update_fields=["password"])
        user_nv01.set_password(pw)
        user_nv01.save(update_fields=["password"])

        other_manager = get_user_model().objects.create_user(username="manager_cn02_web", password=pw)
        ManagerBranch.objects.create(user=other_manager, branch=Branch.objects.get(code="CN02"))

        emp_client = Client(enforce_csrf_checks=True)
        self._login(emp_client, user_nv01.username, pw)

        with (
            patch("lichca.views.timezone", wraps=timezone) as v_clock,
            patch("lichca.forms.timezone", wraps=timezone) as f_clock,
            patch("lichca.services.timezone", wraps=timezone) as s_clock,
        ):
            now_10 = berlin_time(11, 20, 10, 0)
            v_clock.now.return_value = now_10
            f_clock.now.return_value = now_10
            s_clock.now.return_value = now_10

            sched_resp = emp_client.get(reverse("lichca:personal_schedule") + "?tuan=2026-11-23")
            self.assertEqual(a_nv01.public_code, "CA01-NV01")
            self.assertContains(sched_resp, '<code class="code-pill">CA01-NV01</code>')
            self.assertContains(sched_resp, reverse("lichca:swap_create", args=[a_nv01.public_code]))

            self.assertEqual(emp_client.get(reverse("lichca:manage_swaps")).status_code, 403)

            create_url = reverse("lichca:swap_create")
            emp_client.get(create_url)
            post_resp = emp_client.post(create_url, {
                "assignment_a": a_nv01.public_code,
                "assignment_b_code": a_nv04.public_code.lower(),
                "csrfmiddlewaretoken": emp_client.cookies["csrftoken"].value,
            })
            swap = SwapRequest.objects.get(assignment_a=a_nv01, assignment_b=a_nv04)
            self.assertRedirects(post_resp, reverse("lichca:swap_detail", args=[swap.pk]))
            self.assertContains(emp_client.get(reverse("lichca:my_swaps")), "Chờ đối tác")

            swap = SwapRequest.objects.get(assignment_a=a_nv01, assignment_b=a_nv04)
            partner_client = Client(enforce_csrf_checks=True)
            partner_client.force_login(a_nv04.employee.user)
            partner_client.get(reverse("lichca:swap_detail", args=[swap.pk]))
            consent = partner_client.post(reverse("lichca:swap_respond", args=[swap.pk]), {
                "action": "accept",
                "csrfmiddlewaretoken": partner_client.cookies["csrftoken"].value,
            })
            self.assertEqual(consent.status_code, 302)

            other_client = Client(enforce_csrf_checks=True)
            self._login(other_client, other_manager.username, pw)
            other_client.get(reverse("lichca:shift_list"))
            self.assertEqual(other_client.post(
                reverse("lichca:swap_approve", args=[swap.pk]),
                {"csrfmiddlewaretoken": other_client.cookies["csrftoken"].value},
            ).status_code, 403)

            mgr_client = Client(enforce_csrf_checks=True)
            self._login(mgr_client, manager.username, pw)
            manage_url = reverse("lichca:manage_swaps")
            mgr_page = mgr_client.get(manage_url)
            self.assertContains(mgr_page, "CA01")
            self.assertContains(mgr_page, "CA03")
            self.assertContains(mgr_page, "Duyệt đổi ca")

            bad_reject = mgr_client.post(reverse("lichca:swap_reject", args=[swap.pk]), {
                "reason": "   ",
                "csrfmiddlewaretoken": mgr_client.cookies["csrftoken"].value,
            })
            self.assertEqual(bad_reject.status_code, 200)
            self.assertContains(bad_reject, "Hãy ghi lý do từ chối")

            approve_resp = mgr_client.post(reverse("lichca:swap_approve", args=[swap.pk]), {
                "csrfmiddlewaretoken": mgr_client.cookies["csrftoken"].value,
            })
            self.assertRedirects(approve_resp, reverse("lichca:swap_detail", args=[swap.pk]))
            self.assertContains(mgr_client.get(manage_url), "Đã duyệt")

        self.assertEqual(set(ca01.assignment_set.values_list("employee__code", flat=True)), {"NV04", "NV05"})
        self.assertEqual(list(ca03.assignment_set.values_list("employee__code", flat=True)), ["NV01"])

    def test_manager_sees_validation_error_on_web_when_approve_fails_then_rejects(self):
        manager, user_nv01, _, _, _, a_nv01, _, a_nv04 = setup_published_ca01_and_ca03()
        pw = "swap-web-pass-456"
        manager.set_password(pw)
        manager.save(update_fields=["password"])

        with patch("lichca.services.timezone", wraps=timezone) as s_clock:
            s_clock.now.return_value = berlin_time(11, 20, 10, 0)
            swap = confirmed_swap(user_nv01, a_nv01.public_code, a_nv04.public_code)

        Evidence.objects.filter(employee__code="NV04", evidence_type__code="GIAY_BEP").update(
            valid_until=berlin_time(11, 22, 0, 0).date(),
        )

        mgr_client = Client(enforce_csrf_checks=True)
        self._login(mgr_client, manager.username, pw)
        manage_url = reverse("lichca:manage_swaps")
        mgr_client.get(manage_url)

        with patch("lichca.services.timezone", wraps=timezone) as s_clock:
            s_clock.now.return_value = berlin_time(11, 20, 11, 0)
            fail_resp = mgr_client.post(reverse("lichca:swap_approve", args=[swap.pk]), {
                "csrfmiddlewaretoken": mgr_client.cookies["csrftoken"].value,
            })
        self.assertEqual(fail_resp.status_code, 200)
        self.assertContains(fail_resp, "GIAY_BEP của NV04 hết hạn ngày 22/11/2026")

        reject_resp = mgr_client.post(reverse("lichca:swap_reject", args=[swap.pk]), {
            "reason": "NV04 cần gia hạn GIAY_BEP trước khi đổi.",
            "csrfmiddlewaretoken": mgr_client.cookies["csrftoken"].value,
        })
        self.assertRedirects(reject_resp, reverse("lichca:swap_detail", args=[swap.pk]))
        self.assertContains(mgr_client.get(manage_url), "Từ chối")
        self.assertContains(mgr_client.get(manage_url), "NV04 cần gia hạn GIAY_BEP trước khi đổi.")
