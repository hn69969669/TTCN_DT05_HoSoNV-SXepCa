from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.core import signing
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from .access import employees_at, managed_branches, managed_profiles, managed_shifts
from .models import (
    DRAFT_SCHEDULE_FIELDS, EMPLOYEE_PROFILE_FIELDS, EVIDENCE_DETAILS_FIELDS,
    Assignment, Branch, Employee, Evidence, ManagerBranch, PositionRequirement, Shift, SundayBaseline, SwapRequest,
)
from .schedule_lock import lock_schedule
from .state_tokens import (
    EMPLOYEE_STATE_SALT, EVIDENCE_STATE_SALT, SHIFT_STATE_SALT, SUNDAY_STATE_SALT,
    employee_state, evidence_state, shift_state, sunday_state,
)


DEMO_MAX_WORK_MINUTES = 480
DEMO_MIN_REST_MINUTES = 660
DEMO_MIN_SUNDAYS_OFF = 15
EXPIRING_SOON_DAYS = 30
MINUTE = timedelta(minutes=1)
DAY = timedelta(days=1)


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
    intervals = [(shift.start_at, shift.end_at)]
    if shift.break_start is not None:
        intervals = [(shift.start_at, shift.break_start), (shift.break_end, shift.end_at)]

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


def _evidence_issues(employee, shift, first_day, last_day):
    requirements = PositionRequirement.objects.filter(position_id=shift.position_id)
    requirements = requirements.select_related("evidence_type").order_by("evidence_type__code")
    evidence_by_type = defaultdict(list)
    records = Evidence.objects.filter(employee=employee, valid_from__lte=first_day)
    for record in records:
        evidence_by_type[record.evidence_type_id].append(record)

    for requirement in requirements:
        evidence_type = requirement.evidence_type
        code = evidence_type.code
        applicable = evidence_by_type[evidence_type.pk]
        expiries = [record.valid_until for record in applicable if record.valid_until is not None]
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
    start_at, end_at = shift.start_at.astimezone(UTC), shift.end_at.astimezone(UTC)
    rest_limit = DEMO_MIN_REST_MINUTES * MINUTE
    work_limit = DEMO_MAX_WORK_MINUTES * MINUTE
    # Include shifts that can affect either adjacent rest or a working date.
    window_start = min(start_at - rest_limit, local_midnight_utc(min(work_by_day), branch_timezone))
    window_end = max(end_at + rest_limit, local_midnight_utc(max(work_by_day) + DAY, branch_timezone))
    nearby = list(other_shifts.filter(start_at__lt=window_end, end_at__gt=window_start))
    spans = [(other.start_at.astimezone(UTC), other.end_at.astimezone(UTC)) for other in nearby]

    overlaps = any(other_start < end_at and start_at < other_end for other_start, other_end in spans)
    if overlaps:
        yield AssignmentIssue(
            "OVERLAP", f"Nhân viên {employee.code} đã có ca trùng giờ.", employee=employee.code,
        )

    previous_end = max((end for _, end in spans if end <= start_at), default=start_at - rest_limit)
    next_start = min((start for start, _ in spans if start >= end_at), default=end_at + rest_limit)
    shortest_rest = min(start_at - previous_end, next_start - end_at)
    if shortest_rest < rest_limit:
        actual = _format_minutes(shortest_rest)
        yield AssignmentIssue(
            "REST_SHORT",
            f"Khoảng nghỉ giữa hai ca của {employee.code} là {actual}. "
            f"Theo quy tắc demo, cần ít nhất {DEMO_MIN_REST_MINUTES} phút.",
            employee=employee.code, field="rest_minutes", actual=actual,
        )

    shift_work = sum(work_by_day.values(), timedelta())
    if shift_work > work_limit:
        actual = _format_minutes(shift_work)
        yield AssignmentIssue(
            "HOURS_EXCEEDED",
            f"Ca này có {actual} làm thực. "
            f"Theo quy tắc demo, tối đa {DEMO_MAX_WORK_MINUTES} phút mỗi ca.",
            employee=employee.code, field="shift_work_minutes", actual=actual,
        )

    # An overlapping schedule is already blocked and can double-count work.
    if overlaps:
        return

    daily_work = dict(work_by_day)
    for other in nearby:
        for day, duration in _work_by_day(other, branch_timezone).items():
            if day in daily_work:
                daily_work[day] += duration

    for day, duration in daily_work.items():
        if duration > work_limit and duration > work_by_day[day]:
            actual = _format_minutes(duration)
            yield AssignmentIssue(
                "HOURS_EXCEEDED",
                f"Tổng thời gian làm thực của {employee.code} ngày {day:%d/%m/%Y} là {actual}. "
                f"Theo quy tắc demo, tối đa {DEMO_MAX_WORK_MINUTES} phút mỗi ngày.",
                employee=employee.code, field="daily_work_minutes", actual=actual,
            )


def _sunday_issues(employee, affected_days, other_shifts, branch_timezone, *, projected_days=()):
    affected_sundays = {day for day in affected_days if day.weekday() == 6}
    for year in sorted({day.year for day in affected_sundays}):
        year_start, next_year = date(year, 1, 1), date(year + 1, 1, 1)
        first_sunday = year_start + timedelta(days=(6 - year_start.weekday()) % 7)
        sundays = {first_sunday + timedelta(days=offset) for offset in range(0, (next_year - first_sunday).days, 7)}
        baseline = dict(SundayBaseline.objects.filter(
            employee=employee, sunday_date__gte=year_start, sunday_date__lt=next_year,
        ).values_list("sunday_date", "worked_elsewhere"))

        missing = sundays - baseline.keys()
        if missing:
            first_missing = min(missing)
            yield AssignmentIssue(
                "SUNDAY_DATA_MISSING",
                f"Cần bổ sung lịch nền của {employee.code} cho {len(missing)} Chủ nhật năm {year}. "
                f"Ngày đầu tiên còn thiếu là {first_missing:%d/%m/%Y}. "
                "Bổ sung tại hồ sơ → Lịch nền Chủ nhật hoặc liên hệ quản lý chi nhánh chính.",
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

        days_off = len(sundays - worked)
        if days_off < DEMO_MIN_SUNDAYS_OFF:
            yield AssignmentIssue(
                "SUNDAY_QUOTA",
                f"Lịch dự kiến của {employee.code} còn {days_off} Chủ nhật nghỉ trong năm {year}. "
                f"Theo quy tắc demo, cần ít nhất {DEMO_MIN_SUNDAYS_OFF} Chủ nhật nghỉ mỗi năm.",
                employee=employee.code, field="sundays_off", actual=str(days_off),
            )


def _other_shifts(employee, shift, *, exclude_shift_ids=()):
    return Shift.objects.filter(assignment__employee=employee).exclude(pk__in={shift.pk, *exclude_shift_ids})


def evaluate_assignment(employee, shift, *, previous_work_days=(), exclude_shift_ids=()):
    """Check the candidate against the projected schedule in all branches."""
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
    other_shifts = _other_shifts(employee, shift, exclude_shift_ids=exclude_shift_ids)
    issues.extend(_evidence_issues(employee, shift, first_day, max(work_by_day)))
    issues.extend(_work_and_rest_issues(employee, shift, work_by_day, other_shifts, branch_timezone))
    issues.extend(_sunday_issues(
        employee, work_by_day.keys() | set(previous_work_days), other_shifts, branch_timezone,
        projected_days=work_by_day,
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
        return managed_profiles(actor).get(pk=employee_id)
    except Employee.DoesNotExist as error:
        raise PermissionDenied from error


def _check_profile_edit_state(expected_state, current_state, *, salt, message, code):
    try:
        opened_state = signing.loads(expected_state, salt=salt)
    except (signing.BadSignature, TypeError, ValueError):
        opened_state = None
    if opened_state != current_state:
        raise ValidationError(message, code=code)


@transaction.atomic
def save_employee(actor, *, code, display_name, home_branch, started_on, active, workplaces,
                  employee_id=None, expected_state=None):
    """Save a profile and its eligible branches in one schedule transaction."""
    lock_schedule()
    if not managed_branches(actor).filter(pk=home_branch.pk).exists():
        raise PermissionDenied

    employee = Employee(code=code) if employee_id is None else _managed_employee_for_write(actor, employee_id)
    if employee_id is not None:
        _check_profile_edit_state(
            expected_state, employee_state(employee), salt=EMPLOYEE_STATE_SALT,
            message="Hồ sơ đã thay đổi hoặc biểu mẫu không còn hợp lệ. Hãy tải lại và đối chiếu trước khi lưu.",
            code="EMPLOYEE_EDIT_CONFLICT",
        )
    employee.display_name = display_name
    employee.home_branch = home_branch
    employee.started_on = started_on
    employee.active = active
    employee.full_clean()
    employee.save(update_fields=EMPLOYEE_PROFILE_FIELDS if employee_id is not None else None)

    branch_ids = {branch.pk for branch in workplaces} | {home_branch.pk}
    employee.employeebranch_set.exclude(branch_id__in=branch_ids).delete()
    for branch_id in sorted(branch_ids):
        employee.employeebranch_set.get_or_create(branch_id=branch_id)
    return employee


@transaction.atomic
def save_evidence(actor, employee_id, *, evidence_type, issued_on, valid_from, valid_until, reference,
                  evidence_id=None, expected_state=None):
    """Record verified evidence or correct an existing record for the same employee."""
    lock_schedule()
    employee = _managed_employee_for_write(actor, employee_id)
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
    evidence.verified_by = actor
    evidence.full_clean()
    evidence.save(update_fields=(*EVIDENCE_DETAILS_FIELDS, "verified_by") if evidence_id is not None else None)
    return evidence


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
    if opened_state != sunday_state(employee.pk, year, records):
        raise ValidationError("Lịch nền đã thay đổi hoặc biểu mẫu không hợp lệ. Hãy tải lại trước khi lưu.")
    for day, worked in days.items():
        if not isinstance(day, date) or day.year != year or day.weekday() != 6:
            raise ValidationError("Lịch nền chỉ nhận ngày Chủ nhật thuộc năm đang chọn.")
        if worked is not None and not isinstance(worked, bool):
            raise ValidationError("Hãy chọn có làm, không làm hoặc chưa có thông tin.")
    for day, worked in days.items():
        lookup = {"employee": employee, "sunday_date": day}
        if worked is None:
            SundayBaseline.objects.filter(**lookup).delete()
        else:
            SundayBaseline.objects.update_or_create(**lookup, defaults={"worked_elsewhere": worked})
    return employee


@transaction.atomic
def configure_account(actor, username, *, employee_code=None, branch_codes=None):
    """Technical setup only: link one employee or replace a manager's branch scope."""
    lock_schedule()
    users = get_user_model().objects
    if not users.filter(pk=actor.pk, is_active=True, is_superuser=True).exists():
        raise PermissionDenied("Chỉ quản trị kỹ thuật đang hoạt động được gắn tài khoản.")
    if Employee.objects.filter(user_id=actor.pk).exists() or ManagerBranch.objects.filter(user_id=actor.pk).exists():
        raise PermissionDenied("Dùng tài khoản quản trị kỹ thuật riêng, không gắn vai trò nghiệp vụ.")
    if (employee_code is None) == (branch_codes is None):
        raise ValidationError("Chọn gắn hồ sơ hoặc cấp phạm vi chi nhánh.")
    try:
        user = users.get(username=username, is_active=True, is_staff=False, is_superuser=False)
    except get_user_model().DoesNotExist as error:
        raise ValidationError("Cần tài khoản nghiệp vụ đang hoạt động, không có quyền staff/superuser.") from error
    if employee_code is not None:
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
        branches = list(Branch.objects.filter(code__in=branch_codes))
        if {branch.code for branch in branches} != branch_codes:
            raise ValidationError("Có mã chi nhánh không tồn tại. Phạm vi cũ được giữ nguyên.")
        ManagerBranch.objects.filter(user=user).exclude(branch__in=branches).delete()
        for branch in branches:
            ManagerBranch.objects.get_or_create(user=user, branch=branch)
    return user


@transaction.atomic
def create_shift(actor, *, code, branch, position, start_at, end_at, required_count, break_start=None, break_end=None):
    """Create a draft from the supplied schedule fields."""
    lock_schedule()
    if not managed_branches(actor).filter(pk=branch.pk).exists():
        raise PermissionDenied

    shift = Shift(
        code=code, branch=branch, position=position, start_at=start_at, end_at=end_at,
        break_start=break_start, break_end=break_end, required_count=required_count,
    )
    shift.full_clean()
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


def published_shift_review(shift, assignments):
    """Report the current eligibility issues for an upcoming published shift."""
    if shift.status == Shift.Status.PUBLISHED and shift.start_at > timezone.now():
        return _assignment_issues(shift, assignments)
    return ()


@transaction.atomic
def edit_shift(actor, shift_code, *, expected_state, start_at, end_at, required_count, break_start=None, break_end=None):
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
            "break_end": "kết thúc nghỉ", "required_count": "số người cần",
        }
        changed = [label for field, label in labels.items()
                   if isinstance(opened_state, dict) and opened_state.get(field) != current_state[field]]
        details = " Trường đã thay đổi: " + ", ".join(changed) + "." if changed else ""
        raise AssignmentRejected(AssignmentIssue(
            "SHIFT_EDIT_CONFLICT",
            "Ca đã thay đổi hoặc biểu mẫu không còn hợp lệ." + details
            + " Hãy tải lại biểu mẫu và đối chiếu trước khi lưu lại.",
        ))

    assignments = list(shift.assignment_set.select_related("employee").order_by("employee__code"))
    previous_work_days = _work_by_day(shift, timezone.get_default_timezone()).keys() if assignments else ()
    shift.start_at, shift.end_at = start_at, end_at
    shift.break_start, shift.break_end = break_start, break_end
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
    return shift


@transaction.atomic
def assign_employee(actor, shift_code, employee_code):
    """Add one person to a draft shift, returning the assignment and new headcount."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status != Shift.Status.DRAFT:
        raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_DRAFT", "Chỉ có thể phân công vào ca nháp."))

    try:
        employee = employees_at(shift.branch_id).get(code=employee_code)
    except Employee.DoesNotExist:
        raise AssignmentRejected(BRANCH_NOT_ALLOWED) from None

    assignments = shift.assignment_set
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

    assignment = assignments.create(employee=employee, public_code=f"{shift.code}-{employee.code}")
    return assignment, headcount + 1


@transaction.atomic
def remove_assignment(actor, shift_code, assignment_id):
    """Remove the selected draft assignment and return the remaining count."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status != Shift.Status.DRAFT:
        raise AssignmentRejected(AssignmentIssue("SHIFT_NOT_DRAFT", "Chỉ có thể bỏ phân công ở ca nháp."))

    assignments = shift.assignment_set
    try:
        assignment = assignments.select_related("employee").get(pk=assignment_id)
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
    if issues:
        raise AssignmentRejected(*issues)

    try:
        assignment.delete()
    except ProtectedError:
        raise AssignmentRejected(AssignmentIssue(
            "ASSIGNMENT_IN_USE", "Phân công này đang gắn với một đơn đổi ca.",
        )) from None
    return assignment, assignments.count()


@transaction.atomic
def publish_shift(actor, shift_code):
    """Recheck a full draft and store its publication once."""
    shift = _lock_managed_shift(actor, shift_code)
    if shift.status == Shift.Status.PUBLISHED:
        return shift

    assignments = list(shift.assignment_set.select_related("employee").order_by("employee__code"))
    headcount = len(assignments)
    if headcount != shift.required_count:
        raise AssignmentRejected(AssignmentIssue(
            "HEADCOUNT_MISMATCH",
            f"Ca {shift.code} đang có {headcount}/{shift.required_count} người. "
            f"Cần đúng {shift.required_count} người để công bố.",
            field="required_count", actual=str(headcount),
        ))

    _recheck_assignments(shift, assignments)

    shift.status = Shift.Status.PUBLISHED
    shift.published_by = actor
    shift.published_at = timezone.now()
    shift.save(update_fields=["status", "published_by", "published_at"])
    return shift


@transaction.atomic
def request_swap(actor, assignment_a_code, assignment_b_code):
    """Create a pending intra-branch swap request for two future published assignments."""
    lock_schedule()
    if not getattr(actor, "is_active", False):
        raise PermissionDenied("Tài khoản không hoạt động.")
    try:
        actor_employee = Employee.objects.get(user=actor, active=True)
    except Employee.DoesNotExist as error:
        raise PermissionDenied("Chỉ nhân viên đang hoạt động mới có thể gửi đơn đổi ca.") from error

    code_a = assignment_a_code.strip()
    code_b = assignment_b_code.strip()
    assignment_a = Assignment.objects.select_related("shift", "shift__branch", "employee").filter(
        public_code__iexact=code_a,
    ).first()
    assignment_b = Assignment.objects.select_related("shift", "shift__branch", "employee").filter(
        public_code__iexact=code_b,
    ).first()
    if assignment_a is None or assignment_b is None:
        raise AssignmentRejected(AssignmentIssue(
            "ASSIGNMENT_NOT_FOUND", "Không tìm thấy mã phân công hợp lệ để đổi ca.",
        ))
    if assignment_a.employee_id != actor_employee.pk:
        raise PermissionDenied("Bạn chỉ có thể đề nghị đổi phân công của chính mình.")
    if assignment_a.pk == assignment_b.pk or assignment_a.employee_id == assignment_b.employee_id:
        raise AssignmentRejected(AssignmentIssue(
            "SWAP_SAME_EMPLOYEE", "Hai phân công đổi ca phải thuộc về hai nhân viên khác nhau.",
        ))

    shift_a, shift_b = assignment_a.shift, assignment_b.shift
    if shift_a.status != Shift.Status.PUBLISHED or shift_b.status != Shift.Status.PUBLISHED:
        raise AssignmentRejected(AssignmentIssue(
            "SHIFT_NOT_PUBLISHED", "Chỉ có thể đổi các ca đã công bố.",
        ))
    if shift_a.branch_id != shift_b.branch_id:
        raise AssignmentRejected(AssignmentIssue(
            "SWAP_CROSS_BRANCH", "Chỉ hỗ trợ đổi ca nội bộ trong cùng một chi nhánh.",
        ))
    if shift_a.pk == shift_b.pk:
        raise AssignmentRejected(AssignmentIssue(
            "SWAP_SAME_SHIFT", "Hai phân công phải thuộc hai ca khác nhau.",
        ))

    now = timezone.now()
    if shift_a.start_at <= now or shift_b.start_at <= now:
        raise AssignmentRejected(AssignmentIssue(
            "SHIFT_ALREADY_STARTED", "Chỉ có thể đổi các ca chưa bắt đầu ở tương lai.",
        ))

    duplicate_pending = SwapRequest.objects.filter(status=SwapRequest.Status.PENDING).filter(
        Q(assignment_a=assignment_a, assignment_b=assignment_b)
        | Q(assignment_a=assignment_b, assignment_b=assignment_a)
    ).exists()
    if duplicate_pending:
        raise AssignmentRejected(AssignmentIssue(
            "SWAP_DUPLICATE", "Đã có đơn đổi ca đang chờ duyệt cho cặp phân công này.",
        ))

    swap = SwapRequest(
        assignment_a=assignment_a,
        assignment_b=assignment_b,
        original_a_employee=assignment_a.employee,
        original_b_employee=assignment_b.employee,
        created_by=actor,
        status=SwapRequest.Status.PENDING,
    )
    swap.full_clean()
    swap.save()
    return swap


@transaction.atomic
def decide_swap(actor, swap_id, decision, *, reason=""):
    """Approve or reject a swap request atomically under the schedule gate."""
    lock_schedule()
    if decision not in (SwapRequest.Status.APPROVED, SwapRequest.Status.REJECTED):
        raise ValidationError({"decision": "Quyết định đổi ca phải là APPROVED hoặc REJECTED."})

    try:
        swap = SwapRequest.objects.select_related(
            "assignment_a",
            "assignment_a__shift",
            "assignment_a__employee",
            "assignment_b",
            "assignment_b__shift",
            "assignment_b__employee",
            "original_a_employee",
            "original_b_employee",
        ).get(pk=swap_id)
    except SwapRequest.DoesNotExist as error:
        raise PermissionDenied from error

    managed_ids = set(managed_branches(actor).values_list("pk", flat=True))
    assignment_a, assignment_b = swap.assignment_a, swap.assignment_b
    shift_a, shift_b = assignment_a.shift, assignment_b.shift
    if shift_a.branch_id not in managed_ids or shift_b.branch_id not in managed_ids:
        raise PermissionDenied("Bạn không có quyền duyệt đơn đổi ca của chi nhánh này.")

    if swap.status != SwapRequest.Status.PENDING:
        return swap

    cleaned_reason = (reason or "").strip()
    now = timezone.now()
    if decision == SwapRequest.Status.REJECTED:
        if not cleaned_reason:
            raise ValidationError({"reason": "Vui lòng nhập lý do khi từ chối đơn đổi ca."})
        swap.status = SwapRequest.Status.REJECTED
        swap.reason = cleaned_reason
        swap.decided_by = actor
        swap.decided_at = now
        swap.full_clean()
        swap.save(update_fields=["status", "reason", "decided_by", "decided_at"])
        return swap

    if shift_a.status != Shift.Status.PUBLISHED or shift_b.status != Shift.Status.PUBLISHED:
        raise AssignmentRejected(AssignmentIssue(
            "SHIFT_NOT_PUBLISHED", "Chỉ có thể duyệt đổi các ca đã công bố.",
        ))
    if shift_a.start_at <= now or shift_b.start_at <= now:
        raise AssignmentRejected(AssignmentIssue(
            "SHIFT_ALREADY_STARTED", "Không thể duyệt đổi ca đã bắt đầu.",
        ))

    if (
        assignment_a.employee_id != swap.original_a_employee_id
        or assignment_b.employee_id != swap.original_b_employee_id
    ):
        raise AssignmentRejected(AssignmentIssue(
            "SWAP_STALE",
            "Lịch phân công đã thay đổi kể từ lúc gửi đơn. Hãy từ chối đơn này và lập đơn mới.",
        ))

    employee_a, employee_b = assignment_a.employee, assignment_b.employee
    if Assignment.objects.filter(shift=shift_b, employee=employee_a).exclude(pk=assignment_b.pk).exists():
        raise AssignmentRejected(AssignmentIssue(
            "DUPLICATE_ASSIGNMENT", f"{employee_a.code} đã được phân công vào ca {shift_b.code}.",
        ))
    if Assignment.objects.filter(shift=shift_a, employee=employee_b).exclude(pk=assignment_a.pk).exists():
        raise AssignmentRejected(AssignmentIssue(
            "DUPLICATE_ASSIGNMENT", f"{employee_b.code} đã được phân công vào ca {shift_a.code}.",
        ))

    branch_timezone = timezone.get_default_timezone()
    eval_a = evaluate_assignment(
        employee_a,
        shift_b,
        previous_work_days=_work_by_day(shift_a, branch_timezone).keys(),
        exclude_shift_ids=(shift_a.pk,),
    )
    eval_b = evaluate_assignment(
        employee_b,
        shift_a,
        previous_work_days=_work_by_day(shift_b, branch_timezone).keys(),
        exclude_shift_ids=(shift_b.pk,),
    )
    issues = (*eval_a.issues, *eval_b.issues)
    if issues:
        raise AssignmentRejected(*issues)

    assignment_a.employee = employee_b
    assignment_a.public_code = f"{shift_a.code}-{employee_b.code}"
    assignment_a.save(update_fields=["employee", "public_code"])
    assignment_b.employee = employee_a
    assignment_b.public_code = f"{shift_b.code}-{employee_a.code}"
    assignment_b.save(update_fields=["employee", "public_code"])

    swap.status = SwapRequest.Status.APPROVED
    swap.reason = cleaned_reason
    swap.decided_by = actor
    swap.decided_at = now
    swap.full_clean()
    swap.save(update_fields=["status", "reason", "decided_by", "decided_at"])
    return swap


def classify_evidence_record(record, *, today=None):
    """Return (status_code, label, tone) for one evidence record."""
    today = today or timezone.localdate(timezone=timezone.get_default_timezone())
    if record.valid_until is None:
        if record.evidence_type.expiry_required:
            return "MISSING_EXPIRY", "Thiếu ngày hết hạn", "warning"
        return "VALID", "Vô thời hạn", "neutral"
    if record.valid_until < today:
        return "EXPIRED", f"Đã hết hạn ({record.valid_until:%d/%m/%Y})", "danger"
    days_left = (record.valid_until - today).days
    if days_left <= EXPIRING_SOON_DAYS:
        return "EXPIRING_SOON", f"Sắp hết hạn (còn {days_left} ngày)", "warning"
    return "VALID", "Còn hiệu lực", "success"


def collect_evidence_alerts(employees_qs, *, today=None):
    """Collect active-type expired/expiring evidence alerts per employee."""
    today = today or timezone.localdate(timezone=timezone.get_default_timezone())
    soon_cutoff = today + timedelta(days=EXPIRING_SOON_DAYS)
    employees = list(employees_qs.filter(active=True).order_by("code"))
    if not employees:
        return []

    grouped = defaultdict(list)
    records = (
        Evidence.objects.filter(employee__in=employees)
        .select_related("employee", "evidence_type")
        .order_by("employee__code", "evidence_type__code", "-valid_from")
    )
    for record in records:
        grouped[(record.employee_id, record.evidence_type_id)].append(record)

    alerts = []
    for (_, _), type_records in grouped.items():
        # Skip if another record of the same type already covers beyond the warning window.
        has_healthy = any(
            (r.valid_until is not None and r.valid_until > soon_cutoff)
            or (r.valid_until is None and not r.evidence_type.expiry_required)
            for r in type_records
        )
        if has_healthy:
            continue
        best = max(
            type_records,
            key=lambda r: (r.valid_until is not None, r.valid_until or date.min, r.valid_from),
        )
        code, label, tone = classify_evidence_record(best, today=today)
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
