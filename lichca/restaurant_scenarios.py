"""Synthetic restaurant fixtures, with interactive cases exercised through production services.

Historical shifts are import facts just like seed_demo (never backdate a live approval).
New leave, claim, swap, coverage and evidence decisions use the actual service layer.
"""

from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError

from . import services
from .availability_services import save_weekly_availability, send_availability_reminders, week_monday
from .compliance_rules import age_on, instant
from .compliance_services import claim_open_shift, decide_open_claim
from .demo_safety import DEMO_UNSET_PASSWORD
from .holidays import STATES, holidays
from .leave_services import cancel_leave_request, decide_leave_request, submit_leave_request
from .legal_rules import calendar_months_after, sundays_in_employment_year
from .models import (
    Assignment, AveragingPeriod, Branch, Employee, EmployeeAvailability, EmployeeBranch,
    EmployeePosition, Evidence, EvidenceType, ExternalWork, ManagerBranch, Position,
    PositionRequirement, ProtectedRest, Shift, ShiftEvent, StaffingFloor, SundayBaseline,
)
from .profile_services import decide_evidence, review_token, submission_token, submit_evidence
from .state_tokens import shift_adjustment_token


# Seats per branch and number of historical weeks. Four workstations × two
# services × two alternating teams = a full rotation of 16 people.
SCALES = {"demo": (16, 3), "load": (64, 16)}
STATIONS = (("BEP", "Bếp nóng"), ("BAN", "Phục vụ bàn"), ("BAR", "Pha chế"), ("THU_NGAN", "Thu ngân"))
DAY = timedelta(days=1)
WEEK = 7 * DAY
FUTURE = 21
User = get_user_model()


def _catalog():
    types = [
        EvidenceType.objects.create(
            code=code, name=name, category=EvidenceType.Category.TRAINING, expiry_required=code == "IFSG_NHAC",
        )
        for code, name in (
            ("IFSG_DAU", "IfSG §43 · Hướng dẫn ban đầu"),
            ("IFSG_NHAC", "IfSG §43 · Hướng dẫn lại"),
            ("LMHV_SCHULUNG", "LMHV §4 · Vệ sinh thực phẩm"),
        )
    ]
    stations = [Position.objects.create(code=code, name=name) for code, name in STATIONS]
    PositionRequirement.objects.bulk_create([
        PositionRequirement(position=station, evidence_type=kind)
        for station in stations[:3] for kind in types
    ])
    return types, stations


def _managers(branch):
    managers = list(ManagerBranch.objects.filter(
        branch=branch, role=ManagerBranch.Role.MANAGER,
        user__is_active=True, user__is_superuser=False, user__is_staff=False,
    ).select_related("user").order_by("user_id"))
    if managers:
        return [row.user for row in managers]
    owner = ManagerBranch.objects.filter(
        role=ManagerBranch.Role.ADMIN, user__is_active=True, user__is_staff=False,
        user__is_superuser=False,
    ).select_related("user").order_by("user_id").first()
    if not owner:
        raise CommandError(f"{branch.code}: thiếu người duyệt hợp lệ.")
    return [owner.user]


def _team(branch, serial, seats, day, start, *, append):
    existing = list(Employee.objects.filter(home_branch=branch).select_related("user").order_by("code"))
    eligible = set(EmployeeBranch.objects.filter(branch=branch).values_list("employee_id", flat=True))
    for row in existing:
        if (not row.user_id or row.user.is_staff or row.user.is_superuser or not row.user.is_active
                or row.pk not in eligible or not row.date_of_birth or age_on(row, start) < 18
                or row.started_on > start or not row.first_food_activity_on or row.first_food_activity_on > start):
            raise CommandError(f"{row.code}: hồ sơ khung không phù hợp bộ mẫu người lớn đã đi làm.")
    # Do not make legacy users part of scripted cancellations, approvals or
    # test failures. They keep their original qualifications and access.
    active = [] if append else [row for row in existing if row.active]
    spare = [] if append else [row for row in existing if not row.active]
    target = max(seats, ((len(active) + 15) // 16) * 16)
    entries = []
    for n in range(len(active) + 1, target + 1):
        suffix = f"{serial:02d}_{n:03d}"
        entries.append((f"demo_nv{suffix}", f"DNV{suffix}", n))
    if entries:
        if (User.objects.filter(username__in=[k for k, _, _ in entries]).exists()
                or Employee.objects.filter(code__in=[c for _, c, _ in entries]).exists()):
            raise CommandError(f"{branch.code}: trùng mã login hoặc nhân viên mẫu.")
        User.objects.bulk_create([User(username=k, password=DEMO_UNSET_PASSWORD) for k, _, _ in entries], batch_size=90)
        users = User.objects.in_bulk([k for k, _, _ in entries], field_name="username")
        people = []
        for key, code, n in entries:
            joined = day - DAY * (1000 + (n * 43 + serial) % 1400)
            name = ("Minh", "An", "Linh", "Hà", "Thảo", "Bình", "Huy", "Ngọc")[(n + serial) % 8]
            people.append(Employee(
                code=code, user=users[key], display_name=f"{name} · Mẫu {serial:02d}-{n:03d}",
                home_branch=branch, started_on=joined, first_food_activity_on=joined + DAY,
                date_of_birth=date(day.year - 23 - n % 28, 1 + n % 12, 1 + n % 27),
                contact_email=f"{key}@example.invalid",
            ))
        Employee.objects.bulk_create(people, batch_size=80)
        added = list(Employee.objects.filter(user_id__in=[user.pk for user in users.values()]).select_related("user").order_by("code"))
        EmployeeBranch.objects.bulk_create([EmployeeBranch(employee=row, branch=branch) for row in added])
        active.extend(added)
    return active, spare


def _profiles(team, inactive, managers, stations, kinds, start, end, day):
    positions, evidence, baseline, periods = [], [], [], []
    for i, row in enumerate(team + inactive):
        manager = managers[i % len(managers)]
        positions.append(EmployeePosition(employee=row, position=stations[i % 4]))
        first = row.first_food_activity_on
        # Front-desk cashiers do not handle food. Give some a lapsed refresher
        # without assigning them to a food station. Others renew within a month.
        until = day + DAY * (-5 if not row.active or i % 16 == 3 else 25 if i % 4 == 0 else 250 + i)
        refresh = max(first, calendar_months_after(until, -24) - DAY)
        until = min(until, calendar_months_after(refresh, 24))
        for kind, issued, expires, issuer, name in (
            (kinds[0], first - 5 * DAY, None, Evidence.IssuerKind.HEALTH_AUTHORITY, "Gesundheitsamt · mẫu"),
            (kinds[1], refresh, until, Evidence.IssuerKind.EMPLOYER, "Bộ phận đào tạo · mẫu"),
            (kinds[2], first, None, Evidence.IssuerKind.EMPLOYER, "Trung tâm vệ sinh thực phẩm · mẫu"),
        ):
            evidence.append(Evidence(
                employee=row, evidence_type=kind, issued_on=issued, valid_from=issued,
                valid_until=expires, reference=f"{row.code}-{kind.code}", verified_by=manager,
                issuer_kind=issuer, issuer_name=name, participation_documented=True,
            ))
        if not row.active:
            continue
        for year in range(start.year, end.year + 1):
            sundays, _ = sundays_in_employment_year(row.started_on, year)
            baseline.extend(SundayBaseline(employee=row, sunday_date=s, worked_elsewhere=False) for s in sundays)
        periods.append(AveragingPeriod(
            employee=row, start_on=start, end_on=start + 167 * DAY, kind=AveragingPeriod.Kind.NORMAL_24W,
            external_data_complete=True, verified_by=manager, reference=f"Đối chiếu giờ làm · {row.code}",
        ))
    EmployeePosition.objects.bulk_create(positions)
    Evidence.objects.bulk_create(evidence, batch_size=90)
    SundayBaseline.objects.bulk_create(baseline, batch_size=400)
    AveragingPeriod.objects.bulk_create(periods, batch_size=100)


def _availability(team, start, end):
    # Both day shifts and evening shifts are possible within a team. Only
    # mark unused periods busy; a closing shift needs the next day's EVENING too.
    for offset in range(0, (end - start).days + 1, 7):
        monday = start + offset * DAY
        EmployeeAvailability.objects.bulk_create([
            EmployeeAvailability(
                employee=e, week_start=monday, work_date=monday + d * DAY, slot=slot,
                available=not (slot == ("MORNING" if i % 8 >= 4 else "EVENING") and (i + d) % 3 == 0),
            )
            for i, e in enumerate(team) for d in range(7) for slot in EmployeeAvailability.Slot.values
        ], batch_size=200)


def _dates(branch, start, end):
    closed = set()
    for year in range(start.year, end.year + 1):
        closed.update(holidays(
            year, branch.federal_state, local_corpus_christi=branch.local_corpus_christi,
            local_assumption=branch.local_assumption, augsburg_peace=branch.augsburg_peace,
        ))
    return [d for i in range((end - start).days + 1)
            if (d := start + i * DAY).weekday() < 6 and d not in closed]


def _rota(branch, serial, team, managers, positions, dates, day):
    headcount = len(team) // 16
    existing = set(Shift.objects.filter(branch=branch).values_list("position_id", flat=True))
    StaffingFloor.objects.bulk_create([
        StaffingFloor(branch=branch, position=station, minimum_on_duty=headcount)
        for station in positions if station.pk not in existing
    ])
    shifts, planned = [], {}
    workdays = set(dates)
    for d in dates:
        for service in (0, 1):
            late = service and d.weekday() == 4 and d + DAY in workdays
            start = instant(d, time(19 if late else 17 if service else 10))
            for idx, station in enumerate(positions):
                code = f"R{serial:02d}-{d:%Y%m%d}-{station.code}-{'T' if service else 'S'}"
                slot = idx + service * 4 + (d.toordinal() % 2) * 8
                planned[code] = team[slot::16]
                shifts.append(Shift(
                    code=code, branch=branch, position=station,
                    start_at=start, end_at=start + timedelta(minutes=330 if late else 300),
                    required_count=headcount, status=Shift.Status.PUBLISHED,
                    published_at=instant(min(day - DAY, d - WEEK), time(9)),
                    published_by=managers[(idx + service + d.toordinal()) % len(managers)],
                ))
    # Imported shifts have no pauses (5–5.5 hours), stable identifiers and
    # one publication event per shift. Reload keys for SQL Server without RETURNING.
    Shift.objects.bulk_create(shifts, batch_size=100)
    loaded = list(Shift.objects.filter(branch=branch, code__in=planned.keys()).order_by("code"))
    ShiftEvent.objects.bulk_create([
        ShiftEvent(shift=s, kind=ShiftEvent.Kind.PUBLISHED, occurred_at=s.published_at, actor_id=s.published_by_id)
        for s in loaded
    ], batch_size=120)
    Assignment.objects.bulk_create([
        Assignment(public_code=f"{s.code}-{row.code}", employee=row, shift=s)
        for s in loaded for row in planned[s.code]
    ], batch_size=150)
    return {s.code: s for s in loaded}


def _submissions(team, managers, refresher, day):
    for i in (0, 3, 4):
        e = team[i]
        previous = Evidence.objects.get(employee=e, evidence_type=refresher)
        issued = day - DAY
        request = submit_evidence(
            e.user, expected_state=submission_token(e, renewal_of=previous.pk),
            evidence_type=refresher, issued_on=issued, valid_from=issued,
            valid_until=calendar_months_after(issued, 24), reference=f"{e.code}-GIAHAN",
            issuer_name="Lớp hướng dẫn lại · mẫu",
        )
        if i == 3:
            decide_evidence(
                managers[0], request.pk, expected_state=review_token(request),
                action="return", reason="Vui lòng bổ sung xác nhận tham dự buổi hướng dẫn.",
            )
        if i == 4:
            decide_evidence(
                managers[-1], request.pk, expected_state=review_token(request),
                action="approve", issuer_kind=Evidence.IssuerKind.EMPLOYER,
                participation_documented=True,
            )


def _assigned(shift):
    return shift.assignment_set.select_related("employee__user").order_by("pk").first()


def _leave_and_claims(team, phase, find, manager):
    first, second, third = phase[:3]
    for idx, result in enumerate(("approve", "pending", "reject", "cancel")):
        shift = find(first, idx)
        row = _assigned(shift)
        leave = submit_leave_request(
            row.employee.user, row.public_code,
            ("Khám định kỳ", "Dự lễ tốt nghiệp", "Việc gia đình", "Đổi lịch học")[idx],
        )
        if result == "cancel":
            cancel_leave_request(row.employee.user, leave.pk)
        elif result != "pending":
            decide_leave_request(manager, leave.pk, result, "Đã bố trí tìm người thay." if not idx
                                 else "Chưa đủ người phục vụ đoàn khách đã đặt chỗ.")
    # Three different outcomes for willing substitutes, including a successful
    # re-publication. The first open kitchen shift must remain understaffed.
    for idx, d in enumerate((first, second, third)):
        shift = find(d, idx)
        if idx:
            row = _assigned(shift)
            leave = submit_leave_request(row.employee.user, row.public_code, "Có lịch thi.")
            decide_leave_request(manager, leave.pk, "approve")
        standby = team[idx + (1 - d.toordinal() % 2) * 8]
        claim = claim_open_shift(standby.user, shift.pk)
        if idx == 1:
            decide_open_claim(manager, claim.pk, approve=False, reason="Đã điều phối người từ tổ khác.")
        elif idx == 2:
            decide_open_claim(manager, claim.pk, approve=True)
            shift.refresh_from_db()
            services.publish_shift(manager, shift.code, expected_state=_revision(shift))


def _revision(shift):
    roster = list(services.current_assignments(shift))
    revision = shift.events.order_by("-pk").values_list("pk", flat=True).first()
    return shift_adjustment_token(shift, roster, revision)


def _swaps(phase, find, manager):
    # Same ISO week, same position, distinct dates and opposite teams.
    left, right = next((a, b) for a, b in zip(phase, phase[1:])
                       if b == a + DAY and week_monday(a) == week_monday(b))
    for i, result in enumerate(("waiting", "pending", "accept", "reject", "decline")):
        a, b = [_assigned(find(d, i % 4, i // 4)) for d in (left, right)]
        services.share_assignment(b.employee.user, b.public_code, available=True)
        swap = services.request_swap(a.employee.user, a.public_code, b.public_code)
        if result != "waiting":
            services.respond_swap(b.employee.user, swap.pk, accept=result != "decline")
        if result in {"accept", "reject"}:
            services.decide_swap(
                manager, swap.pk, approve=result == "accept",
                reason="" if result == "accept" else "Cần giữ nguyên người phụ trách chốt quỹ.",
            )


def _exceptions(future, find, manager, serial, team, branch, positions):
    # Published roster becomes invalid through a real availability change,
    # triggering the ordinary blocked-assignment event and employee notice.
    d = future[3]
    lost = _assigned(find(d, 3, 1))
    busy = set(lost.employee.availabilities.filter(
        week_start=week_monday(d), available=False,
    ).values_list("work_date", "slot"))
    save_weekly_availability(lost.employee.user, week_monday(d), busy | {(d, "EVENING")})
    cancelled = find(d, 2, 1)
    services.adjust_published_shift(
        manager, cancelled.code, action="cancel", expected_state=_revision(cancelled),
        reason="Đoàn khách hủy tiệc tối, không mở quầy pha chế.",
    )
    services.create_shift(
        manager, code=f"R{serial:02d}-DU-THAO", branch=branch, position=positions[0],
        start_at=instant(future[4], time(9)), end_at=instant(future[4], time(17)),
        breaks=[(instant(future[4], time(12)), instant(future[4], time(12, 30)))],
        required_count=len(team) // 16 + 1,
    )


def _sunday(day, team, manager, serial, branch, position):
    # On a special Sunday service use employees with Monday off. Their
    # next normal service starts no earlier than 17:00 Tuesday.
    source = week_monday(day) + DAY * 13
    monday = source + DAY
    roster = team[4 + 8 * (1 - monday.toordinal() % 2)::16]
    code = f"R{serial:02d}-TIEC-TRUA-CN"
    shift = services.create_shift(
        manager, code=code, branch=branch, position=position,
        start_at=instant(source, time(12)), end_at=instant(source, time(16)), required_count=len(roster),
    )
    for i, person in enumerate(roster):
        if i % 2 == 0:
            rest = ProtectedRest(
                employee=person, source_day=source, rest_on=monday, kind=ProtectedRest.Kind.SUNDAY,
                start_at=instant(source, time(19)), end_at=instant(monday + DAY, time(9)),
                reference=f"Nghỉ bù tiệc · {person.code}", verified_by=manager,
            )
            rest.full_clean()
            rest.save()
        services.assign_employee(manager, shift.code, person.code)
    services.publish_shift(manager, shift.code)


def generate(scale, day, *, append=False, verify_original=None):
    """Called after database provenance and emptiness checks, under ScheduleGate."""
    branches = list(Branch.objects.order_by("code"))
    if not branches or any(b.federal_state not in STATES for b in branches):
        raise CommandError("Cần chi nhánh mẫu đã khai báo bang.")
    seats, weeks = SCALES[scale]
    start, end = week_monday(day) - weeks * WEEK, day + FUTURE * DAY
    skipped = []
    if append:
        from .restaurant_append import add_upcoming, append_catalog, original_rosters
        kinds, positions = append_catalog(branches)
        original, first_free_day = original_rosters()
    else:
        kinds, positions = _catalog()
    for serial, branch in enumerate(branches, 1):
        managers = _managers(branch)
        team, inactive = _team(branch, serial, seats, day, start, append=append)
        _profiles(team, inactive, managers, positions, kinds, start, end, day)
        _submissions(team, managers, kinds[1], day)
        _availability(team, start, end)
        dates = _dates(branch, start, end)
        shifts = _rota(branch, serial, team, managers, positions, dates, day)
        future = [d for d in dates if d > day]
        def find(d, station, service=0):
            code = positions[station].code
            return shifts[f"R{serial:02d}-{d:%Y%m%d}-{code}-{'T' if service else 'S'}"]

        outside = next(d for d in dates if d < day and d.toordinal() % 2)
        ExternalWork.objects.create(
            employee=team[0], start_at=instant(outside, time(10)), end_at=instant(outside, time(14)),
            federal_state=branch.federal_state, verified_by=managers[0], reference=f"Ca phụ · {team[0].code}",
        )
        _leave_and_claims(team, future, find, managers[0])
        _swaps(future[4:], find, managers[-1])
        _exceptions(future, find, managers[0], serial, team, branch, positions)
        _sunday(day, team, managers[-1], serial, branch, positions[0])
        if append:
            skipped.extend(add_upcoming(
                branch, original.get(branch.pk, []), managers, kinds,
                [d for d in future if d >= first_free_day], day, verify_original,
            ))
        send_availability_reminders(managers[0], branch.pk, week_monday(end) + WEEK)
    return skipped
