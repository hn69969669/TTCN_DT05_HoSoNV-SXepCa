from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Prefetch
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


VISIBLE_SHIFT_STATES = (Shift.Status.PUBLISHED, Shift.Status.OPEN)


def _staffing_gaps(start, end, duty, minimum, *, planned_windows=None):
    """Find gaps during planned windows; overlapping records never double-count a worker."""
    changes = defaultdict(Counter, {start: Counter(), end: Counter()})
    scheduled_changes = defaultdict(int)
    for window_start, window_end in ([(start, end)] if planned_windows is None else planned_windows):
        left, right = max(start, window_start), min(end, window_end)
        if left < right:
            scheduled_changes[left] += 1
            scheduled_changes[right] -= 1
    for employee_id, work_start, work_end in duty:
        left, right = max(start, work_start), min(end, work_end)
        if left < right:
            changes[left][employee_id] += 1
            changes[right][employee_id] -= 1
    people = {}
    points = sorted(changes.keys() | scheduled_changes.keys())
    gaps = []
    scheduled = 0
    for point, following in zip(points, points[1:]):
        scheduled += scheduled_changes.get(point, 0)
        for employee_id, delta in changes.get(point, {}).items():
            count = people.get(employee_id, 0) + delta
            if count > 0:
                people[employee_id] = count
            else:
                people.pop(employee_id, None)
        actual = len(people)
        if scheduled and actual < minimum:
            if gaps and gaps[-1][1] == point and gaps[-1][2] == actual:
                point = gaps.pop()[0]
            gaps.append((point, following, actual))
    return gaps


@dataclass(frozen=True)
class CoverageGap:
    position: str
    start_at: datetime
    end_at: datetime
    on_duty: int
    minimum: int

    @property
    def missing(self):
        return self.minimum - self.on_duty


@dataclass(frozen=True)
class CoverageReport:
    configured_positions: int
    scheduled_positions: int
    gaps: tuple[CoverageGap, ...]


def _on_duty_assignments():
    return Assignment.objects.filter(
        state=Assignment.State.ACTIVE, removed_at__isnull=True, employee__active=True,
        shift__status__in=VISIBLE_SHIFT_STATES,
    )


def planned_coverage_report(actor, branch_id, start_at, end_at):
    """Read-only projection from recorded assignments within a bounded Berlin date range."""
    if not operations_branches(actor).filter(pk=branch_id).exists():
        raise PermissionDenied
    if not timezone.is_aware(start_at) or not timezone.is_aware(end_at):
        raise ValidationError("Khoảng xem cần có múi giờ.")
    start, end = start_at.astimezone(UTC), end_at.astimezone(UTC)
    if not timedelta() < end - start <= timedelta(days=14, hours=1):
        raise ValidationError("Khoảng xem độ phủ không hợp lệ.")
    floors = {row.position_id: row for row in
              StaffingFloor.objects.filter(branch_id=branch_id).select_related("position")}
    if not floors:
        return CoverageReport(0, 0, ())
    shifts = Shift.objects.filter(
        branch_id=branch_id, position_id__in=floors, status__in=VISIBLE_SHIFT_STATES,
        start_at__lt=end, end_at__gt=start,
    ).prefetch_related(
        "breaks",
        Prefetch("assignment_set", queryset=_on_duty_assignments().only("shift_id", "employee_id"), to_attr="coverage_assignments"),
    )
    windows_by_position = defaultdict(list)
    duty_by_position = defaultdict(list)
    for shift in shifts:
        windows_by_position[shift.position_id].append((shift.start_at.astimezone(UTC), shift.end_at.astimezone(UTC)))
        intervals = work_intervals(shift)
        duty_by_position[shift.position_id].extend(
            (assignment.employee_id, left, right)
            for assignment in shift.coverage_assignments for left, right in intervals
        )
    gaps = []
    for position_id, windows in windows_by_position.items():
        floor = floors[position_id]
        gaps.extend(
            CoverageGap(floor.position.name, left, right, actual, floor.minimum_on_duty)
            for left, right, actual in _staffing_gaps(
                start, end, duty_by_position[position_id], floor.minimum_on_duty, planned_windows=windows,
            )
        )
    return CoverageReport(
        len(floors), len(windows_by_position),
        tuple(sorted(gaps, key=lambda gap: (gap.start_at, gap.position, gap.end_at))),
    )


def staffing_publication_issues(shift, prospective_assignments):
    """Caller holds ScheduleGate and has revalidated the prospective roster."""
    from .services import AssignmentIssue

    minimum = StaffingFloor.objects.filter(branch_id=shift.branch_id, position_id=shift.position_id).values_list(
        "minimum_on_duty", flat=True,
    ).first()
    if minimum is None:
        return ()
    cover = _on_duty_assignments().filter(
        shift__branch_id=shift.branch_id, shift__position_id=shift.position_id,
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
