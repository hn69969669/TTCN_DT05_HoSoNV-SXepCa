from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .access import is_admin, managed_branches
from .availability_services import (
    SLOT_CHOICES,
    copy_branch_previous_week_availability,
    copy_previous_week_availability,
    save_weekly_availability,
    send_availability_reminders,
    week_monday,
)
from .models import Branch, Employee, EmployeeAvailability, EmployeeNotification


DAY_NAMES = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")


def _parse_week(raw, default_offset_days=7):
    if raw:
        try:
            return week_monday(date.fromisoformat(raw.strip()))
        except ValueError:
            pass
    return week_monday(timezone.localdate() + timedelta(days=default_offset_days))


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def my_availability(request):
    employee = Employee.objects.filter(user=request.user, active=True).first()
    if employee is None:
        raise PermissionDenied("Tài khoản chưa gắn hồ sơ nhân viên đang hoạt động.")

    ws = _parse_week(request.POST.get("tuan") if request.method == "POST" else request.GET.get("tuan"), default_offset_days=7)
    week_days = [ws + timedelta(days=i) for i in range(7)]

    if request.method == "POST":
        selected = set()
        for val in request.POST.getlist("slots"):
            if "|" not in val:
                continue
            d_str, slot = val.split("|", 1)
            try:
                selected.add((date.fromisoformat(d_str), slot))
            except ValueError:
                continue
        save_weekly_availability(request.user, ws, selected)
        messages.success(request, f"Đã lưu lịch báo bận tuần {ws:%d/%m} – {(ws + timedelta(days=6)):%d/%m/%Y}.")
        return redirect(f"{request.path}?tuan={ws.isoformat()}")

    existing = {
        (row.work_date, row.slot): row
        for row in EmployeeAvailability.objects.filter(employee=employee, week_start=ws)
    }
    has_registered = bool(existing)
    rows = []
    for slot_key, slot_label in SLOT_CHOICES:
        cells = []
        for d in week_days:
            rec = existing.get((d, slot_key))
            checked = (not rec.available) if rec is not None else False
            cells.append({"date": d, "value": f"{d.isoformat()}|{slot_key}", "checked": checked})
        rows.append({"key": slot_key, "label": slot_label, "cells": cells})

    notifications = list(
        EmployeeNotification.objects.filter(employee=employee, kind="AVAILABILITY_REMINDER", is_read=False).order_by("-created_at")[:5]
    )
    return render(request, "lichca/availability.html", {
        "employee": employee,
        "week_start": ws,
        "week_end": week_days[-1],
        "prev_week": (ws - timedelta(days=7)).isoformat(),
        "next_week": (ws + timedelta(days=7)).isoformat(),
        "day_headers": [{"date": d, "short": DAY_NAMES[d.weekday()]} for d in week_days],
        "rows": rows,
        "has_registered": has_registered,
        "notifications": notifications,
    })


@login_required
@require_POST
def copy_my_availability(request):
    employee = Employee.objects.filter(user=request.user, active=True).first()
    if employee is None:
        raise PermissionDenied
    ws = _parse_week(request.POST.get("tuan"), default_offset_days=7)
    try:
        copy_previous_week_availability(request.user, employee.pk, ws)
    except ValidationError as error:
        messages.error(request, "; ".join(error.messages))
    else:
        messages.success(request, "Đã dùng lại lịch báo bận từ tuần trước.")
    return redirect(f"/lich-ranh/?tuan={ws.isoformat()}")


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def manage_availability(request):
    branches = list((Branch.objects.all() if is_admin(request.user) else managed_branches(request.user)).order_by("code"))
    if not branches:
        raise PermissionDenied("Chỉ Quản lý hoặc Admin mới được xem lịch đăng ký của nhân viên.")

    raw_branch = (request.POST.get("chi_nhanh") if request.method == "POST" else request.GET.get("chi_nhanh")) or ""
    selected_branch = next((b for b in branches if str(b.pk) == raw_branch.strip()), branches[0])
    ws = _parse_week(request.POST.get("tuan") if request.method == "POST" else request.GET.get("tuan"), default_offset_days=7)

    if request.method == "POST":
        action = request.POST.get("action", "")
        try:
            if action == "copy_branch":
                count = copy_branch_previous_week_availability(request.user, selected_branch.pk, ws)
                messages.success(request, f"Đã dùng lại lịch báo bận tuần trước cho {count} nhân viên chưa chốt.")
            elif action == "copy_employee":
                emp_id = int(request.POST.get("employee_id", "0"))
                copy_previous_week_availability(request.user, emp_id, ws)
                messages.success(request, "Đã sao chép lịch báo bận tuần trước cho nhân viên.")
            elif action == "remind":
                sent = send_availability_reminders(request.user, selected_branch.pk, ws)
                messages.success(request, f"Đã gửi thông báo nhắc báo bận tới {sent} nhân viên.")
        except (ValidationError, ValueError) as error:
            msg = "; ".join(error.messages) if isinstance(error, ValidationError) else "Dữ liệu không hợp lệ."
            messages.error(request, msg)
        return redirect(f"/quan-ly/lich-ranh/?tuan={ws.isoformat()}&chi_nhanh={selected_branch.pk}")

    employees = list(
        Employee.objects.filter(home_branch=selected_branch, active=True)
        .prefetch_related("employee_positions__position")
        .order_by("code")
    )
    avail_rows = EmployeeAvailability.objects.filter(employee__in=employees, week_start=ws)
    by_emp = {}
    for row in avail_rows:
        info = by_emp.setdefault(row.employee_id, {"busy": 0, "source": row.get_source_display()})
        if not row.available:
            info["busy"] += 1

    emp_status = []
    for emp in employees:
        info = by_emp.get(emp.pk)
        pos_names = [ep.position.name for ep in emp.employee_positions.all()]
        emp_status.append({
            "employee": emp,
            "positions": pos_names,
            "registered": info is not None,
            "busy_slots": info["busy"] if info else 0,
            "source": info["source"] if info else "Chưa báo bận / xác nhận",
        })

    return render(request, "lichca/manage_availability.html", {
        "branches": branches,
        "selected_branch": selected_branch,
        "week_start": ws,
        "week_end": ws + timedelta(days=6),
        "prev_week": (ws - timedelta(days=7)).isoformat(),
        "next_week": (ws + timedelta(days=7)).isoformat(),
        "emp_status": emp_status,
    })
