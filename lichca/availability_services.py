from datetime import date, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .access import is_admin, managed_profiles
from .models import Branch, Employee, EmployeeAvailability, EmployeeNotification


SLOT_CHOICES = EmployeeAvailability.Slot.choices


def week_monday(day_obj):
    return day_obj - timedelta(days=day_obj.weekday())


def slot_for_local_dt(local_dt):
    hour = local_dt.hour
    if 5 <= hour < 12:
        return EmployeeAvailability.Slot.MORNING
    if 12 <= hour < 17:
        return EmployeeAvailability.Slot.AFTERNOON
    return EmployeeAvailability.Slot.EVENING


def _own_active_employee(user):
    employee = Employee.objects.filter(user=user, active=True).first()
    if employee is None:
        raise PermissionDenied("Tài khoản chưa gắn hồ sơ nhân viên đang hoạt động.")
    return employee


@transaction.atomic
def save_weekly_availability(actor, week_start, busy_pairs):
    """Nhân viên lưu lịch báo bận (Ngày x Buổi) cho một tuần; buổi không tích bận là có thể xếp ca."""
    employee = _own_active_employee(actor)
    ws = week_monday(week_start)
    valid_days = {ws + timedelta(days=i) for i in range(7)}
    valid_slots = set(EmployeeAvailability.Slot.values)
    clean_busy = set()
    for d, s in busy_pairs:
        if d in valid_days and s in valid_slots:
            clean_busy.add((d, s))

    for day_obj in sorted(valid_days):
        for slot in EmployeeAvailability.Slot.values:
            EmployeeAvailability.objects.update_or_create(
                employee=employee,
                work_date=day_obj,
                slot=slot,
                defaults={
                    "week_start": ws,
                    "available": (day_obj, slot) not in clean_busy,
                    "source": EmployeeAvailability.Source.SELF,
                },
            )
    EmployeeNotification.objects.filter(
        employee=employee, kind="AVAILABILITY_REMINDER", week_start=ws, is_read=False,
    ).update(is_read=True)
    return employee


@transaction.atomic
def copy_previous_week_availability(actor, employee_id, target_week_start):
    """Sao chép lịch rảnh từ tuần trước sang tuần mục tiêu cho một nhân viên."""
    ws = week_monday(target_week_start)
    prev_ws = ws - timedelta(days=7)
    emp = Employee.objects.filter(pk=employee_id, active=True).first()
    if emp is None:
        raise ValidationError("Không tìm thấy nhân viên đang hoạt động.")
    is_owner = emp.user_id == actor.pk
    is_mgr = is_admin(actor) or managed_profiles(actor).filter(pk=emp.pk).exists()
    if not (is_owner or is_mgr):
        raise PermissionDenied("Không có quyền sao chép lịch của nhân viên này.")

    prev_rows = list(EmployeeAvailability.objects.filter(employee=emp, week_start=prev_ws))
    if not prev_rows:
        raise ValidationError(f"Tuần trước ({prev_ws:%d/%m/%Y}) chưa có lịch đăng ký để dùng lại.")

    for row in prev_rows:
        new_date = row.work_date + timedelta(days=7)
        EmployeeAvailability.objects.update_or_create(
            employee=emp,
            work_date=new_date,
            slot=row.slot,
            defaults={
                "week_start": ws,
                "available": row.available,
                "source": EmployeeAvailability.Source.COPIED,
            },
        )
    EmployeeNotification.objects.filter(
        employee=emp, kind="AVAILABILITY_REMINDER", week_start=ws, is_read=False,
    ).update(is_read=True)
    return len(prev_rows)


@transaction.atomic
def copy_branch_previous_week_availability(actor, branch_id, target_week_start):
    """Quản lý dùng lại lịch tuần vừa rồi cho các nhân viên chưa đăng ký tuần mới trong chi nhánh."""
    ws = week_monday(target_week_start)
    prev_ws = ws - timedelta(days=7)
    if not (is_admin(actor) or managed_profiles(actor).filter(home_branch_id=branch_id).exists()):
        if not Branch.objects.filter(pk=branch_id).exists():
            raise ValidationError("Chi nhánh không tồn tại.")
        raise PermissionDenied("Không có quyền thao tác chi nhánh này.")
    employees = Employee.objects.filter(home_branch_id=branch_id, active=True)
    copied_employees = 0
    for emp in employees:
        if EmployeeAvailability.objects.filter(employee=emp, week_start=ws).exists():
            continue
        prev_rows = list(EmployeeAvailability.objects.filter(employee=emp, week_start=prev_ws))
        if not prev_rows:
            continue
        for row in prev_rows:
            EmployeeAvailability.objects.update_or_create(
                employee=emp,
                work_date=row.work_date + timedelta(days=7),
                slot=row.slot,
                defaults={
                    "week_start": ws,
                    "available": row.available,
                    "source": EmployeeAvailability.Source.COPIED,
                },
            )
        EmployeeNotification.objects.filter(
            employee=emp, kind="AVAILABILITY_REMINDER", week_start=ws, is_read=False,
        ).update(is_read=True)
        copied_employees += 1
    return copied_employees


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
