from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

from django.core.exceptions import PermissionDenied, ValidationError
from django.core import signing
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from .access import (
    employees_at, hr_branches, hr_profiles, is_technical_superuser, managed_branches, managed_profiles,
    managed_shifts, require_independent_reviewer,
)
from .availability_services import availability_conflicts, slots_for_work_intervals
from .legal_rules import (
    IFSG_INITIAL, IFSG_TYPES, calendar_months_after, evidence_expiry, pause_problems,
    sundays_in_employment_year, work_intervals,
)
from .models import (
    DRAFT_SCHEDULE_FIELDS, EMPLOYEE_PROFILE_FIELDS, EVIDENCE_DETAILS_FIELDS,
    Assignment, Branch, Employee, EmployeeAvailability, EmployeePosition, Evidence, ManagerBranch, PositionRequirement, Shift, ShiftEvent, SundayBaseline, SwapRequest,
)
from .schedule_lock import lock_schedule
from .shift_notices import record_shift_change
from .state_tokens import (
    EMPLOYEE_STATE_SALT, EVIDENCE_STATE_SALT, SHIFT_ADJUSTMENT_SALT, SHIFT_CREATE_SALT, SHIFT_STATE_SALT, SUNDAY_STATE_SALT,
    SHIFT_DELETE_SALT, shift_delete_state,
    employee_state, evidence_state, shift_adjustment_state, shift_state, sunday_state,
)


DEMO_MAX_WORK_MINUTES = 480
DEMO_MIN_REST_MINUTES = 660
EXPIRING_SOON_DAYS = 30
MINUTE = timedelta(minutes=1)
DAY = timedelta(days=1)
_UNSET = object()


@dataclass(frozen=True)
class AssignmentIssue:
    code: str
    message: str
    employee: str | None = None
    field: str | None = None
    actual: str | None = None
    required_through: str | None = None


BRANCH_NOT_ALLOWED = AssignmentIssue(
    "BRANCH_NOT_ALLOWED", "Hãy chọn nhân viên được phép làm tại chi nhánh của ca.",
)


@dataclass(frozen=True)
class AssignmentEvaluation:
    issues: tuple[AssignmentIssue, ...] = ()

    @property
    def status(self):
        if not self.issues:
            return "OK"
        if all(issue.code in {"NEED_DATA", "SUNDAY_DATA_MISSING"} for issue in self.issues):
            return "NEED_DATA"
        return "BLOCKED"


class AssignmentRejected(Exception):
    def __init__(self, *issues):
        self.evaluation = AssignmentEvaluation(issues)
        super().__init__("\n".join(issue.message for issue in issues))


def local_midnight_utc(day, branch_timezone):
    return datetime.combine(day, time.min, tzinfo=branch_timezone).astimezone(UTC)


def _work_by_day(shift, branch_timezone):
    """Split work at local midnight, measuring each segment in elapsed time."""
    intervals = work_intervals(shift)

    worked = defaultdict(timedelta)
    for start, end in intervals:
        cursor, end = start.astimezone(UTC), end.astimezone(UTC)
        while cursor < end:
            day = timezone.localdate(cursor, branch_timezone)
            segment_end = min(end, local_midnight_utc(day + DAY, branch_timezone))
            worked[day] += segment_end - cursor
            cursor = segment_end
    return worked


def _format_minutes(duration):
    minutes, remainder = divmod(duration, MINUTE)
    if remainder:
        seconds = f"{remainder.total_seconds():.6f}".rstrip("0").rstrip(".").replace(".", ",")
        return f"{minutes} phút {seconds} giây"
    return f"{minutes} phút"


def _ifsg_record_issue(employee, record, code, first_day):
    """Validate the same certificate facts for an assignment and a profile warning."""
    if record.issued_on > first_day:
        return AssignmentIssue(
            "EVIDENCE_ISSUED_LATE",
            f"Minh chứng {code} của {employee.code} cấp ngày {record.issued_on:%d/%m/%Y}, sau ngày làm ca; không chấp nhận hiệu lực hồi tố.",
            employee=employee.code, field="issued_on", actual=record.issued_on.isoformat(),
        )
    if record.valid_from < record.issued_on:
        return AssignmentIssue(
            "EVIDENCE_ISSUED_LATE", f"Minh chứng {code} của {employee.code} ghi hiệu lực trước ngày cấp / hướng dẫn; cần kiểm lại chứng từ.",
            employee=employee.code, field="valid_from",
        )
    kinds = {Evidence.IssuerKind.HEALTH_AUTHORITY, Evidence.IssuerKind.AUTHORIZED_DOCTOR} if code == IFSG_INITIAL else {Evidence.IssuerKind.EMPLOYER}
    if not record.issuer_kind or not record.issuer_name.strip():
        return AssignmentIssue(
            "NEED_DATA", f"Cần bổ sung nguồn cấp / tổ chức hướng dẫn của minh chứng {code} cho {employee.code}.",
            employee=employee.code, field="issuer_name",
        )
    if record.issuer_kind not in kinds:
        return AssignmentIssue(
            "EVIDENCE_SOURCE_INVALID", f"Nguồn minh chứng {code} của {employee.code} không đúng loại đơn vị theo IfSG §43.",
            employee=employee.code, field="issuer_kind",
        )
    if code == IFSG_INITIAL:
        first_activity = employee.first_food_activity_on
        if first_activity is None:
            return AssignmentIssue(
                "NEED_DATA", f"Cần xác minh ngày lần đầu làm công việc thực phẩm của {employee.code} để kiểm chứng nhận IfSG ban đầu; không tự lấy ngày vào làm hiện tại.",
                employee=employee.code, field="first_food_activity_on",
            )
        if not max(record.issued_on, record.valid_from) <= first_activity <= calendar_months_after(record.issued_on, 3) or first_activity > first_day:
            return AssignmentIssue(
                "IFSG_INITIAL_INVALID", f"Chứng nhận IFSG_DAU của {employee.code} phải có trước hoặc trong ngày làm thực phẩm lần đầu và không quá 3 tháng lịch tại mốc đó; mốc lần đầu cũng không được sau ca đang xét.",
                employee=employee.code, field="first_food_activity_on",
            )
    elif not record.participation_documented:
        return AssignmentIssue(
            "NEED_DATA", f"Cần hồ sơ ghi nhận tham gia hướng dẫn lại IFSG_NHAC của {employee.code} theo IfSG §43(4).",
            employee=employee.code, field="participation_documented",
        )
    return None


def _evidence_issues(employee, shift, first_day, last_day):
    requirements = PositionRequirement.objects.filter(position_id=shift.position_id, evidence_type__active=True).filter(
        Q(evidence_type__branch__isnull=True) | Q(evidence_type__branch_id=shift.branch_id)
    )
    requirements = requirements.select_related("evidence_type").order_by("evidence_type__code")
    evidence_by_type = defaultdict(list)
    records = Evidence.objects.filter(employee=employee, valid_from__lte=first_day)
    for record in records:
        evidence_by_type[record.evidence_type_id].append(record)

    for requirement in requirements:
        evidence_type = requirement.evidence_type
        code = evidence_type.code
        if code == "LMHV_SCHULUNG" and employee.food_qualification_reference.strip():
            continue
        applicable = evidence_by_type[evidence_type.pk]
        if code in IFSG_TYPES:
            valid_records, problems = [], []
            for record in applicable:
                issue = _ifsg_record_issue(employee, record, code, first_day)
                if issue:
                    problems.append(issue)
                    continue
                valid_records.append(record)
            if applicable and not valid_records:
                # Alternative evidence is sufficient: invalid old records do not
                # invalidate a later, complete certificate of the same type.
                yield problems[0]
                continue
            applicable = valid_records
        expiries = [expiry for record in applicable if (expiry := evidence_expiry(record, code)) is not None]
        open_ended = len(applicable) > len(expiries)
        if any(expiry >= last_day for expiry in expiries) or (open_ended and not evidence_type.expiry_required):
            continue

        if open_ended:
            yield AssignmentIssue(
                "NEED_DATA",
                f"Cần bổ sung ngày hết hạn của minh chứng {code} cho {employee.code}.",
                employee=employee.code,
                field="valid_until",
                required_through=last_day.isoformat(),
            )
        elif expiries:
            expiry = max(expiries)
            yield AssignmentIssue(
                "DOCUMENT_EXPIRED",
                f"Minh chứng {code} của {employee.code} hết hạn ngày {expiry:%d/%m/%Y}. "
                f"Cần minh chứng có hiệu lực đến hết ngày {last_day:%d/%m/%Y}.",
                employee=employee.code,
                field="valid_until",
                actual=expiry.isoformat(),
                required_through=last_day.isoformat(),
            )
        else:
            yield AssignmentIssue(
                "EVIDENCE_MISSING",
                f"{employee.code} thiếu minh chứng {code} có hiệu lực từ đầu ca.",
                employee=employee.code,
            )


def _work_and_rest_issues(employee, shift, work_by_day, other_shifts, branch_timezone):
    from .compliance_rules import labor_issues
    priority = {"OVERLAP": 0, "REST_SHORT": 1, "HOURS_EXCEEDED": 2, "BREAK_INVALID": 3}
    yield from sorted(labor_issues(employee, shift, other_shifts), key=lambda issue: priority.get(issue.code, 4))


def _sunday_issues(employee, affected_days, other_shifts, branch_timezone, *, projected_days=(), minimum=15):
    affected_sundays = {day for day in affected_days if day.weekday() == 6}
    for year in sorted({day.year for day in affected_sundays}):
        year_start, next_year = date(year, 1, 1), date(year + 1, 1, 1)
        eligible_days, required_days_off = sundays_in_employment_year(employee.started_on, year, minimum=minimum)
        sundays = set(eligible_days)
        if not sundays.intersection(affected_sundays):
            continue
        baseline = dict(SundayBaseline.objects.filter(
            employee=employee, sunday_date__gte=eligible_days[0], sunday_date__lt=next_year,
        ).values_list("sunday_date", "worked_elsewhere"))

        missing = sundays - baseline.keys()
        if missing:
            first_missing = min(missing)
            yield AssignmentIssue(
                "SUNDAY_DATA_MISSING",
                f"Cần bổ sung lịch nền của {employee.code} cho {len(missing)} Chủ nhật năm {year}. "
                f"Ngày đầu tiên còn thiếu là {first_missing:%d/%m/%Y}. "
                "Liên hệ Nhân sự để bổ sung lịch nền Chủ nhật.",
                employee=employee.code, field="sunday_date", actual=first_missing.isoformat(),
            )
            continue

        worked = {day for day in sundays if baseline[day]}
        worked.update(sundays.intersection(projected_days))
        shifts_this_year = other_shifts.filter(
            start_at__lt=local_midnight_utc(next_year, branch_timezone),
            end_at__gt=local_midnight_utc(year_start, branch_timezone),
        )
        for other in shifts_this_year:
            worked.update(sundays.intersection(_work_by_day(other, branch_timezone)))
        from .models import ExternalWork
        for other in ExternalWork.objects.filter(employee=employee, start_at__lt=local_midnight_utc(next_year, branch_timezone), end_at__gt=local_midnight_utc(year_start, branch_timezone)):
            worked.update(sundays.intersection(_work_by_day(other, branch_timezone)))

        days_off = len(sundays - worked)
        if days_off < required_days_off:
            yield AssignmentIssue(
                "SUNDAY_QUOTA",
                f"Lịch dự kiến của {employee.code} còn {days_off} Chủ nhật nghỉ trong năm {year}. "
                f"Theo quy tắc DT05, cần ít nhất {required_days_off} Chủ nhật nghỉ trong kỳ này.",
                employee=employee.code, field="sundays_off", actual=str(days_off),
            )


def _sunday_minimum(employee, others, candidate=None):
    branches = list(others.values_list("branch__sunday_minimum", flat=True))
    if candidate is not None:
        branches.append(candidate.branch.sunday_minimum)
    return 10 if employee.tariff_reference.strip() and branches and all(value == 10 for value in branches) else 15


def _other_shifts(employee, shift, excluded_assignment_ids=(), exclude_shift_ids=()):
    return Shift.objects.filter(assignment__employee=employee, assignment__removed_at__isnull=True).exclude(
        pk=shift.pk,
    ).exclude(assignment__pk__in=excluded_assignment_ids).exclude(status=Shift.Status.CANCELLED).exclude(pk__in=exclude_shift_ids)


def evaluate_assignment(employee, shift, *, previous_work_days=(), excluded_assignment_ids=(), exclude_shift_ids=()):
    """Check the candidate against the current schedule in all branches."""
    if not employees_at(shift.branch_id).filter(pk=employee.pk).exists():
        return AssignmentEvaluation((AssignmentIssue(
            BRANCH_NOT_ALLOWED.code,
            f"Nhân viên {employee.code} cần quyền làm việc tại chi nhánh của ca.",
            employee=employee.code,
        ),))

    issues = []
    if not employee.active:
        issues.append(AssignmentIssue(
            "EMPLOYEE_INACTIVE", f"Nhân viên {employee.code} đã ngừng hoạt động.", employee=employee.code,
        ))

    if EmployeePosition.objects.filter(employee=employee).exists():
        if not EmployeePosition.objects.filter(employee=employee, position_id=shift.position_id).exists():
            issues.append(AssignmentIssue(
                "POSITION_NOT_ALLOWED",
                f"Nhân viên {employee.code} không thuộc vị trí {shift.position.name}.",
                employee=employee.code,
            ))

    required_slots = slots_for_work_intervals(work_intervals(shift))
    if required_slots:
        records = EmployeeAvailability.objects.filter(employee=employee)
        available = {(day, slot): value for day, slot, value in
                     records.filter(work_date__in={day for day, _ in required_slots})
                     .values_list("work_date", "slot", "available")}
        missing_weeks, busy = availability_conflicts(
            required_slots, available, has_history=bool(available) or records.exists(),
        )
        if missing_weeks:
            weeks = ", ".join(f"{week:%d/%m/%Y}" for week in missing_weeks)
            issues.append(AssignmentIssue(
                "AVAILABILITY_MISSING",
                f"Nhân viên {employee.code} chưa xác nhận đủ lịch báo bận cho ca ở tuần {weeks}.",
                employee=employee.code,
            ))
        if busy:
            day, slot = busy[0]
            label = EmployeeAvailability.Slot(slot).label.lower()
            issues.append(AssignmentIssue(
                "AVAILABILITY_UNAVAILABLE",
                f"Nhân viên {employee.code} đã báo bận buổi {label} ngày {day:%d/%m/%Y}.",
                employee=employee.code,
            ))

    branch_timezone = timezone.get_default_timezone()
    work_by_day = _work_by_day(shift, branch_timezone)
    first_day = min(work_by_day)
    if first_day < employee.started_on:
        issues.append(AssignmentIssue(
            "EMPLOYEE_NOT_STARTED",
            f"Nhân viên {employee.code} vào làm ngày {employee.started_on:%d/%m/%Y}; "
            f"ca có ngày làm thực {first_day:%d/%m/%Y} trước ngày vào làm.",
            employee=employee.code, field="started_on", actual=employee.started_on.isoformat(),
        ))
    other_shifts = _other_shifts(employee, shift, excluded_assignment_ids, exclude_shift_ids)
    issues.extend(_evidence_issues(employee, shift, first_day, max(work_by_day)))
    issues.extend(_work_and_rest_issues(employee, shift, work_by_day, other_shifts, branch_timezone))
    issues.extend(_sunday_issues(
        employee, work_by_day.keys() | set(previous_work_days), other_shifts, branch_timezone,
        projected_days=work_by_day, minimum=_sunday_minimum(employee, other_shifts, shift),
    ))
    return AssignmentEvaluation(tuple(issues))


def _lock_managed_shift(actor, shift_code):
    lock_schedule()
    try:
        return managed_shifts(actor).get(code=shift_code)
    except Shift.DoesNotExist as error:
        raise PermissionDenied from error


def _managed_employee_for_write(actor, employee_id):
    try:
        return hr_profiles(actor).get(pk=employee_id)
    except Employee.DoesNotExist as error:
        raise PermissionDenied from error


def _check_profile_edit_state(expected_state, current_state, *, salt, message, code):
    try:
        opened_state = signing.loads(expected_state, salt=salt)
    except (signing.BadSignature, TypeError, ValueError):
        opened_state = None
    if opened_state != current_state:
        raise ValidationError(message, code=code)


def employee_position_change(employee, positions):
    """Validate a position update while holding ScheduleGate."""
    requested = {position.pk for position in positions}
    existing = set(employee.employee_positions.values_list("position_id", flat=True)) if employee.pk else set()
    if existing and not requested:
        # Empty lists on legacy profiles mean no position restriction, not no work.
        raise ValidationError(
            "Giữ ít nhất một vị trí hoặc chọn vị trí thay thế. Bỏ trống sẽ bỏ giới hạn vị trí của hồ sơ.",
            code="POSITION_LAST_REQUIRED",
        )
    return existing, requested


@transaction.atomic
def save_employee(actor, *, code, display_name, home_branch, started_on, active, workplaces, positions=_UNSET,
                  employee_id=None, expected_state=None, first_food_activity_on=_UNSET, date_of_birth=_UNSET,
                  night_worker=_UNSET, food_qualification_reference=_UNSET, tariff_reference=_UNSET,
                  minor_evening_from=_UNSET, minor_evening_until=_UNSET, minor_evening_reference=_UNSET):
    """Save a profile and its eligible branches in one schedule transaction."""
    lock_schedule()
    if not hr_branches(actor).filter(pk=home_branch.pk).exists():
        raise PermissionDenied

    employee = Employee(code=code) if employee_id is None else _managed_employee_for_write(actor, employee_id)
    if employee_id is not None:
        _check_profile_edit_state(
            expected_state, employee_state(employee), salt=EMPLOYEE_STATE_SALT,
            message="Hồ sơ đã thay đổi hoặc biểu mẫu không còn hợp lệ. Hãy tải lại và đối chiếu trước khi lưu.",
            code="EMPLOYEE_EDIT_CONFLICT",
        )
    if positions is not _UNSET:
        try:
            _, pos_ids = employee_position_change(employee, positions)
        except ValidationError as error:
            raise ValidationError({"positions": error}) from error
    employee.display_name = display_name
    employee.home_branch = home_branch
    employee.started_on = started_on
    if first_food_activity_on is not _UNSET:
        employee.first_food_activity_on = first_food_activity_on
    employee.active = active
    for field, value in (("date_of_birth", date_of_birth), ("night_worker", night_worker),
                         ("food_qualification_reference", food_qualification_reference), ("tariff_reference", tariff_reference),
                         ("minor_evening_from", minor_evening_from), ("minor_evening_until", minor_evening_until),
                         ("minor_evening_reference", minor_evening_reference)):
        if value is not _UNSET:
            setattr(employee, field, value)
    employee.full_clean()
    employee.save(update_fields=EMPLOYEE_PROFILE_FIELDS if employee_id is not None else None)

    branch_ids = {branch.pk for branch in workplaces} | {home_branch.pk}
    employee.employeebranch_set.exclude(branch_id__in=branch_ids).delete()
    for branch_id in sorted(branch_ids):
        employee.employeebranch_set.get_or_create(branch_id=branch_id)
    if positions is not _UNSET:
        employee.employee_positions.exclude(position_id__in=pos_ids).delete()
        for pid in sorted(pos_ids):
            employee.employee_positions.get_or_create(position_id=pid)
    if not employee.active and employee.user_id:
        user_obj = employee.user
        if user_obj.is_active:
            user_obj.is_active = False
            user_obj.save(update_fields=["is_active"])
    if employee_id is not None:
        _refresh_published_assignments(employee_ids=[employee.pk], actor=actor)
    return employee


@transaction.atomic
def batch_create_and_assign_shifts(actor, *, branch, start_at, end_at, breaks=(), items=(), creation_key):
    """Tạo ca nháp theo vị trí, không lặp lại khi cùng yêu cầu đã hoàn tất."""
    from .shift_batch_receipts import batch_receipt, record_batch_receipt

    lock_schedule()
    if not managed_branches(actor).filter(pk=branch.pk).exists():
        raise PermissionDenied("Bạn không có quyền xếp ca tại chi nhánh này.")
    breaks = tuple(breaks)
    items = [(position, count, tuple(sorted(codes))) for position, count, codes in items]
    items.sort(key=lambda row: row[0].pk)
    if not items or any(type(count) is not int or not 1 <= count <= 20 for _, count, _ in items):
        raise ValidationError("Hãy chọn ít nhất một vị trí với định biên từ 1 đến 20.")
    if len({position.pk for position, _, _ in items}) != len(items):
        raise ValidationError("Mỗi vị trí chỉ được xuất hiện một lần trong một lần xếp ca.")
    nonce, digest, existing = batch_receipt(actor, creation_key, branch, start_at, end_at, breaks, items)
    if existing is not None:
        return existing
    if start_at <= timezone.now():
        raise ValidationError("Không thể xếp mới ca đã bắt đầu hoặc đã qua.")
    created_shifts = []
    for position, required_count, emp_codes in items:
        code = f"CA-{uuid4().hex[:27]}"
        shift = Shift(
            code=code,
            branch=branch,
            position=position,
            start_at=start_at,
            end_at=end_at,
            required_count=required_count,
            status=Shift.Status.DRAFT,
        )
        if breaks:
            shift.break_start, shift.break_end = breaks[0]
            shift._planned_breaks = list(breaks)
        shift.full_clean()
        shift.save()
        for emp_code in emp_codes:
            assign_employee(actor, shift.code, emp_code)
        created_shifts.append(shift)
    record_batch_receipt(nonce, digest, created_shifts)
    return created_shifts


@transaction.atomic
def save_evidence(actor, employee_id, *, evidence_type, issued_on, valid_from, valid_until, reference,
                  evidence_id=None, expected_state=None, issuer_kind=_UNSET, issuer_name=_UNSET,
                  participation_documented=_UNSET):
    """Record verified evidence or correct an existing record for the same employee."""
    lock_schedule()
    employee = _managed_employee_for_write(actor, employee_id)
    return _save_verified_evidence(
        actor, employee, evidence_type=evidence_type, issued_on=issued_on, valid_from=valid_from,
        valid_until=valid_until, reference=reference, evidence_id=evidence_id, expected_state=expected_state,
        issuer_kind=issuer_kind, issuer_name=issuer_name, participation_documented=participation_documented,
    )


def _save_verified_evidence(actor, employee, *, evidence_type, issued_on, valid_from, valid_until, reference,
                            evidence_id=None, expected_state=None, issuer_kind=_UNSET, issuer_name=_UNSET,
                            participation_documented=_UNSET):
    """Internal writer. Caller must authorize the operation and hold ScheduleGate."""
    require_independent_reviewer(actor, employee_ids=(employee.pk,))
    from .models import EvidenceType
    evidence_type = EvidenceType.objects.get(pk=evidence_type.pk)
    if evidence_id is None and not evidence_type.active:
        raise ValidationError({"evidence_type": "Loại chứng từ đã ngừng áp dụng; không tạo xác minh mới."})
    if evidence_type.branch_id and not employee.employeebranch_set.filter(branch_id=evidence_type.branch_id).exists():
        raise ValidationError({"evidence_type": "Chứng từ tùy chọn không thuộc chi nhánh nhân viên được nhận ca."})
    if evidence_id is None:
        evidence = Evidence(employee=employee, reference=reference)
        if Evidence.objects.filter(reference=reference).exists():
            raise ValidationError({"reference": "Mã chứng từ này đã được sử dụng."})
    else:
        try:
            evidence = employee.evidence_set.get(pk=evidence_id)
        except Evidence.DoesNotExist as error:
            raise PermissionDenied from error
        _check_profile_edit_state(
            expected_state, evidence_state(evidence), salt=EVIDENCE_STATE_SALT,
            message="Minh chứng đã thay đổi hoặc biểu mẫu không còn hợp lệ. Hãy tải lại và đối chiếu trước khi lưu.",
            code="EVIDENCE_EDIT_CONFLICT",
        )

    evidence.evidence_type = evidence_type
    evidence.issued_on = issued_on
    evidence.valid_from = valid_from
    evidence.valid_until = valid_until
    for field, value in (("issuer_kind", issuer_kind), ("issuer_name", issuer_name),
                         ("participation_documented", participation_documented)):
        if value is not _UNSET:
            setattr(evidence, field, value)
    evidence.verified_by = actor
    evidence.full_clean()
    evidence.save(update_fields=(*EVIDENCE_DETAILS_FIELDS, "verified_by") if evidence_id is not None else None)
    _refresh_published_assignments(employee_ids=[employee.pk], actor=actor)
    return evidence


def visible_assignment_issues(actor, issues):
    """Keep detailed profile facts within the employee's home-branch scope."""
    codes = {issue.employee for issue in issues if issue.employee}
    visible = set(managed_profiles(actor).filter(code__in=codes).values_list("code", flat=True))
    for issue in issues:
        if not issue.employee or issue.employee in visible or issue.code == "OVERLAP":
            yield issue
        else:
            yield AssignmentIssue(
                issue.code,
                f"{issue.employee} chưa đạt điều kiện xếp ca hoặc cần bổ sung dữ liệu. Liên hệ Nhân sự để kiểm tra.",
                employee=issue.employee,
            )


@transaction.atomic
def save_sunday_baseline(actor, employee_id, *, year, days, expected_state):
    """Store only explicitly supplied Sunday facts; absent information stays unknown."""
    lock_schedule()
    employee = _managed_employee_for_write(actor, employee_id)
    if not isinstance(year, int) or not 1900 <= year <= 9998:
        raise ValidationError("Năm lịch nền không hợp lệ.")
    records = list(employee.sundaybaseline_set.filter(sunday_date__year=year))
    try:
        opened_state = signing.loads(expected_state, salt=SUNDAY_STATE_SALT)
    except (signing.BadSignature, TypeError, ValueError):
        opened_state = None
    if opened_state != sunday_state(employee, year, records):
        raise ValidationError("Lịch nền đã thay đổi hoặc biểu mẫu không hợp lệ. Hãy tải lại trước khi lưu.")
    for day, worked in days.items():
        if not isinstance(day, date) or day.year != year or day.weekday() != 6 or day < employee.started_on:
            raise ValidationError("Lịch nền chỉ nhận Chủ nhật thuộc năm đang chọn kể từ ngày vào làm.")
        if worked is not None and not isinstance(worked, bool):
            raise ValidationError("Hãy chọn có làm, không làm hoặc chưa có thông tin.")
    for day, worked in days.items():
        lookup = {"employee": employee, "sunday_date": day}
        if worked is None:
            SundayBaseline.objects.filter(**lookup).delete()
        else:
            SundayBaseline.objects.update_or_create(**lookup, defaults={"worked_elsewhere": worked})
    _refresh_published_assignments(employee_ids=[employee.pk], actor=actor)
    return employee


@transaction.atomic
def configure_account(actor, username, *, employee_code=None, branch_codes=None, branch_role=ManagerBranch.Role.MANAGER):
    """Technical setup only: link one employee or replace a manager's branch scope."""
    lock_schedule()
    users = get_user_model().objects
    if not is_technical_superuser(users.filter(pk=actor.pk).first()):
        raise PermissionDenied("Chỉ quản trị kỹ thuật đang hoạt động được gắn tài khoản.")
    if (employee_code is None) == (branch_codes is None):
        raise ValidationError("Chọn gắn hồ sơ hoặc cấp phạm vi chi nhánh.")
    if branch_role not in ManagerBranch.Role.values or (employee_code is not None and branch_role != ManagerBranch.Role.MANAGER):
        raise ValidationError("Chọn vai trò hợp lệ cho phạm vi chi nhánh.")
    try:
        user = users.get(username=username, is_active=True, is_staff=False, is_superuser=False)
    except get_user_model().DoesNotExist as error:
        raise ValidationError("Cần tài khoản nghiệp vụ đang hoạt động, không có quyền staff/superuser.") from error
    if employee_code is not None:
        if ManagerBranch.objects.filter(user=user).exists():
            raise ValidationError("Tài khoản đã có vai trò chi nhánh. Dùng tài khoản nhân viên riêng.")
        try:
            employee = Employee.objects.get(code=employee_code)
        except Employee.DoesNotExist as error:
            raise ValidationError("Không tìm thấy mã nhân viên.") from error
        if employee.user_id not in (None, user.pk):
            raise ValidationError("Hồ sơ đã gắn với tài khoản khác. Không tự thay chủ hồ sơ.")
        if Employee.objects.filter(user=user).exclude(pk=employee.pk).exists():
            raise ValidationError("Tài khoản đã gắn với hồ sơ khác.")
        employee.user = user
        employee.full_clean()
        employee.save(update_fields=["user"])
    else:
        branch_codes = set(branch_codes)
        if branch_codes and Employee.objects.filter(user=user).exists():
            raise ValidationError("Tài khoản đã gắn hồ sơ nhân viên. Dùng tài khoản nghiệp vụ riêng.")
        branches = list(Branch.objects.filter(code__in=branch_codes))
        if {branch.code for branch in branches} != branch_codes:
            raise ValidationError("Có mã chi nhánh không tồn tại. Phạm vi cũ được giữ nguyên.")
        ManagerBranch.objects.filter(user=user).exclude(branch__in=branches).delete()
        for branch in branches:
            ManagerBranch.objects.update_or_create(user=user, branch=branch, defaults={"role": branch_role})
    return user


def set_planned_breaks(shift, breaks):
    """Validate a complete proposal before replacing any persisted pause."""
    intervals = []
    for index, pair in enumerate(breaks, 1):
        if len(pair) != 2 or any(not isinstance(value, datetime) or timezone.is_naive(value) for value in pair):
            raise ValidationError({"breaks": f"Lần nghỉ {index} cần đủ hai mốc giờ hợp lệ."})
        start, end = (value.astimezone(UTC) for value in pair)
        if not shift.start_at.astimezone(UTC) <= start < end <= shift.end_at.astimezone(UTC):
            raise ValidationError({"breaks": f"Lần nghỉ {index} phải nằm trong ca và kết thúc sau khi bắt đầu."})
        intervals.append((start, end))
    intervals.sort()
    for index in range(1, len(intervals)):
        if intervals[index][0] < intervals[index - 1][1]:
            raise ValidationError({"breaks": f"Lần nghỉ {index + 1} chồng lên lần nghỉ trước."})
    if sum((end - start for start, end in intervals), timedelta()) >= shift.end_at.astimezone(UTC) - shift.start_at.astimezone(UTC):
        raise ValidationError({"breaks": "Ca phải có thời gian làm việc."})
    shift._planned_breaks = intervals
    shift.break_start, shift.break_end = intervals[0] if intervals else (None, None)


@transaction.atomic
def create_shift(actor, *, code=None, branch, position, start_at, end_at, required_count, break_start=None, break_end=None, breaks=_UNSET, creation_key=None):
    """Create a draft from the supplied schedule fields."""
    lock_schedule()
    if not managed_branches(actor).filter(pk=branch.pk).exists():
        raise PermissionDenied

    nonce = uuid4().hex
    if creation_key:
        try:
            payload = signing.loads(creation_key, salt=SHIFT_CREATE_SALT)
            if payload["actor"] != actor.pk or len(payload["nonce"]) != 32:
                raise ValueError
            nonce = payload["nonce"]
        except (signing.BadSignature, KeyError, TypeError, ValueError) as error:
            raise ValidationError("Biểu mẫu tạo ca không hợp lệ. Hãy mở lại trang tạo ca.") from error

    shift = Shift(
        code=code or ("CA-" + timezone.localtime(start_at).strftime("%Y%m%d") + "-" + nonce[:10]),
        branch=branch, position=position, start_at=start_at, end_at=end_at,
        break_start=break_start, break_end=break_end, required_count=required_count,
    )
    if breaks is not _UNSET:
        set_planned_breaks(shift, breaks)
    existing = Shift.objects.filter(code=shift.code).first() if creation_key and not code else None
    shift.full_clean(validate_unique=existing is None)
    if existing:
        def schedule_values(row):
            return (
                row.branch_id, row.position_id, row.start_at.astimezone(UTC), row.end_at.astimezone(UTC), row.required_count,
                [(start.astimezone(UTC), end.astimezone(UTC)) for start, end in row.break_intervals],
            )
        if schedule_values(existing) != schedule_values(shift):
            raise ValidationError(f"Biểu mẫu này đã tạo ca {existing.code} với dữ liệu khác. Hãy mở ca đó để chỉnh sửa.")
        return existing
    shift.save()
    return shift


def _assignment_issues(shift, assignments, *, previous_work_days=()):
    issues = []
    for assignment in assignments:
        issues.extend(evaluate_assignment(assignment.employee, shift, previous_work_days=previous_work_days).issues)
    return tuple(issues)


def _recheck_assignments(shift, assignments, *, previous_work_days=()):
    issues = _assignment_issues(shift, assignments, previous_work_days=previous_work_days)
    if issues:
        raise AssignmentRejected(*issues)


def current_assignments(shift):
    return shift.assignment_set.filter(removed_at__isnull=True)


def published_assignment_issues(shift, assignment, *, now):
    if shift.status not in {Shift.Status.PUBLISHED, Shift.Status.OPEN} or assignment.removed_at is not None:
        return ()
    if shift.end_at > now:
        issues = evaluate_assignment(assignment.employee, shift).issues
        if issues:
            return issues
    if assignment.state == Assignment.State.ACTION_REQUIRED:
        return (AssignmentIssue(
            "ACTION_REQUIRED", f"Phân công của {assignment.employee.code} chưa được khôi phục điều kiện.",
            employee=assignment.employee.code,
        ),)
    return ()


def _record_initial_publication(shift):
    if not shift.events.filter(kind=ShiftEvent.Kind.PUBLISHED).exists():
        ShiftEvent.objects.create(
            shift=shift, kind=ShiftEvent.Kind.PUBLISHED, actor_id=shift.published_by_id, occurred_at=shift.published_at,
        )


def _refresh_published_assignments(*, employee_ids=None, actor=None):
    """Called while holding ScheduleGate. An unresolved row stays blocked after start."""
    from .compliance_rules import sync_compensations
    sync_compensations(employee_ids)
    now = timezone.now()
    assignments = Assignment.objects.filter(
        state__in=(Assignment.State.ACTIVE, Assignment.State.ACTION_REQUIRED),
        shift__status__in=(Shift.Status.PUBLISHED, Shift.Status.OPEN), shift__end_at__gt=now,
    ).select_related("shift", "employee")
    if employee_ids is not None:
        assignments = assignments.filter(employee_id__in=employee_ids)
    changed = 0
    for assignment in assignments.order_by("pk"):
        eligible = evaluate_assignment(assignment.employee, assignment.shift).status == "OK"
        if not eligible and assignment.state == Assignment.State.ACTIVE:
            new_state, event = Assignment.State.ACTION_REQUIRED, ShiftEvent.Kind.BLOCKED
        elif eligible and assignment.state == Assignment.State.ACTION_REQUIRED and assignment.shift.start_at > timezone.now():
            new_state, event = Assignment.State.ACTIVE, ShiftEvent.Kind.RESTORED
        else:
            continue
        _record_initial_publication(assignment.shift)
        assignment.state = new_state
        assignment.save(update_fields=["state"])
        change = ShiftEvent.objects.create(
            shift=assignment.shift, assignment=assignment, kind=event, actor=actor, occurred_at=timezone.now(),
        )
        if event == ShiftEvent.Kind.BLOCKED:
            record_shift_change(change, [assignment.employee_id])
        changed += 1
    return changed


@transaction.atomic
def recheck_published_shifts():
    lock_schedule()
    return _refresh_published_assignments()


def _check_before_start(shift):
    if shift.start_at <= timezone.now():
        raise AssignmentRejected(AssignmentIssue("SHIFT_ALREADY_STARTED", "Ca đã bắt đầu. Không thể công bố hoặc thay đổi phân công."))


def _check_adjustment_state(shift, assignments, expected_state):
    revision = shift.events.order_by("-pk").values_list("pk", flat=True).first()
    _check_profile_edit_state(
        expected_state, shift_adjustment_state(shift, assignments, revision), salt=SHIFT_ADJUSTMENT_SALT,
        message="Ca hoặc phân công đã thay đổi. Hãy tải lại và kiểm tra trước khi xử lý.",
        code="SHIFT_ADJUSTMENT_CONFLICT",
    )


@transaction.atomic
def edit_shift(actor, shift_code, *, expected_state, start_at, end_at, required_count, break_start=None, break_end=None, breaks=_UNSET):
    """Validate the projected schedule before updating a draft."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status != Shift.Status.DRAFT:
        raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_DRAFT", "Chỉ có thể sửa ca nháp."))

    try:
        opened_state = signing.loads(expected_state, salt=SHIFT_STATE_SALT)
    except (signing.BadSignature, TypeError, ValueError):
        opened_state = None
    current_state = shift_state(shift)
    if opened_state != current_state:
        labels = {
            "start_at": "bắt đầu ca", "end_at": "kết thúc ca", "break_start": "bắt đầu nghỉ",
            "break_end": "kết thúc nghỉ", "required_count": "số người cần", "breaks": "các lần nghỉ",
        }
        changed = [label for field, label in labels.items()
                   if isinstance(opened_state, dict) and opened_state.get(field) != current_state[field]]
        details = " Trường đã thay đổi: " + ", ".join(changed) + "." if changed else ""
        raise AssignmentRejected(AssignmentIssue(
            "SHIFT_EDIT_CONFLICT",
            "Ca đã thay đổi hoặc biểu mẫu không còn hợp lệ." + details
            + " Hãy tải lại biểu mẫu và đối chiếu trước khi lưu lại.",
        ))

    assignments = list(current_assignments(shift).select_related("employee").order_by("employee__code"))
    previous_work_days = _work_by_day(shift, timezone.get_default_timezone()).keys() if assignments else ()
    shift.start_at, shift.end_at = start_at, end_at
    if breaks is not _UNSET:
        set_planned_breaks(shift, breaks)
    else:
        shift.break_start, shift.break_end = break_start, break_end
        if shift.break_start and shift.break_end:
            set_planned_breaks(shift, [(shift.break_start, shift.break_end)])
        elif shift.break_start is None and shift.break_end is None:
            set_planned_breaks(shift, [])
    shift.required_count = required_count
    shift.full_clean()

    if len(assignments) > required_count:
        raise AssignmentRejected(AssignmentIssue(
            "HEADCOUNT_MISMATCH",
            f"Ca đang có {len(assignments)} người. Hãy bỏ bớt phân công trước khi giảm nhu cầu xuống {required_count}.",
            field="required_count", actual=str(len(assignments)),
        ))
    _recheck_assignments(shift, assignments, previous_work_days=previous_work_days)
    shift.save(update_fields=DRAFT_SCHEDULE_FIELDS)
    if assignments:
        _refresh_published_assignments(employee_ids=[row.employee_id for row in assignments], actor=actor)
    return shift


@transaction.atomic
def assign_employee(actor, shift_code, employee_code):
    """Add a person to a draft or a reopened shift, after checking the latest plan."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status not in {Shift.Status.DRAFT, Shift.Status.OPEN}:
        raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_DRAFT", "Chỉ có thể phân công vào ca nháp."))
    if shift.status == Shift.Status.OPEN:
        _check_before_start(shift)

    try:
        employee = employees_at(shift.branch_id).get(code=employee_code)
    except Employee.DoesNotExist:
        raise AssignmentRejected(BRANCH_NOT_ALLOWED) from None

    assignments = current_assignments(shift)
    if assignments.filter(employee=employee).exists():
        raise AssignmentRejected(AssignmentIssue(
            "DUPLICATE_ASSIGNMENT", f"{employee.code} đã được phân công vào ca này.",
        ))

    evaluation = evaluate_assignment(employee, shift)
    if evaluation.status != "OK":
        raise AssignmentRejected(*evaluation.issues)

    headcount = assignments.count()
    if headcount >= shift.required_count:
        raise AssignmentRejected(AssignmentIssue("CAPACITY_FULL", "Ca đã đủ số người cần."))

    state = Assignment.State.ACTIVE
    if shift.status == Shift.Status.OPEN:
        _check_before_start(shift)
        state = Assignment.State.PENDING
    assignment = shift.assignment_set.create(employee=employee, state=state)
    _refresh_published_assignments(employee_ids=[employee.pk], actor=actor)
    return assignment, headcount + 1


@transaction.atomic
def remove_assignment(actor, shift_code, assignment_id):
    """Remove a proposal that has never been published."""
    shift = _lock_managed_shift(actor, shift_code)
    assignments = current_assignments(shift)
    candidates = assignments
    if shift.status == Shift.Status.OPEN:
        _check_before_start(shift)
        candidates = assignments.filter(state=Assignment.State.PENDING)
    elif shift.status != Shift.Status.DRAFT:
        raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_DRAFT", "Chỉ có thể bỏ phân công ở ca nháp."))

    try:
        assignment = candidates.select_related("employee").get(pk=assignment_id)
    except Assignment.DoesNotExist:
        raise AssignmentRejected(AssignmentIssue(
            "ASSIGNMENT_NOT_FOUND", "Phân công này đã được bỏ hoặc không thuộc ca hiện tại.",
        )) from None

    employee = assignment.employee
    branch_timezone = timezone.get_default_timezone()
    issues = tuple(_sunday_issues(
        employee, _work_by_day(shift, branch_timezone), _other_shifts(employee, shift),
        branch_timezone,
    ))
    if issues and shift.status == Shift.Status.DRAFT:
        raise AssignmentRejected(*issues)

    try:
        assignment.delete()
    except ProtectedError:
        raise AssignmentRejected(AssignmentIssue(
            "ASSIGNMENT_IN_USE", "Phân công này đang gắn với một đơn đổi ca.",
        )) from None
    _refresh_published_assignments(employee_ids=[employee.pk], actor=actor)
    return assignment, assignments.count()


@transaction.atomic
def delete_draft_shift(actor, shift_code, *, expected_state):
    """Remove the reviewed draft roster and pauses, or roll back the entire deletion."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status != Shift.Status.DRAFT:
        raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_DRAFT", "Chỉ có thể xóa ca nháp. Ca đã công bố phải dùng luồng xử lý ca."))
    state = shift_delete_state(shift)
    state["roster"] = [list(row) for row in state["roster"]]
    _check_profile_edit_state(
        expected_state, state, salt=SHIFT_DELETE_SALT,
        message="Ca hoặc danh sách nhân viên đã thay đổi. Hãy xem lại bản mới trước khi xóa.",
        code="SHIFT_DELETE_CONFLICT",
    )
    for assignment_id in list(current_assignments(shift).order_by("pk").values_list("pk", flat=True)):
        remove_assignment(actor, shift.code, assignment_id)
    try:
        # Historical/protected links must survive; PROTECT aborts the outer transaction.
        shift.assignment_set.all().delete()
        shift.delete()
    except ProtectedError:
        raise AssignmentRejected(AssignmentIssue(
            "SHIFT_IN_USE", "Ca có lịch sử hoặc liên kết được bảo vệ. Không thể xóa ca này.",
        )) from None


@transaction.atomic
def adjust_published_shift(actor, shift_code, *, action, expected_state, assignment=None, required_count=None, reason=""):
    """Archive a blocked assignment, reduce a reopened roster, or cancel a published shift."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status not in {Shift.Status.PUBLISHED, Shift.Status.OPEN}:
        raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_ADJUSTABLE", "Ca không ở trạng thái có thể xử lý."))
    _check_before_start(shift)
    roster = list(current_assignments(shift).select_related("employee"))
    _check_adjustment_state(shift, roster, expected_state)

    if action == "remove":
        target = next((row for row in roster if row.pk == assignment and row.state != Assignment.State.PENDING), None)
        if target is None or evaluate_assignment(target.employee, shift).status == "OK":
            raise AssignmentRejected(AssignmentIssue("ASSIGNMENT_NOT_BLOCKED", "Chỉ gỡ được phân công đang không hợp lệ. Hãy kiểm tra lại ca."))
        _check_before_start(shift)
        _record_initial_publication(shift)
        now = timezone.now()
        if target.state == Assignment.State.ACTIVE:
            ShiftEvent.objects.create(shift=shift, kind=ShiftEvent.Kind.BLOCKED, assignment=target, occurred_at=now)
        target.state, target.removed_at = Assignment.State.REMOVED, now
        target.save(update_fields=["state", "removed_at"])
        shift.status = Shift.Status.OPEN
        shift.save(update_fields=["status"])
        change = ShiftEvent.objects.create(
            shift=shift, kind=ShiftEvent.Kind.REMOVED, assignment=target, occurred_at=now, actor=actor,
        )
        record_shift_change(change, [target.employee_id])
        _refresh_published_assignments(employee_ids=[target.employee_id], actor=actor)
        return shift

    reason = reason.strip() if isinstance(reason, str) else ""
    if action not in {"reduce", "cancel"} or not 1 <= len(reason) <= 500:
        raise ValidationError("Chọn thao tác hợp lệ và ghi lý do từ 1 đến 500 ký tự.")

    from .access import operations_branches
    if not operations_branches(actor).filter(pk=shift.branch_id).exists():
        raise PermissionDenied("Chỉ Điều phối có quyền giảm định biên hoặc hủy ca đã công bố.")
    if action == "reduce":
        if (shift.status != Shift.Status.OPEN or type(required_count) is not int
                or not max(1, len(roster)) <= required_count < shift.required_count):
            raise ValidationError("Gỡ phân công không hợp lệ trước. Định biên mới phải ít hơn định biên cũ và đủ cho người đã xếp.")
        _check_before_start(shift)
        _record_initial_publication(shift)
        old_count = shift.required_count
        shift.required_count = required_count
        shift.save(update_fields=["required_count"])
        ShiftEvent.objects.create(
            shift=shift, kind=ShiftEvent.Kind.REDUCED, actor=actor, occurred_at=timezone.now(), reason=reason,
            previous_count=old_count, new_count=required_count,
        )
        return shift

    _check_before_start(shift)
    _record_initial_publication(shift)
    shift.status = Shift.Status.CANCELLED
    shift.save(update_fields=["status"])
    change = ShiftEvent.objects.create(
        shift=shift, kind=ShiftEvent.Kind.CANCELLED, actor=actor, occurred_at=timezone.now(), reason=reason,
    )
    record_shift_change(change, [row.employee_id for row in roster if row.state != Assignment.State.PENDING])
    _refresh_published_assignments(employee_ids=[row.employee_id for row in roster], actor=actor)
    return shift


@transaction.atomic
def publish_shift(actor, shift_code, *, expected_state=None):
    """Recheck the complete roster before publishing a draft or a reopened shift."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status == Shift.Status.CANCELLED:
        raise AssignmentRejected(AssignmentIssue("SHIFT_CANCELLED", "Ca đã hủy và không thể công bố lại."))

    assignments = list(current_assignments(shift).select_related("employee").order_by("employee__code"))
    if shift.status == Shift.Status.PUBLISHED:
        now = timezone.now()
        issues = tuple(issue for row in assignments for issue in published_assignment_issues(shift, row, now=now))
        if issues:
            raise AssignmentRejected(*issues)
        return shift
    _check_before_start(shift)
    reopening = shift.status == Shift.Status.OPEN
    if reopening:
        _check_adjustment_state(shift, assignments, expected_state)
    elif expected_state is not None:
        from .state_tokens import SHIFT_DRAFT_PUBLISH_SALT, shift_draft_publish_state

        try:
            snapshot = signing.loads(expected_state, salt=SHIFT_DRAFT_PUBLISH_SALT)
        except signing.BadSignature:
            snapshot = None
        if snapshot != shift_draft_publish_state(shift, assignments):
            raise AssignmentRejected(AssignmentIssue(
                "SHIFT_PUBLICATION_STALE",
                "Ca hoặc phân công đã thay đổi, hoặc biểu mẫu không hợp lệ. Hãy xem lại danh sách trước khi công bố.",
            ))

    headcount = len(assignments)
    if headcount != shift.required_count:
        raise AssignmentRejected(AssignmentIssue(
            "HEADCOUNT_MISMATCH",
            f"Ca {shift.code} đang có {headcount}/{shift.required_count} người. "
            f"Cần đúng {shift.required_count} người để công bố.",
            field="required_count", actual=str(headcount),
        ))

    _recheck_assignments(shift, assignments)
    from .staffing_services import staffing_publication_issues

    coverage_issues = staffing_publication_issues(shift, assignments)
    if coverage_issues:
        raise AssignmentRejected(*coverage_issues)
    _check_before_start(shift)
    pending = []
    if reopening:
        _record_initial_publication(shift)
        pending = [row for row in assignments if row.state == Assignment.State.PENDING]
        current_assignments(shift).update(state=Assignment.State.ACTIVE)

    shift.status = Shift.Status.PUBLISHED
    shift.published_by = actor
    shift.published_at = timezone.now()
    shift.save(update_fields=["status", "published_by", "published_at"])
    for row in pending:
        change = ShiftEvent.objects.create(
            shift=shift, assignment=row, kind=ShiftEvent.Kind.ASSIGNED, actor=actor, occurred_at=shift.published_at,
        )
        record_shift_change(change, [row.employee_id])
    kind = ShiftEvent.Kind.REPUBLISHED if reopening else ShiftEvent.Kind.PUBLISHED
    ShiftEvent.objects.create(shift=shift, kind=kind, actor=actor, occurred_at=shift.published_at)
    return shift


def shared_assignments():
    return Assignment.objects.filter(
        state=Assignment.State.ACTIVE, removed_at__isnull=True,
        employee__active=True, employee__user__is_active=True,
        shift__status=Shift.Status.PUBLISHED, shift__start_at__gt=timezone.now(),
    ).select_related("employee", "shift__branch", "shift__position").prefetch_related("shift__breaks")


def _swap_assignment(code):
    try:
        return Assignment.objects.select_related("employee", "shift").get(public_code__iexact=code.strip())
    except Assignment.DoesNotExist as error:
        raise PermissionDenied from error


def _check_swap_pair(a, b):
    if a.pk == b.pk or a.employee_id == b.employee_id:
        raise AssignmentRejected(AssignmentIssue("SWAP_SAME_EMPLOYEE", "Hai phân công phải thuộc hai nhân viên khác nhau."))
    if a.shift_id == b.shift_id:
        raise AssignmentRejected(AssignmentIssue("SWAP_SAME_SHIFT", "Hãy chọn hai ca khác nhau."))
    if a.shift.branch_id != b.shift.branch_id:
        raise AssignmentRejected(AssignmentIssue("SWAP_CROSS_BRANCH", "Chỉ hỗ trợ đổi ca trong cùng một chi nhánh."))
    if a.shift.position_id != b.shift.position_id:
        raise AssignmentRejected(AssignmentIssue("SWAP_DIFFERENT_POSITION", "Chỉ hỗ trợ đổi các ca cùng vị trí công việc."))
    if timezone.localtime(a.shift.start_at).isocalendar()[:2] != timezone.localtime(b.shift.start_at).isocalendar()[:2]:
        raise AssignmentRejected(AssignmentIssue("SWAP_DIFFERENT_WEEK", "Chỉ hỗ trợ đổi các ca trong cùng một tuần."))
    for row in (a, b):
        if row.shift.status != Shift.Status.PUBLISHED:
            raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_PUBLISHED", "Chỉ có thể đổi các ca đã công bố."))
        if (row.removed_at is not None or row.state != Assignment.State.ACTIVE
                or row.shift.status != Shift.Status.PUBLISHED or not row.employee.active):
            raise AssignmentRejected(AssignmentIssue("SWAP_UNAVAILABLE", "Phân công đã thay đổi hoặc ca chưa sẵn sàng đổi."))
        _check_before_start(row.shift)


@transaction.atomic
def share_assignment(actor, assignment_code, *, available):
    lock_schedule()
    assignment = _swap_assignment(assignment_code)
    if assignment.employee.user_id != actor.pk or not actor.is_active:
        raise PermissionDenied
    if available:
        _check_before_start(assignment.shift)
        if (assignment.state != Assignment.State.ACTIVE or assignment.removed_at is not None
                or assignment.shift.status != Shift.Status.PUBLISHED
                or evaluate_assignment(assignment.employee, assignment.shift).status != "OK"):
            raise AssignmentRejected(AssignmentIssue("SWAP_UNAVAILABLE", "Ca cần quản lý rà soát trước khi chia sẻ đổi."))
    assignment.swap_available = bool(available)
    assignment.save(update_fields=["swap_available"])
    return assignment


@transaction.atomic
def request_swap(actor, assignment_a_code, assignment_b_code):
    lock_schedule()
    try:
        a, b = _swap_assignment(assignment_a_code), _swap_assignment(assignment_b_code)
    except PermissionDenied as error:
        raise AssignmentRejected(AssignmentIssue(
            "ASSIGNMENT_NOT_FOUND", "Không tìm thấy mã phân công hợp lệ để đổi ca.",
        )) from error
    if a.employee.user_id != actor.pk or not actor.is_active:
        raise PermissionDenied
    _check_swap_pair(a, b)
    # Duplicate retries are harmless even if the recipient has since hidden the card.
    existing = SwapRequest.objects.filter(
        Q(assignment_a=a, assignment_b=b) | Q(assignment_a=b, assignment_b=a),
        status__in=[SwapRequest.Status.WAITING_PARTNER, SwapRequest.Status.PENDING],
    ).first()
    if existing:
        raise AssignmentRejected(AssignmentIssue("SWAP_DUPLICATE", "Hai ca này đã có đề nghị đang chờ xử lý."))
    if b.employee.user_id is None or not b.employee.user.is_active:
        raise AssignmentRejected(AssignmentIssue("SWAP_UNAVAILABLE", "Tài khoản đồng nghiệp hiện không hoạt động."))
    if not b.swap_available:
        raise AssignmentRejected(AssignmentIssue("SWAP_NOT_SHARED", "Ca vừa ngừng chia sẻ hoặc đã thay đổi."))
    return SwapRequest.objects.create(
        assignment_a=a, assignment_b=b, original_a_employee=a.employee,
        original_b_employee=b.employee, created_by=actor,
    )


def _check_swap_owners(swap):
    a, b = swap.assignment_a, swap.assignment_b
    if (a.employee_id != swap.original_a_employee_id or b.employee_id != swap.original_b_employee_id):
        raise AssignmentRejected(AssignmentIssue("SWAP_STALE", "Chủ ca đã thay đổi. Hãy từ chối đề nghị cũ và lập đề nghị mới."))
    _check_swap_pair(a, b)


@transaction.atomic
def respond_swap(actor, swap_id, *, accept):
    lock_schedule()
    swap = SwapRequest.objects.select_related(
        "original_b_employee", "assignment_a__employee", "assignment_b__employee",
        "assignment_a__shift", "assignment_b__shift",
    ).get(pk=swap_id)
    if swap.original_b_employee.user_id != actor.pk or not actor.is_active:
        raise PermissionDenied
    if swap.status != SwapRequest.Status.WAITING_PARTNER:
        return swap
    if accept:
        _check_swap_owners(swap)
    swap.partner_responded_by, swap.partner_responded_at = actor, timezone.now()
    swap.status = SwapRequest.Status.PENDING if accept else SwapRequest.Status.DECLINED
    swap.save(update_fields=["partner_responded_by", "partner_responded_at", "status"])
    return swap


def evaluate_swap(swap):
    _check_swap_owners(swap)
    a, b = swap.assignment_a, swap.assignment_b
    issues = []
    for source, target in ((a, b), (b, a)):
        if current_assignments(target.shift).filter(employee=source.employee).exists():
            issues.append(AssignmentIssue("DUPLICATE_ASSIGNMENT", "Một người đã được xếp ở ca muốn nhận."))
        issues.extend(evaluate_assignment(
            source.employee, target.shift, excluded_assignment_ids=(source.pk,),
            previous_work_days=_work_by_day(source.shift, timezone.get_default_timezone()),
        ).issues)
    return tuple(issues)


@transaction.atomic
def decide_swap(actor, swap_id, decision=None, *, approve=None, reason=""):
    if decision is not None:
        if decision not in {SwapRequest.Status.APPROVED, SwapRequest.Status.REJECTED}:
            raise ValidationError({"decision": "Quyết định đổi ca phải là APPROVED hoặc REJECTED."})
        selected = decision == SwapRequest.Status.APPROVED
        if approve is not None and approve != selected:
            raise ValidationError({"decision": "Hai quyết định đổi ca không khớp."})
        approve = selected
    if not isinstance(approve, bool):
        raise ValidationError({"decision": "Hãy chọn duyệt hoặc từ chối đổi ca."})
    lock_schedule()
    swap = SwapRequest.objects.select_related(
        "assignment_a__shift", "assignment_b__shift", "assignment_a__employee", "assignment_b__employee",
    ).get(pk=swap_id)
    branch_ids = {swap.assignment_a.shift.branch_id, swap.assignment_b.shift.branch_id}
    if not branch_ids.issubset(set(managed_branches(actor).values_list("pk", flat=True))):
        raise PermissionDenied
    require_independent_reviewer(
        actor,
        employee_ids=(swap.original_a_employee_id, swap.original_b_employee_id),
        participant_user_ids=(swap.created_by_id, swap.partner_responded_by_id),
    )
    if swap.status in {SwapRequest.Status.APPROVED, SwapRequest.Status.REJECTED, SwapRequest.Status.DECLINED}:
        return swap
    if swap.status != SwapRequest.Status.PENDING or swap.partner_responded_at is None:
        raise AssignmentRejected(AssignmentIssue("SWAP_PARTNER_REQUIRED", "Cần đối tác đồng ý trước khi quản lý quyết định."))
    if approve:
        from .models import LeaveRequest

        issues = evaluate_swap(swap)
        if issues:
            raise AssignmentRejected(*issues)
        a, b = swap.assignment_a, swap.assignment_b
        _check_before_start(a.shift)
        _check_before_start(b.shift)
        # Leave requests belong to the original employees, not the reassigned rows.
        LeaveRequest.objects.filter(
            assignment_id__in=(a.pk, b.pk),
            status=LeaveRequest.Status.PENDING,
        ).update(
            status=LeaveRequest.Status.CANCELLED,
            decided_by=actor,
            decided_at=timezone.now(),
            decision_reason="Phân công đã đổi người. Nếu cần nghỉ, hãy gửi đơn mới cho ca hiện tại.",
        )
        a.employee_id, b.employee_id = b.employee_id, a.employee_id
        a.swap_available = b.swap_available = False
        a.public_code = b.public_code = ""
        a.save(update_fields=["employee", "public_code", "swap_available"])
        b.save(update_fields=["employee", "public_code", "swap_available"])
        swap.status = SwapRequest.Status.APPROVED
        _refresh_published_assignments(employee_ids=[a.employee_id, b.employee_id], actor=actor)
    else:
        reason = reason.strip()
        if not reason or len(reason) > 500:
            raise ValidationError("Hãy ghi lý do từ chối từ 1 đến 500 ký tự.")
        swap.status = SwapRequest.Status.REJECTED
    swap.reason = "" if approve else reason
    swap.decided_by, swap.decided_at = actor, timezone.now()
    swap.save(update_fields=["status", "reason", "decided_by", "decided_at"])
    return swap


def classify_evidence_record(record, *, today=None):
    """Return (status_code, label, tone) for one evidence record."""
    today = today or timezone.localdate(timezone=timezone.get_default_timezone())
    if not record.evidence_type.active:
        return "ARCHIVED", "Chứng từ lịch sử, không còn yêu cầu mặc định", "neutral"
    if record.valid_from > today:
        return "NOT_YET_VALID", f"Chưa có hiệu lực (từ {record.valid_from:%d/%m/%Y})", "warning"
    type_code = record.evidence_type.code
    if type_code in IFSG_TYPES:
        issue = _ifsg_record_issue(record.employee, record, type_code, today)
        if issue:
            code = "NEED_DATA" if issue.code == "NEED_DATA" else "INVALID_EVIDENCE"
            return code, issue.message, "warning" if code == "NEED_DATA" else "danger"
    expiry = evidence_expiry(record, type_code)
    if expiry is None:
        if record.evidence_type.expiry_required:
            return "MISSING_EXPIRY", "Thiếu ngày hết hạn", "warning"
        return "VALID", "Vô thời hạn", "neutral"
    if expiry < today:
        return "EXPIRED", f"Đã hết hạn ({expiry:%d/%m/%Y})", "danger"
    days_left = (expiry - today).days
    if days_left <= EXPIRING_SOON_DAYS:
        return "EXPIRING_SOON", f"Sắp hết hạn (còn {days_left} ngày)", "warning"
    return "VALID", "Còn hiệu lực", "success"


def collect_evidence_alerts(employees_qs, *, today=None):
    """Choose the best currently applicable evidence, preserving gaps until renewal starts."""
    today = today or timezone.localdate(timezone=timezone.get_default_timezone())
    employees = list(employees_qs.filter(active=True).order_by("code"))
    if not employees:
        return []

    grouped = defaultdict(list)
    records = (
        Evidence.objects.filter(employee__in=employees, evidence_type__active=True)
        .select_related("employee", "evidence_type")
        .order_by("employee__code", "evidence_type__code", "-valid_from")
    )
    for record in records:
        grouped[(record.employee_id, record.evidence_type_id)].append(record)

    alerts = []
    for type_records in grouped.values():
        classified = [(record, classify_evidence_record(record, today=today)) for record in type_records]
        verified = [row for row in classified if row[1][0] in {"VALID", "EXPIRING_SOON", "EXPIRED"}]
        if verified:
            # Future or incomplete records cannot hide the expiry of verified evidence.
            best, (code, label, tone) = max(
                verified,
                key=lambda row: (evidence_expiry(row[0], row[0].evidence_type.code) or date.max, row[0].valid_from, row[0].pk),
            )
        else:
            started = [row for row in classified if row[0].valid_from <= today]
            if started:
                best, (code, label, tone) = max(started, key=lambda row: (row[0].valid_from, row[0].pk))
            else:
                best, (code, label, tone) = min(classified, key=lambda row: (row[0].valid_from, row[0].pk))
        if code != "VALID":
            alerts.append({
                "employee": best.employee,
                "record": best,
                "code": code,
                "label": label,
                "tone": tone,
            })
    alerts.sort(key=lambda item: (0 if item["code"] == "EXPIRED" else 1, item["employee"].code, item["record"].evidence_type.code))
    return alerts
