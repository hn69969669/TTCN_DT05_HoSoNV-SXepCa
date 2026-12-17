"""Employee-owned notices linked to material roster events."""
from datetime import timedelta

from django.db import transaction
from django.db.models import Exists, F, OuterRef, Q
from django.utils import timezone

from .access import managed_branches
from .models import Assignment, EmployeeNotification, Shift, ShiftEvent


FOLLOW_UP_HOURS = 24


_MESSAGES = {
    ShiftEvent.Kind.BLOCKED: "Phân công bị mất điều kiện tại thời điểm thông báo. Xem lịch mới nhất và liên hệ quản lý.",
    ShiftEvent.Kind.REMOVED: "Bạn đã được gỡ khỏi ca. Xem lại lịch của mình.",
    ShiftEvent.Kind.CANCELLED: "Ca của bạn đã bị hủy. Xem lại lịch của mình.",
    ShiftEvent.Kind.ASSIGNED: "Bạn đã được xếp vào ca vừa công bố lại. Mở lịch để kiểm tra giờ và chi nhánh.",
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


def managed_unread_shift_changes(actor, *, now=None, branch_id=None):
    """Read-only follow-up queue, not a substitute for checking staffing readiness."""
    now = timezone.now() if now is None else now
    branches = managed_branches(actor)
    if branch_id is not None:
        branches = branches.filter(pk=branch_id)
    newer_notice = EmployeeNotification.objects.filter(
        employee_id=OuterRef("employee_id"),
        kind=EmployeeNotification.SHIFT_CHANGE,
        shift_event__shift_id=OuterRef("shift_event__shift_id"),
        shift_event__kind=OuterRef("shift_event__kind"),
        shift_event_id__gt=OuterRef("shift_event_id"),
    )
    current_again = Assignment.objects.filter(
        shift_id=OuterRef("shift_event__shift_id"), employee_id=OuterRef("employee_id"),
        removed_at__isnull=True, state__in=(Assignment.State.ACTIVE, Assignment.State.ACTION_REQUIRED),
    )
    newer_block_state = ShiftEvent.objects.filter(
        assignment_id=OuterRef("shift_event__assignment_id"), pk__gt=OuterRef("shift_event_id"),
        kind__in=(ShiftEvent.Kind.BLOCKED, ShiftEvent.Kind.RESTORED, ShiftEvent.Kind.REMOVED),
    )
    still_owns_assignment = Q(
        shift_event__assignment__shift_id=F("shift_event__shift_id"),
        shift_event__assignment__employee_id=F("employee_id"),
        shift_event__assignment__removed_at__isnull=True,
    )
    open_or_published = Q(shift_event__shift__status__in=(Shift.Status.PUBLISHED, Shift.Status.OPEN))
    replacement = still_owns_assignment & Q(
        shift_event__kind=ShiftEvent.Kind.ASSIGNED, shift_event__shift__status=Shift.Status.PUBLISHED,
        shift_event__assignment__state=Assignment.State.ACTIVE,
    )
    blocked = still_owns_assignment & open_or_published & Q(
        shift_event__kind=ShiftEvent.Kind.BLOCKED, shift_event__assignment__state=Assignment.State.ACTION_REQUIRED,
        has_newer_block_state=False,
    )
    removed = open_or_published & Q(shift_event__kind=ShiftEvent.Kind.REMOVED, is_assigned_again=False)
    cancelled = Q(shift_event__kind=ShiftEvent.Kind.CANCELLED, shift_event__shift__status=Shift.Status.CANCELLED)
    return (
        EmployeeNotification.objects.filter(
            kind=EmployeeNotification.SHIFT_CHANGE, is_read=False,
            shift_event__shift__branch__in=branches, shift_event__shift__start_at__gt=now,
            shift_event__shift__start_at__lte=now + timedelta(hours=FOLLOW_UP_HOURS),
        ).alias(
            has_newer_notice=Exists(newer_notice), is_assigned_again=Exists(current_again),
            has_newer_block_state=Exists(newer_block_state),
        ).filter(
            replacement | blocked | removed | cancelled, has_newer_notice=False,
        ).select_related(
            "employee__user", "shift_event__shift__branch", "shift_event__shift__position",
        ).order_by("shift_event__shift__start_at", "shift_event__shift__code", "employee__code", "pk")
    )
