from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import CommandError
from .test_support import call_command
from django.db import connection, connections
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Assignment, Employee, Evidence, ScheduleGate, Shift, ShiftBreak, SwapRequest
from .services import (
    AssignmentRejected, assign_employee, create_shift, decide_swap, edit_shift, evaluate_assignment,
    publish_shift, request_swap, respond_swap, share_assignment,
)
from .state_tokens import shift_edit_token
from .test_assignments import berlin_time, seed_ca01


NOW = datetime(2026, 11, 20, 8, tzinfo=UTC)


def prepare_swap():
    ScheduleGate.objects.get_or_create(pk=1)
    manager, shift = seed_ca01()
    a, _ = assign_employee(manager, shift.code, "NV01")
    assign_employee(manager, shift.code, "NV05")
    publish_shift(manager, shift.code)
    b = Assignment.objects.select_related("shift", "employee").get(shift__code="CA03")
    users = []
    for assignment in (a, b):
        user = get_user_model().objects.create_user(username=assignment.employee.code + "_ux")
        employee = assignment.employee
        employee.user = user
        employee.save(update_fields=["user"])
        users.append(user)
    share_assignment(users[1], b.public_code, available=True)
    return manager, a, b, *users


class CompactScheduleTests(TestCase):
    def setUp(self):
        self.manager, self.sample = seed_ca01()
        self.client.force_login(self.manager)

    def compact_data(self, **changes):
        data = {"day": "2026-11-24", "start_time": "09:00", "end_time": "17:30", "required_count": 1,
                "branch": self.sample.branch_id, "position": self.sample.position_id,
                "breaks-TOTAL_FORMS": 2, "breaks-INITIAL_FORMS": 0,
                "breaks-0-start": "2026-11-24T10:00:00+00:00", "breaks-0-duration": "15",
                "breaks-1-start": "2026-11-24T13:00:00+00:00", "breaks-1-duration": "15"}
        return data | changes

    def test_two_breaks_round_trip_and_preview_does_not_create_a_shift(self):
        url = reverse("lichca:shift_create")
        before = Shift.objects.count()
        response = self.client.post(url, self.compact_data(action="preview"))
        self.assertTrue(response.json()["valid"], response.content)
        self.assertEqual(response.json()["summary"]["work"], 480)
        self.assertEqual(Shift.objects.count(), before)
        response = self.client.post(url, self.compact_data())
        self.assertEqual(response.status_code, 302)
        shift = Shift.objects.latest("pk")
        self.assertEqual(shift.breaks.count(), 2)
        self.assertTrue(shift.code.startswith("CA-"))
        self.assertContains(self.client.get(reverse("lichca:shift_detail", args=[shift.pk])), "480 phút")
        self.assertEqual(evaluate_assignment(Employee.objects.get(code="NV01"), shift).status, "OK")

    def test_extended_hours_preview_explains_employee_checks_without_old_cap(self):
        before = Shift.objects.count()
        for end, minutes in (("18:45", 540), ("19:45", 600), ("20:00", 615)):
            with self.subTest(end=end):
                data = self.compact_data(action="preview", end_time=end, **{
                    "breaks-0-duration": "30", "breaks-1-duration": "15",
                })
                response = self.client.post(reverse("lichca:shift_create"), data)
                summary = response.json()["summary"]
                self.assertTrue(response.json()["valid"])
                self.assertNotIn("trần 8 giờ", " ".join(summary["warnings"]))
                self.assertIn("10 giờ" if minutes > 600 else "bình quân", " ".join(summary["warnings"]))
        self.assertEqual(Shift.objects.count(), before)
        response = self.client.get(reverse("lichca:shift_create"))
        self.assertNotContains(response, "M3 giữ trần 8 giờ")
        self.assertNotContains(response, "M3 hỗ trợ một khoảng nghỉ")

    def test_invalid_optional_time_fields_are_visible_after_submit(self):
        before = Shift.objects.count()
        for field, value in (("end_day", "invalid"), ("start_fold", "invalid"), ("end_fold", "invalid")):
            with self.subTest(field=field):
                response = self.client.post(reverse("lichca:shift_create"), self.compact_data(**{field: value}))
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertContains(response, '<details class="time-options" open>')
        self.assertEqual(Shift.objects.count(), before)

    def test_overlapping_breaks_preserve_the_database_and_show_the_row(self):
        response = self.client.post(reverse("lichca:shift_create"), self.compact_data(**{
            "breaks-1-start": "2026-11-24T10:00:00+00:00",
        }))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "chồng lên")
        self.assertEqual(Shift.objects.count(), 4)

    def test_edit_token_covers_second_break_and_noop_keeps_exact_precision(self):
        first = berlin_time(11, 24, 11).replace(second=15, microsecond=123456)
        second = berlin_time(11, 24, 14).replace(second=17, microsecond=654321)
        intervals = [(first, first + timedelta(minutes=15, microseconds=7)),
                     (second, second + timedelta(minutes=15, microseconds=9))]
        shift = create_shift(self.manager, branch=self.sample.branch, position=self.sample.position,
                             start_at=berlin_time(11, 24, 9), end_at=berlin_time(11, 24, 17, 30), required_count=1,
                             breaks=intervals)
        token = shift_edit_token(shift)
        saved = edit_shift(self.manager, shift.code, expected_state=token, start_at=shift.start_at,
                           end_at=shift.end_at, required_count=2, breaks=shift.break_intervals)
        self.assertEqual(saved.break_intervals, shift.break_intervals)
        with self.assertRaises(AssignmentRejected):
            edit_shift(self.manager, shift.code, expected_state=token, start_at=shift.start_at,
                       end_at=shift.end_at, required_count=3)
        shift.refresh_from_db()
        self.assertEqual(shift.breaks.last().start_at, second)
        url = reverse("lichca:shift_edit", args=[shift.pk])
        page = self.client.get(url)
        self.assertContains(page, 'value="stored" selected', count=2)
        data = {key: value for key, value in page.context["form"].initial.items() if value is not None}
        data.update({"breaks-TOTAL_FORMS": 2, "breaks-INITIAL_FORMS": 2})
        for index, (start, end) in enumerate(shift.break_intervals):
            data[f"breaks-{index}-start"] = start.isoformat()
            data[f"breaks-{index}-duration"] = "stored"
        self.assertEqual(self.client.post(url, data).status_code, 302)
        shift.refresh_from_db()
        self.assertEqual(shift.break_intervals, intervals)

    def test_overnight_shift_and_dst_require_explicit_fold(self):
        response = self.client.post(reverse("lichca:shift_create"), self.compact_data(**{
            "start_time": "22:00", "end_time": "06:00", "breaks-TOTAL_FORMS": 1,
            "breaks-0-start": "2026-11-24T22:45:00+00:00", "breaks-0-duration": "30",
        }))
        self.assertEqual(response.status_code, 302)
        shift = Shift.objects.latest("pk")
        self.assertEqual(shift.end_at, berlin_time(11, 25, 6))
        for day in ("2026-03-29", "2026-10-25"):
            response = self.client.post(reverse("lichca:shift_create"), self.compact_data(**{
                "day": day, "start_time": "02:30", "end_time": "05:00", "breaks-TOTAL_FORMS": 0,
            }))
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors.get("start_time"))

    def test_copy_changes_date_without_assignments_or_publication(self):
        data = self.compact_data(**{"day": "2026-11-24", "break_day": "2026-11-23", "breaks-TOTAL_FORMS": 1,
                                    "breaks-0-start": "2026-11-23T11:00:00+00:00", "breaks-0-duration": "stored"})
        response = self.client.post(reverse("lichca:shift_create") + f"?source={self.sample.pk}", data)
        self.assertEqual(response.status_code, 302)
        copy = Shift.objects.latest("pk")
        self.assertEqual(copy.breaks.get().start_at, berlin_time(11, 24, 12))
        self.assertEqual(copy.assignment_set.count(), 0)
        self.assertEqual(copy.status, Shift.Status.DRAFT)

    def test_preview_keeps_each_duration_with_its_chosen_start_and_add_without_javascript(self):
        data = self.compact_data(**{"breaks-0-start": "2026-11-24T13:00:00+00:00", "breaks-0-duration": "15",
                                    "breaks-1-start": "2026-11-24T10:00:00+00:00", "breaks-1-duration": "30"})
        response = self.client.post(reverse("lichca:shift_create"), data | {"action": "preview"})
        self.assertEqual(response.json()["starts"], [data["breaks-0-start"], data["breaks-1-start"]])
        self.assertEqual(response.json()["ends"], ["2026-11-24T13:15:00+00:00", "2026-11-24T10:30:00+00:00"])
        response = self.client.post(reverse("lichca:shift_create"), data | {"action": "add_break"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["breakset"].total_form_count(), 3)
        self.assertEqual(response.context["breakset"].forms[0]["duration"].value(), "15")

    def test_edit_repeated_hour_same_day_keeps_the_actual_instants(self):
        start = datetime(2026, 10, 25, 0, 45, tzinfo=UTC)
        end = datetime(2026, 10, 25, 1, 15, tzinfo=UTC)
        shift = Shift.objects.create(code="UX-FOLD", branch=self.sample.branch, position=self.sample.position,
                                     start_at=start, end_at=end, required_count=1)
        url = reverse("lichca:shift_edit", args=[shift.pk])
        form = self.client.get(url).context["form"]
        data = {key: value for key, value in form.initial.items() if value is not None}
        response = self.client.post(url, data | {"breaks-TOTAL_FORMS": 0, "breaks-INITIAL_FORMS": 0})
        self.assertEqual(response.status_code, 302)
        shift.refresh_from_db()
        self.assertEqual((shift.start_at, shift.end_at), (start, end))

    def test_strict_seed_detects_additional_break_and_preserve_mode_keeps_it(self):
        self.sample.breaks.create(sequence=1, start_at=berlin_time(11, 23, 15), end_at=berlin_time(11, 23, 15, 15))
        with self.assertRaisesMessage(CommandError, "breaks differ"):
            call_command("seed_demo", manager=self.manager.username, stdout=StringIO())
        call_command("seed_demo", manager=self.manager.username, allow_draft_edits=True, stdout=StringIO())
        self.assertEqual(self.sample.breaks.count(), 2)

    def test_invalid_hours_do_not_lose_the_day_used_for_moving_breaks(self):
        data = self.compact_data(**{"day": "2026-11-25", "start_time": "", "break_day": "2026-11-24"})
        response = self.client.post(reverse("lichca:shift_create"), data)
        self.assertEqual(response.context["break_day"], "2026-11-24")
        data["start_time"] = "09:00"
        response = self.client.post(reverse("lichca:shift_create"), data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Shift.objects.latest("pk").breaks.first().start_at, berlin_time(11, 25, 11))

    def test_prepare_breaks_needs_only_schedule_and_preserves_the_edit_token(self):
        url = reverse("lichca:shift_create")
        data = self.compact_data(branch="", position="")
        response = self.client.post(url, data | {"action": "preview"})
        self.assertTrue(response.json()["valid"], response.content)
        response = self.client.post(url, data | {"action": "add_break"})
        self.assertEqual(response.context["breakset"].total_form_count(), 3)
        self.assertFalse(response.context["form"].is_bound)
        self.assertEqual(Shift.objects.count(), 4)
        edit = reverse("lichca:shift_edit", args=[self.sample.pk])
        token = shift_edit_token(self.sample)
        changed = edit_shift(self.manager, self.sample.code, expected_state=token, start_at=self.sample.start_at,
                             end_at=self.sample.end_at, required_count=3, breaks=self.sample.break_intervals)
        response = self.client.post(edit, self.compact_data(action="add_break", expected_state=token))
        self.assertEqual(response.context["form"].initial["expected_state"], token)
        response = self.client.post(edit, self.compact_data(expected_state=token))
        self.assertContains(response, "Ca đã thay đổi")
        self.assertEqual(Shift.objects.get(pk=changed.pk).required_count, 3)

    def test_unused_custom_duration_cannot_block_a_preset(self):
        for invalid in ("0", "wrong", "-1"):
            response = self.client.post(reverse("lichca:shift_create"), self.compact_data(**{
                "action": "preview", "breaks-0-custom_minutes": invalid,
            }))
            self.assertTrue(response.json()["valid"], response.content)
            self.assertEqual(response.json()["summary"]["pause"], 30)

    def test_deleted_break_is_moved_with_the_day_and_can_be_restored(self):
        data = self.compact_data(**{"day": "2026-11-25", "break_day": "2026-11-24", "breaks-0-DELETE": "on"})
        response = self.client.post(reverse("lichca:shift_create"), data | {"action": "preview"})
        preview = response.json()
        self.assertTrue(preview["valid"], response.content)
        self.assertEqual(preview["row_starts"], ["2026-11-25T10:00:00+00:00", "2026-11-25T13:00:00+00:00"])
        data["break_day"] = preview["break_day"]
        for index, start in enumerate(preview["row_starts"]):
            data[f"breaks-{index}-start"] = start
        del data["breaks-0-DELETE"]
        response = self.client.post(reverse("lichca:shift_create"), data | {"action": "preview"})
        self.assertTrue(response.json()["valid"], response.content)
        self.assertEqual(response.json()["summary"]["pause"], 30)

    def test_duplicate_code_keeps_break_fields_and_shows_the_code_error(self):
        response = self.client.post(reverse("lichca:shift_create"), self.compact_data(code="CA01"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<details open><summary>Mã ca tùy chọn</summary>')
        self.assertEqual(response.context["breakset"].forms[0]["start"].value(), "2026-11-24T10:00:00+00:00")

    def test_repeated_auto_code_creation_returns_one_shift_and_preserves_changed_data(self):
        url = reverse("lichca:shift_create")
        key = self.client.get(url).context["form"].initial["creation_key"]
        data = self.compact_data(creation_key=key)
        first = self.client.post(url, data)
        second = self.client.post(url, data)
        self.assertEqual(first.status_code, 302)
        self.assertEqual(first["Location"], second["Location"])
        self.assertEqual(Shift.objects.count(), 5)
        response = self.client.post(url, data | {"required_count": 2})
        self.assertContains(response, "Biểu mẫu này đã tạo ca")
        self.assertEqual(Shift.objects.latest("pk").required_count, 1)
        self.assertEqual(Shift.objects.count(), 5)
        prepared = self.client.post(url, data | {"action": "add_break"})
        self.assertEqual(prepared.context["form"].initial["creation_key"], key)

    def test_modified_or_other_actors_creation_token_cannot_write(self):
        url = reverse("lichca:shift_create")
        key = self.client.get(url).context["form"].initial["creation_key"]
        response = self.client.post(url, self.compact_data(creation_key=key + "changed"))
        self.assertContains(response, "Biểu mẫu tạo ca không hợp lệ")
        other = get_user_model().objects.create_user(username="other_manager_for_key")
        from .models import ManagerBranch
        ManagerBranch.objects.create(user=other, branch=self.sample.branch)
        self.client.force_login(other)
        response = self.client.post(url, self.compact_data(creation_key=key))
        self.assertContains(response, "Biểu mẫu tạo ca không hợp lệ")
        self.assertEqual(Shift.objects.count(), 4)


class SwapFlowTests(TestCase):
    def setUp(self):
        self.clock = patch("lichca.services.timezone.now", return_value=NOW)
        self.clock.start()
        self.addCleanup(self.clock.stop)
        self.manager, self.a, self.b, self.sender, self.partner = prepare_swap()

    def request(self):
        return request_swap(self.sender, self.a.public_code, self.b.public_code)

    def test_partner_then_manager_swaps_both_once_and_turns_off_sharing(self):
        swap = self.request()
        with self.assertRaises(AssignmentRejected) as blocked:
            decide_swap(self.manager, swap.pk, approve=True)
        self.assertEqual(blocked.exception.evaluation.issues[0].code, "SWAP_PARTNER_REQUIRED")
        respond_swap(self.partner, swap.pk, accept=True)
        for _ in range(2):
            decide_swap(self.manager, swap.pk, approve=True)
        self.a.refresh_from_db()
        self.b.refresh_from_db()
        self.assertEqual((self.a.employee.code, self.b.employee.code), ("NV04", "NV01"))
        self.assertFalse(self.b.swap_available)
        self.client.force_login(self.sender)
        response = self.client.get(reverse("lichca:personal_schedule") + "?tuan=2026-11-23")
        self.assertContains(response, "CA03")
        self.assertNotContains(response, '>CA01<')

    def test_partner_decline_and_unshared_ca_cannot_be_requested(self):
        swap = self.request()
        respond_swap(self.partner, swap.pk, accept=False)
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.DECLINED)
        share_assignment(self.partner, self.b.public_code, available=False)
        with self.assertRaises(AssignmentRejected):
            self.request()
        self.assertEqual(Assignment.objects.get(pk=self.a.pk).employee.code, "NV01")

    def test_duplicate_pair_including_reverse_and_wrong_owner_are_rejected(self):
        self.request()
        share_assignment(self.sender, self.a.public_code, available=True)
        with self.assertRaises(AssignmentRejected):
            request_swap(self.partner, self.b.public_code, self.a.public_code)
        with self.assertRaises(PermissionDenied):
            request_swap(self.partner, self.a.public_code, self.b.public_code)

    def test_new_evidence_failure_after_consent_preserves_both_assignments(self):
        swap = self.request()
        respond_swap(self.partner, swap.pk, accept=True)
        Evidence.objects.filter(employee=self.b.employee, evidence_type__code="GIAY_BEP").update(valid_until=NOW.date())
        with self.assertRaises(AssignmentRejected):
            decide_swap(self.manager, swap.pk, approve=True)
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.PENDING)
        self.assertEqual(Assignment.objects.get(pk=self.a.pk).employee.code, "NV01")
        decide_swap(self.manager, swap.pk, approve=False, reason="Cần bổ sung minh chứng.")
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.REJECTED)

    def test_failure_between_writes_rolls_back_both_owners_and_decision(self):
        swap = self.request()
        respond_swap(self.partner, swap.pk, accept=True)
        original_save = Assignment.save

        def failing_save(row, *args, **kwargs):
            if row.pk == self.b.pk and "employee" in kwargs.get("update_fields", []):
                raise RuntimeError("Simulated second write failure")
            return original_save(row, *args, **kwargs)

        with patch.object(Assignment, "save", failing_save), self.assertRaises(RuntimeError):
            decide_swap(self.manager, swap.pk, approve=True)
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.PENDING)
        self.assertEqual((Assignment.objects.get(pk=self.a.pk).employee.code, Assignment.objects.get(pk=self.b.pk).employee.code), ("NV01", "NV04"))

    def test_web_privacy_csrf_and_actual_three_role_flow(self):
        self.client.force_login(self.sender)
        url = reverse("lichca:swap_create", args=[self.a.public_code])
        self.assertContains(self.client.get(url), "NV04")
        self.assertNotContains(self.client.get(url), "IFSG")
        response = self.client.post(url, {"target": self.b.public_code, "action": "send"})
        self.assertEqual(response.status_code, 302)
        swap = SwapRequest.objects.get()
        response = self.client.post(reverse("lichca:swap_respond", args=[swap.pk]), {"action": "accept"})
        self.assertEqual(response.status_code, 403)
        self.client.force_login(self.partner)
        self.assertContains(self.client.get(reverse("lichca:swap_detail", args=[swap.pk])), "Đồng ý đổi")
        self.client.post(reverse("lichca:swap_respond", args=[swap.pk]), {"action": "accept"})
        self.client.force_login(self.manager)
        self.assertContains(self.client.get(reverse("lichca:swap_detail", args=[swap.pk])), "Duyệt đổi hai ca")
        self.client.post(reverse("lichca:swap_decide", args=[swap.pk]), {"action": "approve"})
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.APPROVED)

    def test_other_request_becomes_stale_and_unrelated_user_sees_neither_request_nor_action(self):
        first = self.request()
        other = Assignment.objects.get(shift=self.a.shift, employee__code="NV05")
        user = get_user_model().objects.create_user(username="other_sender")
        other.employee.user = user
        other.employee.save(update_fields=["user"])
        second = request_swap(user, other.public_code, self.b.public_code)
        respond_swap(self.partner, first.pk, accept=True)
        respond_swap(self.partner, second.pk, accept=True)
        decide_swap(self.manager, first.pk, approve=True)
        with self.assertRaises(AssignmentRejected) as error:
            decide_swap(self.manager, second.pk, approve=True)
        self.assertEqual(error.exception.evaluation.issues[0].code, "SWAP_STALE")
        second.refresh_from_db()
        self.assertEqual(second.status, SwapRequest.Status.PENDING)
        stranger = get_user_model().objects.create_user(username="stranger")
        self.client.force_login(stranger)
        self.assertEqual(self.client.get(reverse("lichca:swap_detail", args=[first.pk])).status_code, 404)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.partner)
        self.assertEqual(csrf_client.post(reverse("lichca:swap_respond", args=[second.pk]), {"action": "decline"}).status_code, 403)

    def test_send_after_partner_stops_sharing_recovers_on_the_same_screen(self):
        self.client.force_login(self.sender)
        url = reverse("lichca:swap_create", args=[self.a.public_code])
        self.assertEqual(self.client.post(url, {"target": self.b.public_code, "action": "review"}).status_code, 200)
        share_assignment(self.partner, self.b.public_code, available=False)
        response = self.client.post(url, {"target": self.b.public_code, "action": "send"})
        self.assertContains(response, "Ca vừa ngừng chia sẻ hoặc đã thay đổi")
        self.assertEqual(SwapRequest.objects.count(), 0)

    def test_repeated_send_opens_the_pending_request_without_making_a_second_one(self):
        self.client.force_login(self.sender)
        url = reverse("lichca:swap_create", args=[self.a.public_code])
        data = {"target": self.b.public_code, "action": "send"}
        self.client.post(url, data)
        swap = SwapRequest.objects.get()
        share_assignment(self.partner, self.b.public_code, available=False)
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("lichca:swap_detail", args=[swap.pk]))
        self.assertEqual(SwapRequest.objects.count(), 1)

    def test_failed_manager_decision_preserves_the_entered_reason(self):
        swap = self.request()
        respond_swap(self.partner, swap.pk, accept=True)
        self.client.force_login(self.manager)
        response = self.client.post(reverse("lichca:swap_decide", args=[swap.pk]), {"action": "reject", "reason": "   "})
        self.assertContains(response, "Hãy ghi lý do từ chối")
        self.assertEqual(response.context["reason"], "   ")
        swap.refresh_from_db()
        self.assertEqual(swap.status, SwapRequest.Status.PENDING)


class SwapConcurrencyTests(TransactionTestCase):
    def test_two_sql_sessions_approve_the_same_swap_once(self):
        with patch("lichca.services.timezone.now", return_value=NOW):
            manager, a, b, sender, partner = prepare_swap()
            swap = request_swap(sender, a.public_code, b.public_code)
            respond_swap(partner, swap.pk, accept=True)
            barrier = Barrier(2)

            def approve():
                connections.close_all()
                try:
                    actor = get_user_model().objects.get(pk=manager.pk)
                    barrier.wait(timeout=20)
                    return decide_swap(actor, swap.pk, approve=True).status
                finally:
                    connections.close_all()

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: approve(), range(2)))
            self.assertEqual(results, [SwapRequest.Status.APPROVED] * 2)
            self.assertEqual((Assignment.objects.get(pk=a.pk).employee.code, Assignment.objects.get(pk=b.pk).employee.code), ("NV04", "NV01"))


class ScheduleUpgradeTests(TransactionTestCase):
    def test_legacy_break_precision_pending_and_decided_history_survive_upgrade(self):
        old_target = [("lichca", "0004_published_shift_adjustment")]
        target = [("lichca", "0006_merge_assignment_codes")]
        executor = MigrationExecutor(connection)
        try:
            executor.migrate(old_target)
            apps = executor.loader.project_state(old_target).apps
            user = apps.get_model("auth", "User").objects.create(username="migration_manager")
            branch = apps.get_model("lichca", "Branch").objects.create(code="MIG-CN", name="Migration")
            position = apps.get_model("lichca", "Position").objects.create(code="MIG-P", name="Migration")
            start = datetime(2026, 10, 25, 0, 30, 15, 123456, tzinfo=UTC)
            pause_start = start + timedelta(hours=1)
            shift = apps.get_model("lichca", "Shift").objects.create(
                code="MIG-A", branch=branch, position=position, start_at=start, end_at=start + timedelta(hours=4),
                break_start=pause_start, break_end=pause_start + timedelta(minutes=30), required_count=2,
            )
            employees = [apps.get_model("lichca", "Employee").objects.create(
                code=f"MIG-NV{i}", display_name="Migration", home_branch=branch, started_on=NOW.date(),
            ) for i in range(2)]
            assignments = [apps.get_model("lichca", "Assignment").objects.create(
                public_code=f"MIG-PC{i}", shift=shift, employee=employee,
            ) for i, employee in enumerate(employees)]
            Swap = apps.get_model("lichca", "SwapRequest")
            common = dict(assignment_a=assignments[0], assignment_b=assignments[1],
                          original_a_employee=employees[0], original_b_employee=employees[1], created_by=user)
            pending = Swap.objects.create(**common, status="PENDING")
            decided = Swap.objects.create(**common, status="APPROVED", decided_by=user, decided_at=NOW)
            MigrationExecutor(connection).migrate(target)
            self.assertEqual(ShiftBreak.objects.get(shift_id=shift.pk).start_at, pause_start)
            self.assertEqual(SwapRequest.objects.get(pk=pending.pk).status, SwapRequest.Status.WAITING_PARTNER)
            historical = SwapRequest.objects.get(pk=decided.pk)
            self.assertEqual(historical.decided_at, NOW)
            self.assertIsNone(historical.partner_responded_at)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
