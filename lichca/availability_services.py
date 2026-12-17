from datetime import UTC, datetime, time, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .access import is_admin, managed_profiles
from .models import Branch, Employee, EmployeeAvailability, EmployeeNotification
from .schedule_lock import lock_schedule


SLOT_CHOICES = EmployeeAvailability.Slot.choices
SLOT_BOUNDARIES = (
    (time(0), EmployeeAvailability.Slot.EVENING),
    (time(5), EmployeeAvailability.Slot.MORNING),
    (time(12), EmployeeAvailability.Slot.AFTERNOON),
    (time(17), EmployeeAvailability.Slot.EVENING),
)


def week_monday(day_obj):
    return day_obj - timedelta(days=day_obj.weekday())


def slots_for_work_intervals(intervals):
    """Find every Berlin calendar cell touched by half-open work intervals."""
    zone = timezone.get_default_timezone()
    slots = {}
    for start, end in intervals:
        start, end = start.astimezone(UTC), end.astimezone(UTC)
        day = start.astimezone(zone).date()
        last_day = end.astimezone(zone).date()
        while day <= last_day and start < end:
            boundaries = [datetime.combine(day, boundary, zone).astimezone(UTC) for boundary, _ in SLOT_BOUNDARIES]
            tomorrow = day + timedelta(days=1)
            boundaries.append(datetime.combine(tomorrow, time.min, zone).astimezone(UTC))
            # Compare instants, not wall-clock datetime values, on 23/25-hour DST days.
            for i, (_, slot) in enumerate(SLOT_BOUNDARIES):
                if start < boundaries[i + 1] and boundaries[i] < end:
                    slots[(day, slot)] = None
            day = tomorrow
    return tuple(slots)


def availability_conflicts(required_slots, available_by_slot, *, has_history):
    """Return unconfirmed weeks and the busy slots for one employee."""
    if not has_history:
        return (), ()  # Preserve the policy for employees who have never registered.
    missing_weeks = tuple(sorted({week_monday(day) for day, slot in required_slots
                                  if (day, slot) not in available_by_slot}))
    busy = tuple((day, slot) for day, slot in required_slots if available_by_slot.get((day, slot)) is False)
    return missing_weeks, busy


def _recheck_changed_availability(actor, employee_ids):
    if employee_ids:
        from .services import _refresh_published_assignments

        _refresh_published_assignments(employee_ids=employee_ids, actor=actor)


def _mark_reminders_read(employee, week_start):
    EmployeeNotification.objects.filter(
        employee=employee, kind="AVAILABILITY_REMINDER", week_start=week_start, is_read=False,
    ).update(is_read=True)


def _write_slots(employee, week_start, cells, source):
    """Caller holds ScheduleGate. Return whether any eligibility input changed."""
    existing = {(row.work_date, row.slot): row for row in
                EmployeeAvailability.objects.filter(employee=employee, week_start=week_start)}
    changed = False
    for (day, slot), available in cells.items():
        previous = existing.get((day, slot))
        if previous is None:
            EmployeeAvailability.objects.create(
                employee=employee, week_start=week_start, work_date=day, slot=slot,
                available=available, source=source,
            )
            changed = True
        elif previous.available != available or previous.source != source:
            changed |= previous.available != available
            previous.available = available
            previous.source = source
            previous.save(update_fields=["available", "source", "updated_at"])
    _mark_reminders_read(employee, week_start)
    return changed


def _previous_week_slots(employee, week_start):
    return {(day + timedelta(days=7), slot): available for day, slot, available in
            EmployeeAvailability.objects.filter(employee=employee, week_start=week_start - timedelta(days=7))
            .values_list("work_date", "slot", "available")}


def _own_active_employee(user):
    employee = Employee.objects.filter(user=user, active=True).first()
    if employee is None:
        raise PermissionDenied("Tài khoản chưa gắn hồ sơ nhân viên đang hoạt động.")
    return employee


@transaction.atomic
def save_weekly_availability(actor, week_start, busy_pairs):
    """Nhân viên lưu lịch báo bận (Ngày x Buổi) cho một tuần; buổi không tích bận là có thể xếp ca."""
    lock_schedule()
    employee = _own_active_employee(actor)
    ws = week_monday(week_start)
    valid_days = {ws + timedelta(days=i) for i in range(7)}
    valid_slots = set(EmployeeAvailability.Slot.values)
    clean_busy = set()
    for d, s in busy_pairs:
        if d in valid_days and s in valid_slots:
            clean_busy.add((d, s))

    cells = {(day, slot): (day, slot) not in clean_busy
             for day in sorted(valid_days) for slot in EmployeeAvailability.Slot.values}
    if _write_slots(employee, ws, cells, EmployeeAvailability.Source.SELF):
        _recheck_changed_availability(actor, [employee.pk])
    return employee


@transaction.atomic
def copy_previous_week_availability(actor, employee_id, target_week_start):
    """Sao chép lịch rảnh từ tuần trước sang tuần mục tiêu cho một nhân viên."""
    lock_schedule()
    ws = week_monday(target_week_start)
    prev_ws = ws - timedelta(days=7)
    emp = Employee.objects.filter(pk=employee_id, active=True).first()
    if emp is None:
        raise ValidationError("Không tìm thấy nhân viên đang hoạt động.")
    is_owner = emp.user_id == actor.pk
    is_mgr = is_admin(actor) or managed_profiles(actor).filter(pk=emp.pk).exists()
    if not (is_owner or is_mgr):
        raise PermissionDenied("Không có quyền sao chép lịch của nhân viên này.")

    if not is_owner and EmployeeAvailability.objects.filter(
        employee=emp, week_start=ws, source=EmployeeAvailability.Source.SELF,
    ).exists():
        raise ValidationError("Nhân viên đã tự đăng ký tuần này. Không thể ghi đè bằng lịch tuần trước.")
    cells = _previous_week_slots(emp, ws)
    if not cells:
        raise ValidationError(f"Tuần trước ({prev_ws:%d/%m/%Y}) chưa có lịch đăng ký để dùng lại.")
    if _write_slots(emp, ws, cells, EmployeeAvailability.Source.COPIED):
        _recheck_changed_availability(actor, [emp.pk])
    return len(cells)


@transaction.atomic
def copy_branch_previous_week_availability(actor, branch_id, target_week_start):
    """Quản lý dùng lại lịch tuần vừa rồi cho các nhân viên chưa đăng ký tuần mới trong chi nhánh."""
    lock_schedule()
    ws = week_monday(target_week_start)
    if not (is_admin(actor) or managed_profiles(actor).filter(home_branch_id=branch_id).exists()):
        if not Branch.objects.filter(pk=branch_id).exists():
            raise ValidationError("Chi nhánh không tồn tại.")
        raise PermissionDenied("Không có quyền thao tác chi nhánh này.")
    employees = Employee.objects.filter(home_branch_id=branch_id, active=True)
    copied_ids = []
    for emp in employees:
        if EmployeeAvailability.objects.filter(employee=emp, week_start=ws).exists():
            continue
        cells = _previous_week_slots(emp, ws)
        if not cells:
            continue
        _write_slots(emp, ws, cells, EmployeeAvailability.Source.COPIED)
        copied_ids.append(emp.pk)
    _recheck_changed_availability(actor, copied_ids)
    return len(copied_ids)


@transaction.atomic
def send_availability_reminders(actor, branch_id, target_week_start):
    """Gửi thông báo tới tài khoản nhân viên chưa đăng ký lịch rảnh tuần."""
    ws = week_monday(target_week_start)
    if not (is_admin(actor) or managed_profiles(actor).filter(home_branch_id=branch_id).exists()):
        raise PermissionDenied("Không có quyền gửi thông báo cho chi nhánh này.")
    employees = Employee.objects.filter(home_branch_id=branch_id, active=True, user__isnull=False, user__is_active=True)
    sent = 0
    for emp in employees:
        if EmployeeAvailability.objects.filter(employee=emp, week_start=ws).exists():
            continue
        already = EmployeeNotification.objects.filter(
            employee=emp, kind="AVAILABILITY_REMINDER", week_start=ws, is_read=False,
        ).exists()
        if not already:
            EmployeeNotification.objects.create(
                employee=emp,
                kind="AVAILABILITY_REMINDER",
                week_start=ws,
                message=f"Vui lòng cập nhật lịch báo bận (nếu có) cho tuần {ws:%d/%m/%Y} – {(ws + timedelta(days=6)):%d/%m/%Y}.",
            )
            sent += 1
    return sent
