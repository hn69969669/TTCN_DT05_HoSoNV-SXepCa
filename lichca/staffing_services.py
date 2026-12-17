from collections import Counter, defaultdict
from datetime import UTC

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .access import operations_branches
from .legal_rules import work_intervals
from .models import Assignment, Shift, StaffingFloor
from .schedule_lock import lock_schedule


@transaction.atomic
def save_staffing_floor(actor, shift, minimum):
    lock_schedule()
    if not operations_branches(actor).filter(pk=shift.branch_id).exists():
        raise PermissionDenied
    if type(minimum) is not int or not 0 <= minimum <= 32767:
        raise ValidationError("Số người trực tối thiểu không hợp lệ.")
    key = {"branch_id": shift.branch_id, "position_id": shift.position_id}
    if minimum == 0:
        StaffingFloor.objects.filter(**key).delete()
    else:
        StaffingFloor.objects.update_or_create(**key, defaults={"minimum_on_duty": minimum})


def _staffing_gaps(start, end, duty, minimum):
    """Sweep half-open windows; an employee counts once even if data overlap."""
    changes = defaultdict(Counter, {start: Counter(), end: Counter()})
    for employee_id, work_start, work_end in duty:
        left, right = max(start, work_start), min(end, work_end)
        if left < right:
            changes[left][employee_id] += 1
            changes[right][employee_id] -= 1
    people = {}
    points = sorted(changes)
    gaps = []
    for point, following in zip(points, points[1:]):
        for employee_id, delta in changes[point].items():
            count = people.get(employee_id, 0) + delta
            if count > 0:
                people[employee_id] = count
            else:
                people.pop(employee_id, None)
        actual = len(people)
        if actual < minimum:
            if gaps and gaps[-1][1] == point and gaps[-1][2] == actual:
                point = gaps.pop()[0]
            gaps.append((point, following, actual))
    return gaps


def staffing_publication_issues(shift, prospective_assignments):
    """Caller holds ScheduleGate and has revalidated the prospective roster."""
    from .services import AssignmentIssue

    minimum = StaffingFloor.objects.filter(branch_id=shift.branch_id, position_id=shift.position_id).values_list(
        "minimum_on_duty", flat=True,
    ).first()
    if minimum is None:
        return ()
    cover = Assignment.objects.filter(
        state=Assignment.State.ACTIVE, removed_at__isnull=True, employee__active=True,
        shift__branch_id=shift.branch_id, shift__position_id=shift.position_id,
        shift__status__in=(Shift.Status.PUBLISHED, Shift.Status.OPEN),
        shift__start_at__lt=shift.end_at, shift__end_at__gt=shift.start_at,
    ).exclude(shift_id=shift.pk).select_related("shift").prefetch_related("shift__breaks")
    own_intervals = work_intervals(shift)
    duty = [(row.employee_id, start, end) for row in prospective_assignments for start, end in own_intervals]
    duty.extend((row.employee_id, start, end) for row in cover for start, end in work_intervals(row.shift))
    gaps = _staffing_gaps(shift.start_at.astimezone(UTC), shift.end_at.astimezone(UTC), duty, minimum)
    berlin = timezone.get_default_timezone()

    def local_label(instant):
        return instant.astimezone(berlin).strftime("%d/%m %H:%M UTC%z")

    issues = [AssignmentIssue(
        "STAFFING_COVERAGE_GAP",
        f"{shift.position.name}: {local_label(start)} đến {local_label(end)} chỉ có {actual}/{minimum} người trực theo lịch. "
        "Hãy bố trí ca trực thay cùng vị trí trước khi công bố.",
        field="required_count", actual=str(actual),
    ) for start, end, actual in gaps[:5]]
    if len(gaps) > 5:
        issues.append(AssignmentIssue("STAFFING_COVERAGE_GAP", f"Còn {len(gaps) - 5} khoảng thiếu người."))
    return tuple(issues)
