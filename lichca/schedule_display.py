"""Prepare branch-local calendar segments for the two schedule views."""

from datetime import UTC, datetime, time, timedelta
from math import ceil

from django.utils import timezone

from .services import local_midnight_utc


def calendar_days(shifts, week_start):
    if week_start is None:
        return []
    zone = timezone.get_default_timezone()
    first_hour, last_hour = 8, 19
    if shifts:
        starts = [timezone.localtime(shift.start_at, zone) for shift in shifts]
        ends = [timezone.localtime(shift.end_at, zone) for shift in shifts]
        first_hour = max(0, min(value.hour for value in starts) - 1)
        last_hour = min(24, max(ceil(value.hour + value.minute / 60) for value in ends) + 1)
        if any(start.date() != end.date() for start, end in zip(starts, ends)):
            first_hour, last_hour = 0, 24
    days = []
    for offset in range(7):
        day = week_start + timedelta(days=offset)
        start = local_midnight_utc(day, zone)
        end = local_midnight_utc(day + timedelta(days=1), zone)
        clock_change = (end - start).total_seconds() != 86400
        window_start = timezone.make_aware(datetime.combine(day, time(first_hour)), zone).astimezone(UTC)
        window_end = end if last_hour == 24 else timezone.make_aware(datetime.combine(day, time(last_hour)), zone).astimezone(UTC)
        seconds = (window_end - window_start).total_seconds()
        segments = []
        lane_ends = []
        for shift in shifts:
            left = max(shift.start_at.astimezone(UTC), start)
            right = min(shift.end_at.astimezone(UTC), end)
            if left >= right:
                continue
            top = (left - window_start).total_seconds() / seconds * 100
            bottom = (right - window_start).total_seconds() / seconds * 100
            # Reserve readable space for short adjacent shifts as well as overlaps.
            visual_end = max(bottom, top + 12)
            lane = next((i for i, limit in enumerate(lane_ends) if limit <= top), len(lane_ends))
            if lane == len(lane_ends):
                lane_ends.append(visual_end)
            else:
                lane_ends[lane] = visual_end
            segments.append({"shift": shift, "top": top, "height": bottom - top, "lane": lane,
                             "continues": shift.start_at < start, "overnight": shift.end_at > end})
        lanes = max(len(lane_ends), 1)
        for segment in segments:
            segment["left"] = segment["lane"] / lanes * 100
            segment["width"] = 100 / lanes
        ticks = []
        for hour in range(first_hour, last_hour, 2):
            moment = timezone.make_aware(datetime.combine(day, time(hour)), zone)
            ticks.append({"label": f"{hour:02}:00", "top": (moment.astimezone(UTC) - window_start).total_seconds() / seconds * 100})
        days.append({"date": day, "today": day == timezone.localdate(), "segments": segments,
                     "ticks": ticks, "clock_change": clock_change})
    return days
