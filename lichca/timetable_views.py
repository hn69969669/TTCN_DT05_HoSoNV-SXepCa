from datetime import date, datetime, time, timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .access import is_admin, managed_branches
from .models import Assignment, Branch, Employee, Position, Shift


SLOT_DEFS = (
    ("MORNING", "Sáng", "05–12h"),
    ("AFTERNOON", "Chiều", "12–17h"),
    ("EVENING", "Tối", "17–05h"),
)
DAY_NAMES = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")


def _slot_for_hour(hour):
    if 5 <= hour < 12:
        return "MORNING"
    if 12 <= hour < 17:
        return "AFTERNOON"
    return "EVENING"


def _parse_week_start(raw):
    if raw:
        try:
            picked = date.fromisoformat(raw.strip())
            return picked - timedelta(days=picked.weekday())
        except ValueError:
            pass
    today = timezone.localdate()
    return today - timedelta(days=today.weekday())


def _visible_branches_for_timetable(user):
    if is_admin(user):
        return Branch.objects.order_by("code")
    mgr_branches = managed_branches(user)
    if mgr_branches.exists():
        return mgr_branches.order_by("code")
    return Branch.objects.filter(
        Q(employee__user=user, employee__active=True)
        | Q(employeebranch__employee__user=user, employeebranch__employee__active=True)
    ).distinct().order_by("code")


@never_cache
@login_required
@require_safe
def timetable_view(request):
    branches = list(_visible_branches_for_timetable(request.user))
    selected_branch = None
    raw_branch = (request.GET.get("chi_nhanh") or "").strip()
    if raw_branch.isdecimal():
        selected_branch = next((b for b in branches if b.pk == int(raw_branch)), None)
    if selected_branch is None and branches:
        selected_branch = branches[0]

    week_start = _parse_week_start(request.GET.get("tuan"))
    positions = list(Position.objects.order_by("code"))
    selected_position = None
    raw_pos = (request.GET.get("vi_tri") or "").strip()
    if raw_pos.isdecimal():
        selected_position = next((p for p in positions if p.pk == int(raw_pos)), None)

    today = timezone.localdate()
    week_days = [week_start + timedelta(days=i) for i in range(7)]
    day_headers = [
        {"date": d, "short": DAY_NAMES[d.weekday()], "is_today": d == today}
        for d in week_days
    ]
    prev_week = (week_start - timedelta(days=7)).isoformat()
    next_week = (week_start + timedelta(days=7)).isoformat()
    current_week = (timezone.localdate() - timedelta(days=timezone.localdate().weekday())).isoformat()

    can_see_drafts = is_admin(request.user) or managed_branches(request.user).exists()
    my_employee_ids = set(Employee.objects.filter(user=request.user).values_list("pk", flat=True))

    zone = timezone.get_default_timezone()
    start_dt = timezone.make_aware(datetime.combine(week_start, time.min), zone)
    end_dt = timezone.make_aware(datetime.combine(week_start + timedelta(days=7), time.min), zone)

    grid = {slot_key: {day: [] for day in week_days} for slot_key, _, _ in SLOT_DEFS}
    if selected_branch is not None:
        statuses = [Shift.Status.PUBLISHED, Shift.Status.OPEN]
        if can_see_drafts:
            statuses.append(Shift.Status.DRAFT)
        shifts = (
            Shift.objects.filter(
                branch=selected_branch,
                status__in=statuses,
                start_at__gte=start_dt,
                start_at__lt=end_dt,
            )
            .select_related("position", "branch")
            .order_by("start_at", "code")
        )
        if selected_position is not None:
            shifts = shifts.filter(position=selected_position)
        assignments_by_shift = {}
        for row in (
            Assignment.objects.filter(
                shift__in=shifts,
                state__in=[Assignment.State.ACTIVE, Assignment.State.PENDING],
            )
            .select_related("employee")
            .order_by("employee__code")
        ):
            assignments_by_shift.setdefault(row.shift_id, []).append(row)

        for shift in shifts:
            local_start = timezone.localtime(shift.start_at, zone)
            local_end = timezone.localtime(shift.end_at, zone)
            day = local_start.date()
            if day not in grid["MORNING"]:
                continue
            slot_key = _slot_for_hour(local_start.hour)
            roster = assignments_by_shift.get(shift.pk, [])
            includes_me = any(r.employee_id in my_employee_ids for r in roster)
            grid[slot_key][day].append({
                "shift": shift,
                "start_str": local_start.strftime("%H:%M"),
                "end_str": local_end.strftime("%H:%M"),
                "roster": roster,
                "includes_me": includes_me,
                "can_open_detail": can_see_drafts,
            })

    rows = [
        {
            "key": key,
            "label": label,
            "hint": hint,
            "cells": [{"day": day, "items": grid[key][day]} for day in week_days],
        }
        for key, label, hint in SLOT_DEFS
    ]

    return render(request, "lichca/timetable.html", {
        "branches": branches,
        "selected_branch": selected_branch,
        "positions": positions,
        "selected_position": selected_position,
        "week_start": week_start,
        "week_end": week_days[-1],
        "week_days": week_days,
        "day_headers": day_headers,
        "prev_week": prev_week,
        "next_week": next_week,
        "current_week": current_week,
        "rows": rows,
        "can_see_drafts": can_see_drafts,
    })
