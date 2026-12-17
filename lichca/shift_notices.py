"""Employee-owned notices linked to material roster events."""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import EmployeeNotification, ShiftEvent


_MESSAGES = {
    ShiftEvent.Kind.BLOCKED: "Phân công bị mất điều kiện tại thời điểm thông báo. Xem lịch mới nhất và liên hệ quản lý.",
    ShiftEvent.Kind.REMOVED: "Bạn đã được gỡ khỏi ca. Xem lại lịch của mình.",
    ShiftEvent.Kind.CANCELLED: "Ca của bạn đã bị hủy. Xem lại lịch của mình.",
}


@transaction.atomic
def record_shift_change(event, employee_ids):
    """Called by the event writer inside its scheduling transaction, never from GET."""
    message = _MESSAGES.get(event.kind)
    if message is None or event.shift.start_at <= event.occurred_at:
        return
    day = timezone.localdate(event.shift.start_at, timezone.get_default_timezone())
    week_start = day - timedelta(days=day.weekday())
    for employee_id in sorted(set(employee_ids)):
        EmployeeNotification.objects.get_or_create(
            employee_id=employee_id, shift_event=event,
            defaults={
                "kind": EmployeeNotification.SHIFT_CHANGE,
                "week_start": week_start,
                "message": message,
            },
        )


def shift_change_notices(employee):
    return (
        EmployeeNotification.objects.filter(
            employee=employee, kind=EmployeeNotification.SHIFT_CHANGE, shift_event__isnull=False,
        ).select_related("shift_event__shift__branch").order_by("-created_at", "-pk")
    )


def shift_receipts(shift):
    """Read only from the manager-scoped shift detail."""
    return (
        EmployeeNotification.objects.filter(kind=EmployeeNotification.SHIFT_CHANGE, shift_event__shift=shift)
        .select_related("employee", "shift_event").order_by("-created_at", "-pk")
    )
