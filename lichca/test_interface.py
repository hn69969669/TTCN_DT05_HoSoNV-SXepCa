from datetime import UTC, date, datetime
from types import SimpleNamespace
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse

from .models import Shift
from .schedule_display import calendar_days
from .test_assignments import seed_ca01


class CalendarDisplayTests(SimpleTestCase):
    def test_overnight_shift_is_split_and_overlaps_get_separate_lanes(self):
        shifts = [
            SimpleNamespace(start_at=datetime(2026, 11, 22, 22, tzinfo=UTC),
                            end_at=datetime(2026, 11, 23, 9, tzinfo=UTC)),
            SimpleNamespace(start_at=datetime(2026, 11, 23, 7, tzinfo=UTC),
                            end_at=datetime(2026, 11, 24, 2, tzinfo=UTC)),
        ]
        days = calendar_days(shifts, date(2026, 11, 23))
        monday, tuesday = days[:2]
        self.assertTrue(monday["segments"][0]["continues"])
        self.assertTrue(monday["segments"][1]["overnight"])
        self.assertTrue(tuesday["segments"][0]["continues"])
        self.assertEqual([segment["width"] for segment in monday["segments"]], [50, 50])
        self.assertNotEqual(monday["segments"][0]["left"], monday["segments"][1]["left"])
        for day in days:
            for segment in day["segments"]:
                self.assertGreater(segment["height"], 0)
                self.assertLessEqual(segment["top"] + segment["height"], 100)

    def test_repeated_hour_uses_elapsed_time_and_marks_clock_change(self):
        zone = ZoneInfo("Europe/Berlin")
        shift = SimpleNamespace(start_at=datetime(2026, 10, 25, 2, 30, tzinfo=zone, fold=0),
                                end_at=datetime(2026, 10, 25, 2, 30, tzinfo=zone, fold=1))
        sunday = calendar_days([shift], date(2026, 10, 19))[-1]
        self.assertTrue(sunday["clock_change"])
        self.assertAlmostEqual(sunday["segments"][0]["height"], 100 / 4)
        self.assertEqual(calendar_days([], None), [])


class ScheduleInterfaceTests(TestCase):
    def setUp(self):
        self.manager, self.shift = seed_ca01()
        self.client.force_login(self.manager)
        self.url = reverse("lichca:shift_list")
        self.filters = {"tuan": "2026-11-23", "chi_nhanh": self.shift.branch.code}

    def test_default_and_saved_view_keep_week_filter_and_return_path(self):
        self.assertEqual(self.client.get(self.url, self.filters).context["view_mode"], "list")
        response = self.client.get(self.url, self.filters | {"view": "week", "shortage": "1"})
        self.assertEqual(response.context["view_mode"], "week")
        self.assertEqual(len(response.context["calendar_days"]), 7)
        self.assertIn("shortage=1", response.context["list_url"])
        self.assertIn("view=week", response.context["week_links"][0][1])
        target = self.url + "?" + urlencode(self.filters | {"view": "week", "shortage": "1"})
        self.assertEqual(response.context["return_query"], urlencode({"next": target}))
        self.assertEqual(self.client.get(self.url, self.filters).context["view_mode"], "week")
        self.client.get(self.url, self.filters | {"view": "list"})
        self.assertEqual(self.client.get(self.url, self.filters).context["view_mode"], "list")
        other = Client()
        other.force_login(self.manager)
        self.assertEqual(other.get(self.url, self.filters).context["view_mode"], "list")

    def test_views_have_same_authorized_shifts_and_shortage_filter(self):
        sets = []
        for mode in ("list", "week"):
            response = self.client.get(self.url, self.filters | {"view": mode, "shortage": "1"})
            shifts = response.context["shifts"]
            sets.append({shift.pk for shift in shifts})
            self.assertTrue(all(shift.branch_id == self.shift.branch_id for shift in shifts))
            self.assertTrue(all(shift.remaining_count > 0 and shift.status != Shift.Status.CANCELLED for shift in shifts))
            self.assertNotContains(response, "CA02")
        self.assertEqual(*sets)
        response = self.client.get(self.url, self.filters | {"chi_nhanh": "999999", "view": "week"})
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(response.context["shifts"])

    def test_candidate_groups_keep_rejection_reason_and_persist_one_assignment(self):
        detail = reverse("lichca:shift_detail", args=[self.shift.pk])
        response = self.client.get(detail)
        self.assertIn("NV01", [row["employee"].code for row in response.context["eligible_candidates"]])
        blocked = {row["employee"].code: row for row in response.context["blocked_candidates"]}
        self.assertTrue(blocked["NV02"]["issues"])
        assign = reverse("lichca:shift_assign", args=[self.shift.pk])
        rejected = self.client.post(assign, {"employee": "NV02"})
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(self.shift.assignment_set.count(), 0)
        self.client.post(assign, {"employee": "NV01"})
        response = self.client.get(detail)
        self.assertEqual(response.context["headcount"], 1)
        self.assertNotIn("NV01", [row["employee"].code for row in response.context["eligible_candidates"]])
        self.assertContains(response, "1/2 người")
        self.assertEqual(self.shift.assignment_set.count(), 1)
