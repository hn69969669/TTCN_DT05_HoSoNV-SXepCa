"""Date and pause rules used by the limited adult-worker M3 simulation."""

from calendar import monthrange
from datetime import UTC, date, timedelta


IFSG_INITIAL = "IFSG_DAU"
IFSG_REFRESHER = "IFSG_NHAC"
IFSG_TYPES = {IFSG_INITIAL, IFSG_REFRESHER}
DEMO_MIN_SUNDAYS_OFF = 15


def sundays_in_employment_year(started_on, year, *, minimum=DEMO_MIN_SUNDAYS_OFF):
    """Sundays on/after hire and the rounded-up DT05 minimum for that year."""
    first_day = date(year, 1, 1)
    first = first_day + timedelta(days=(6 - first_day.weekday()) % 7)
    last = date(year, 12, 31)
    all_sundays = tuple(first + timedelta(days=i) for i in range(0, (last - first).days + 1, 7))
    employed = tuple(day for day in all_sundays if day >= started_on)
    quota = (minimum * len(employed) + len(all_sundays) - 1) // len(all_sundays)
    return employed, quota


def calendar_months_after(day, months):
    month_index = day.year * 12 + day.month - 1 + months
    year, month = divmod(month_index, 12)
    # Saturation keeps legacy dates at the DateField upper bound readable.
    if year > date.max.year:
        return date.max
    month += 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def evidence_expiry(record, type_code):
    """Effective expiry for both scheduling and warnings; leave stored facts intact."""
    expiry = record.valid_until
    if type_code == IFSG_REFRESHER:
        due = calendar_months_after(record.issued_on, 24)
        return min(expiry, due) if expiry is not None else due
    return expiry


def work_intervals(shift):
    start, end = shift.start_at.astimezone(UTC), shift.end_at.astimezone(UTC)
    intervals = []
    cursor = start
    for pause_start, pause_end in shift.break_intervals:
        pause_start, pause_end = pause_start.astimezone(UTC), pause_end.astimezone(UTC)
        if cursor < pause_start:
            intervals.append((cursor, pause_start))
        cursor = max(cursor, pause_end)
    if cursor < end:
        intervals.append((cursor, end))
    return intervals


def pause_problems(shift):
    """All planned pauses, measured in elapsed UTC time."""
    minute = timedelta(minutes=1)
    intervals = work_intervals(shift)
    work = sum((end - start for start, end in intervals), timedelta())
    pause = timedelta()
    problems = []
    for index, (pause_start, pause_end) in enumerate(shift.break_intervals, 1):
        duration = pause_end.astimezone(UTC) - pause_start.astimezone(UTC)
        pause += duration
        if duration < 15 * minute:
            problems.append("Mỗi khoảng nghỉ nội ca phải dài ít nhất 15 phút; khoảng ngắn hơn không đủ điều kiện Ruhepause.")
        if not (shift.start_at.astimezone(UTC) < pause_start.astimezone(UTC)
                and pause_end.astimezone(UTC) < shift.end_at.astimezone(UTC)):
            problems.append(f"Lần nghỉ {index} phải ngắt thời gian làm việc, không đặt ở đầu hoặc cuối ca.")
    required = 45 if work > 540 * minute else (30 if work > 360 * minute else 0)
    if pause < required * minute:
        problems.append(f"Ca có trên {9 if required == 45 else 6} giờ làm thực cần ít nhất {required} phút nghỉ nội ca.")
    if any(end - start > 360 * minute for start, end in intervals):
        problems.append("Không được làm liên tục quá 6 giờ mà không có khoảng nghỉ nội ca hợp lệ.")
    return problems
