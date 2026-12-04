"""Read-only projected-schedule checks and locked compensation bookkeeping.

All calculations include draft/current assignments and declared outside work.
Unknown outside-work history never supplies averaging credit implicitly.
"""

from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta

from django.utils import timezone

from .holidays import STATES, holidays, shift_holidays
from .legal_rules import pause_problems, work_intervals
from .models import Assignment, AveragingPeriod, CompensationDebt, Employee, ExternalWork, ProtectedRest, Shift, SundayBaseline

DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)


def instant(day, clock=time.min):
    return datetime.combine(day, clock, timezone.get_default_timezone()).astimezone(UTC)


def day_work(rows):
    result = defaultdict(timedelta)
    for row in rows:
        for start, end in work_intervals(row):
            while start < end:
                day = timezone.localdate(start)
                stop = min(end, instant(day + DAY))
                result[day] += stop - start
                start = stop
    return result


def schedule(employee, others, candidate=None):
    rows = list(others.select_related("branch").prefetch_related("breaks"))
    external = ExternalWork.objects.filter(employee=employee)
    if isinstance(candidate, ExternalWork) and candidate.pk is not None:
        external = external.exclude(pk=candidate.pk)
    rows += list(external)
    if candidate is not None:
        rows.append(candidate)
    return rows


def current_schedule(employee):
    return schedule(employee, Shift.objects.filter(
        assignment__employee=employee, assignment__removed_at__isnull=True,
    ).exclude(status=Shift.Status.CANCELLED).distinct())


def age_on(employee, day):
    born = employee.date_of_birth
    return None if born is None else day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def allows_short_rest(row):
    return getattr(row, "restaurant_rest_exception", False) if isinstance(row, ExternalWork) else row.branch.restaurant_rest_exception


def night_days(rows):
    dates = set()
    for row in rows:
        parts = work_intervals(row)
        if not parts:
            continue
        bakery = not isinstance(row, ExternalWork) and row.branch.bakery
        first = timezone.localdate(row.start_at) - DAY
        last = timezone.localdate(row.end_at)
        while first <= last:
            start = instant(first, time(22 if bakery else 23))
            end = instant(first + DAY, time(5 if bakery else 6))
            duration = sum((min(b, end) - max(a, start) for a, b in parts if a < end and b > start), timedelta())
            if duration > timedelta(hours=2):
                dates.add(first)
            first += DAY
    return dates


def is_night_worker(employee, rows, year):
    return employee.night_worker or sum(day.year == year for day in night_days(rows)) >= 48


def holiday_name(row, day):
    try:
        return shift_holidays(row, day.year).get(day), False
    except ValueError:
        # A missing state is immaterial on a date that is not a regional holiday.
        if not 2020 <= day.year <= 2099:
            return None, True
        values = {holidays(day.year, state, local_corpus_christi=True, local_assumption=True, augsburg_peace=True).get(day) for state in STATES}
        if len(values) == 1:
            return values.pop(), False
        return None, True


def compensation_facts(employee, rows):
    """Return derived debts, selected protected rests, and dates needing a state."""
    facts, unknown = {}, set()
    for row in rows:
        for day in day_work([row]):
            name, missing = holiday_name(row, day)
            if missing:
                unknown.add(day)
            kind = "SUNDAY" if day.weekday() == 6 else ("HOLIDAY" if name else None)
            if kind:
                key = (kind, day.isoformat())
                facts[key] = {"kind": kind, "source_key": day.isoformat(), "source_day": day,
                              "due_at": instant(day + timedelta(days=14 if kind == "SUNDAY" else 56))}
    spans = sorted(rows, key=lambda row: (row.start_at.astimezone(UTC), row.end_at.astimezone(UTC)))
    latest = None
    for row in spans:
        if latest is not None:
            start, end = latest.end_at.astimezone(UTC), row.start_at.astimezone(UTC)
            age = age_on(employee, timezone.localdate(end))
            if (age is not None and age >= 18 and timedelta(hours=10) <= end - start < timedelta(hours=11)
                    and allows_short_rest(latest) and allows_short_rest(row)):
                key = ("REST12", start.isoformat() + "|" + end.isoformat())
                facts[key] = {"kind": "REST12", "source_key": key[1], "source_day": timezone.localdate(end),
                              "due_at": end + timedelta(weeks=4), "short_end": end}
        if latest is None or row.end_at.astimezone(UTC) > latest.end_at.astimezone(UTC):
            latest = row
    rests = list(ProtectedRest.objects.filter(employee=employee).order_by("start_at", "pk"))
    used = set()
    for fact in facts.values():
        matches = [rest for rest in rests if rest.kind == fact["kind"] and rest.source_day == fact["source_day"]
                   and rest.end_at.astimezone(UTC) <= fact["due_at"]
                   and (fact["kind"] != "REST12" or rest.start_at.astimezone(UTC) >= fact["short_end"])]
        fact["planned_rest"] = matches[0] if matches else None
        rest = fact["planned_rest"]
        free = rest is not None and not any(row.start_at < rest.end_at and row.end_at > rest.start_at for row in rows)
        # Each reduction needs a different 12-hour recovery interval.
        if free and not any(rest.start_at < end and rest.end_at > start for start, end in used):
            fact["rest"] = rest
            used.add((rest.start_at, rest.end_at))
        else:
            fact["rest"] = None
    return facts, unknown


def period_total(period, rows):
    start, end = instant(period.start_on), instant(period.end_on + DAY)
    duration = sum((min(b, end) - max(a, start) for row in rows for a, b in work_intervals(row)
                    if a < end and b > start), timedelta())
    days = (period.end_on - period.start_on).days + 1
    workdays = sum((period.start_on + timedelta(days=i)).weekday() < 6 for i in range(days))
    return duration, timedelta(hours=8 * workdays)


def labor_issues(employee, candidate, others):
    from .services import AssignmentIssue, _format_minutes
    rows = schedule(employee, others, candidate)
    parts = work_intervals(candidate)
    candidate_days = day_work([candidate])
    first_day = min(candidate_days)
    age = age_on(employee, first_day)

    def issue(code, message, field=None, actual=None):
        return AssignmentIssue(code, message, employee=employee.code, field=field, actual=actual)

    if age is None:
        yield issue("NEED_DATA", "Cần HR xác minh ngày sinh để chọn đúng bộ quy tắc người trưởng thành hoặc vị thành niên.", "date_of_birth")
    elif age < 15:
        yield issue("MINOR_AGE", "Chưa đủ 15 tuổi: không được xếp ca nhà hàng theo luồng lao động thông thường.", "date_of_birth")
    minor = age is not None and age < 18
    rest_minutes = 720 if minor else 660
    other_rows = [row for row in rows if row is not candidate]
    spans = [(row.start_at.astimezone(UTC), row.end_at.astimezone(UTC), row) for row in other_rows]
    start, end = candidate.start_at.astimezone(UTC), candidate.end_at.astimezone(UTC)
    overlaps = any(a < end and start < b for a, b, _ in spans)
    if overlaps:
        yield issue("OVERLAP", f"Nhân viên {employee.code} đã có ca trùng giờ, kể cả giờ khai báo ở nơi khác.")
    for a, b, row in spans:
        gap = start - b if b <= start else (a - end if a >= end else None)
        if gap is not None and gap < timedelta(minutes=rest_minutes):
            short_allowed = (not minor and gap >= timedelta(hours=10) and allows_short_rest(row) and allows_short_rest(candidate))
            if not short_allowed:
                actual = _format_minutes(gap)
                yield issue("REST_SHORT", f"Khoảng nghỉ của {employee.code} là {actual}; cần ít nhất {rest_minutes} phút, ngoại lệ nhà hàng chỉ nhận từ 600 phút khi được bật và theo dõi bù.", "rest_minutes", actual)
                break
    if minor:
        yield from minor_issues(employee, candidate, rows, age, issue)
    else:
        for message in pause_problems(candidate):
            yield issue("BREAK_INVALID", message, "break_start")

    all_parts = [part for row in rows for part in work_intervals(row)]
    periods = list(AveragingPeriod.objects.filter(employee=employee))
    # Check every changed 24-hour window, including work/pause boundaries.
    anchors = {a for a, _ in all_parts} | {b - DAY for _, b in all_parts}
    durations = []
    if not overlaps:
        for anchor in anchors:
            stop = anchor + DAY
            if not any(a < stop and b > anchor for a, b in parts):
                continue
            duration = sum((min(b, stop) - max(a, anchor) for a, b in all_parts if a < stop and b > anchor), timedelta())
            durations.append((duration, anchor))
        if durations:
            duration, anchor = max(durations)
            hard = timedelta(hours=8 if minor else 10)
            if duration > hard:
                actual = _format_minutes(duration)
                yield issue("HOURS_EXCEEDED", f"Tổng giờ trong cửa sổ 24 giờ của {employee.code} là {actual}; trần là {8 if minor else 10} giờ.", "daily_work_minutes", actual)
            elif not minor and duration > timedelta(hours=8):
                night = is_night_worker(employee, rows, first_day.year)
                kinds = {"NIGHT_4W", "NIGHT_1M"} if night else {"NORMAL_24W", "NORMAL_6M"}
                matching = [p for p in periods if p.kind in kinds and p.start_on <= first_day and p.end_on >= max(candidate_days)
                            and p.external_data_complete and period_total(p, rows)[0] <= period_total(p, rows)[1]]
                if not matching:
                    yield issue("HOURS_EXCEEDED", f"Ca/lịch có {_format_minutes(duration)} làm thực; trên 480 phút cần kỳ bình quân {'4 tuần/1 tháng cho lao động đêm' if night else '24 tuần/6 tháng'} đã xác minh đủ giờ ngoài doanh nghiệp và bình quân không quá 8 giờ/ngày làm việc.", "average_period", _format_minutes(duration))
        # A short new shift can exhaust the credit used for an earlier extension.
        for period in periods:
            if period.start_on <= max(candidate_days) and period.end_on >= first_day and period.external_data_complete:
                total, limit = period_total(period, rows)
                if total > limit:
                    yield issue("AVERAGE_EXCEEDED", f"Kỳ {period.start_on:%d/%m/%Y}–{period.end_on:%d/%m/%Y} có {_format_minutes(total)}, vượt mức {_format_minutes(limit)}; không thể lấy ngày chưa khai báo làm tín dụng bù.", "average_period")
                    break

    facts, unknown = compensation_facts(employee, rows)
    if candidate_days.keys() & unknown:
        yield issue("NEED_DATA", "Cần xác minh bang/lịch lễ tại nơi làm việc để kiểm ngày lễ và hạn nghỉ bù.", "federal_state")
    now = timezone.now()
    for fact in facts.values():
        rest = fact["planned_rest"]
        if rest is not None and rest.start_at < end and rest.end_at > start:
            yield issue("PROTECTED_REST_CONFLICT", f"Ca xâm phạm khoảng nghỉ bù {rest.get_kind_display()} đã bố trí cho {employee.code}.", "protected_rest")
        if fact["rest"] is None and fact["due_at"] <= now:
            yield issue("COMPENSATION_OVERDUE", f"{employee.code} có khoản {fact['kind']} từ {fact['source_day']:%d/%m/%Y} đã quá hạn bù. HR cần bố trí/xác minh khoảng nghỉ hợp lệ.", "compensation")
            break


def minor_issues(employee, candidate, rows, age, issue):
    from .holidays import easter
    work = day_work(rows)
    changed = day_work([candidate])
    total = sum(day_work([candidate]).values(), timedelta())
    pauses = sum((b.astimezone(UTC) - a.astimezone(UTC) for a, b in candidate.break_intervals), timedelta())
    required = 60 if total > timedelta(hours=6) else (30 if total > timedelta(hours=4.5) else 0)
    if pauses < timedelta(minutes=required) or any(b - a > timedelta(hours=4.5) for a, b in work_intervals(candidate)):
        yield issue("BREAK_INVALID", "Người dưới 18 tuổi cần 30 phút nghỉ khi trên 4,5 giờ, 60 phút khi trên 6 giờ; không làm liên tục quá 4,5 giờ.", "break_start")
    for a, b in candidate.break_intervals:
        if (b.astimezone(UTC) - a.astimezone(UTC) < timedelta(minutes=15)
                or a.astimezone(UTC) - candidate.start_at.astimezone(UTC) < timedelta(hours=1)
                or candidate.end_at.astimezone(UTC) - b.astimezone(UTC) < timedelta(hours=1)):
            yield issue("BREAK_INVALID", "Nghỉ của người dưới 18 tuổi phải ít nhất 15 phút, cách đầu và cuối ca ít nhất 1 giờ.", "break_start")
            break
    evening_verified = (employee.minor_evening_from is not None and employee.minor_evening_until is not None
                        and employee.minor_evening_from <= min(changed) <= max(changed) <= employee.minor_evening_until
                        and bool(employee.minor_evening_reference.strip()))
    allowed_end = time(22) if age >= 16 and not isinstance(candidate, ExternalWork) and evening_verified else time(20)
    for a, b in work_intervals(candidate):
        a, b = timezone.localtime(a), timezone.localtime(b)
        if a.date() != b.date() or a.time() < time(6) or b.time() > allowed_end:
            yield issue("MINOR_NIGHT", f"Người dưới 18 tuổi chỉ được xếp trong 06:00–{allowed_end:%H:%M} theo cấu hình nhà hàng hiện hành.", "start_at")
            break
    for monday in {day - timedelta(days=day.weekday()) for day in changed}:
        days = [day for day in work if monday <= day < monday + timedelta(weeks=1)]
        if len(days) > 5 or sum((work[day] for day in days), timedelta()) > timedelta(hours=40):
            yield issue("MINOR_WEEK", "Người dưới 18 tuổi không được vượt 5 ngày hoặc 40 giờ làm trong tuần Thứ Hai–Chủ nhật.", "weekly_work")
    for day in changed:
        name, _ = holiday_name(candidate, day)
        if day in {date(day.year, 1, 1), date(day.year, 5, 1), date(day.year, 12, 25), easter(day.year)}:
            yield issue("MINOR_HOLIDAY", "Không xếp người dưới 18 tuổi vào ngày cấm theo JArbSchG §18.", "start_at")
        if day.month == 12 and day.day in (24, 31) and candidate.end_at.astimezone(UTC) > instant(day, time(14)):
            yield issue("MINOR_HOLIDAY", "Ngày 24/12 và 31/12, người dưới 18 tuổi không làm sau 14:00.", "end_at")
    for year, month in {(day.year, day.month) for day in changed if day.weekday() == 6}:
        from calendar import monthrange
        sundays = {date(year, month, d) for d in range(1, monthrange(year, month)[1] + 1) if date(year, month, d).weekday() == 6}
        baseline = dict(SundayBaseline.objects.filter(employee=employee, sunday_date__in=sundays).values_list("sunday_date", "worked_elsewhere"))
        if sundays - baseline.keys():
            yield issue("SUNDAY_DATA_MISSING", "Cần đủ lịch Chủ nhật trong tháng để kiểm ít nhất hai Chủ nhật nghỉ cho người dưới 18 tuổi.", "sunday_date")
        elif len(sundays - ({day for day, worked in baseline.items() if worked} | set(work))) < 2:
            yield issue("MINOR_SUNDAY", "Người dưới 18 tuổi phải có ít nhất hai Chủ nhật không làm việc trong tháng.", "sunday_date")


def sync_compensations(employee_ids=None):
    """Caller holds ScheduleGate. No scheduling action can leave debts out of sync."""
    employees = Employee.objects.all()
    if employee_ids is not None:
        employees = employees.filter(pk__in=employee_ids)
    for employee in employees:
        facts, _ = compensation_facts(employee, current_schedule(employee))
        live = []
        for fact in facts.values():
            rest = fact["rest"]
            row, _ = CompensationDebt.objects.update_or_create(
                employee=employee, kind=fact["kind"], source_key=fact["source_key"], defaults={
                    "source_day": fact["source_day"], "due_at": fact["due_at"], "rest": rest,
                    "status": "FULFILLED" if rest else ("OVERDUE" if fact["due_at"] <= timezone.now() else "OPEN"),
                },
            )
            live.append(row.pk)
        CompensationDebt.objects.filter(employee=employee).exclude(pk__in=live).update(status="VOID")
