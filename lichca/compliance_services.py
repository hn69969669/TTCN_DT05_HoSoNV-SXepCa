"""Scoped writers for HR policy/history and employee open-shift applications."""

import json

from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .access import employees_at, managed_branches, managed_profiles, managed_shifts, require_independent_reviewer
from .models import AveragingPeriod, Branch, CompensationDebt, EvidenceType, ExternalWork, OpenShiftClaim, PositionRequirement, ProtectedRest, Shift
from .schedule_lock import lock_schedule


RECORDS = {"average": AveragingPeriod, "external": ExternalWork, "rest": ProtectedRest}
SALT = "lichca.compliance-state"


def snapshot(employee):
    values = {"employee": employee.pk, "home": employee.home_branch_id,
              "profile": [str(employee.date_of_birth), employee.night_worker, employee.food_qualification_reference, employee.tariff_reference,
                          str(employee.minor_evening_from), str(employee.minor_evening_until), employee.minor_evening_reference]}
    for key, model in RECORDS.items():
        values[key] = list(model.objects.filter(employee=employee).order_by("pk").values())
    return json.loads(json.dumps(values, default=str, sort_keys=True))


def record_token(employee):
    return signing.dumps(snapshot(employee), salt=SALT, compress=True)


def verify_state(token, current):
    try:
        opened = signing.loads(token, salt=SALT)
    except (signing.BadSignature, TypeError, ValueError):
        opened = None
    if opened != current:
        raise ValidationError("Dữ liệu đã thay đổi hoặc biểu mẫu không hợp lệ. Hãy tải lại để đối chiếu.", code="COMPLIANCE_CONFLICT")


@transaction.atomic
def save_record(actor, employee_id, kind, data, *, expected_state, record_id=None, delete=False):
    from .services import _refresh_published_assignments
    lock_schedule()
    employee = managed_profiles(actor).filter(pk=employee_id).first()
    if employee is None or kind not in RECORDS:
        raise PermissionDenied
    verify_state(expected_state, snapshot(employee))
    model = RECORDS[kind]
    if record_id is not None:
        record = model.objects.filter(pk=record_id, employee=employee).first()
        if record is None:
            raise PermissionDenied
    else:
        record = model(employee=employee)
    if delete:
        if record.pk is None:
            raise ValidationError("Không tìm thấy dữ liệu để gỡ.")
        if kind == "rest":
            CompensationDebt.objects.filter(rest=record).update(rest=None, status="OPEN")
        record.delete()
    else:
        allowed = {field.name for field in model._meta.fields} - {"id", "employee", "verified_by"}
        if set(data) - allowed:
            raise ValidationError("Có trường dữ liệu không được phép.")
        for field, value in data.items():
            setattr(record, field, value)
        record.verified_by = actor
        record.full_clean()
        if kind == "rest":
            from .compliance_rules import current_schedule
            if any(row.start_at < record.end_at and row.end_at > record.start_at for row in current_schedule(employee)):
                raise ValidationError("Khoảng nghỉ bù còn giao với lịch làm trong hoặc ngoài doanh nghiệp. Hãy xử lý lịch trước.")
        record.save()
    _refresh_published_assignments(employee_ids=[employee.pk], actor=actor)
    return record


def branch_state(branch):
    return json.loads(json.dumps(Branch.objects.filter(pk=branch.pk).values().get(), default=str, sort_keys=True))


def branch_token(branch):
    return signing.dumps(branch_state(branch), salt=SALT, compress=True)


@transaction.atomic
def save_branch_policy(actor, branch_id, data, *, expected_state):
    from .services import _refresh_published_assignments
    lock_schedule()
    branch = managed_branches(actor).filter(pk=branch_id).first()
    if branch is None:
        raise PermissionDenied
    verify_state(expected_state, branch_state(branch))
    allowed = {"federal_state", "restaurant_rest_exception", "bakery", "local_corpus_christi", "local_assumption", "augsburg_peace", "sunday_minimum", "tariff_reference"}
    if set(data) - allowed:
        raise ValidationError("Có trường cấu hình không được phép.")
    for field, value in data.items():
        setattr(branch, field, value)
    branch.full_clean()
    branch.save(update_fields=allowed)
    _refresh_published_assignments(actor=actor)
    return branch


def catalog_state(actor):
    rows = list(EvidenceType.objects.filter(branch__in=managed_branches(actor)).order_by("pk").values())
    requirements = list(PositionRequirement.objects.filter(evidence_type__branch__in=managed_branches(actor)).order_by("pk").values())
    return json.loads(json.dumps({"rows": rows, "requirements": requirements}, default=str, sort_keys=True))


def catalog_token(actor):
    return signing.dumps(catalog_state(actor), salt=SALT, compress=True)


@transaction.atomic
def save_custom_type(actor, data, positions, *, expected_state, type_id=None):
    from .services import _refresh_published_assignments
    lock_schedule()
    verify_state(expected_state, catalog_state(actor))
    branch = data.get("branch")
    if branch is None or not managed_branches(actor).filter(pk=branch.pk).exists():
        raise PermissionDenied
    if type_id is None:
        record = EvidenceType(is_custom=True)
    else:
        record = EvidenceType.objects.filter(pk=type_id, is_custom=True, branch__in=managed_branches(actor)).first()
        if record is None:
            raise PermissionDenied
    if data.get("code") in {"IFSG_DAU", "IFSG_NHAC", "LMHV_SCHULUNG"}:
        raise ValidationError("Không sửa định nghĩa chứng từ chuẩn qua mục tùy chọn.")
    for field in ("code", "name", "category", "expiry_required", "active"):
        if field in data:
            setattr(record, field, data[field])
    record.branch = branch
    record.full_clean()
    record.save()
    ids = {position.pk for position in positions}
    PositionRequirement.objects.filter(evidence_type=record).exclude(position_id__in=ids).delete()
    for position_id in sorted(ids):
        PositionRequirement.objects.get_or_create(evidence_type=record, position_id=position_id)
    _refresh_published_assignments(actor=actor)
    return record


@transaction.atomic
def claim_open_shift(actor, shift_id):
    from .profile_services import own_employee
    from .services import AssignmentIssue, AssignmentRejected, current_assignments, evaluate_assignment
    lock_schedule()
    employee = own_employee(actor)
    shift = Shift.objects.filter(pk=shift_id, branch__in=employee.employeebranch_set.values("branch_id")).first()
    if shift is None:
        raise PermissionDenied
    existing = OpenShiftClaim.objects.filter(employee=employee, shift=shift, status="PENDING").first()
    if existing:
        return existing
    if shift.status != Shift.Status.OPEN or shift.start_at <= timezone.now():
        raise AssignmentRejected(AssignmentIssue("OPEN_SHIFT_UNAVAILABLE", "Ca không còn mở để đăng ký."))
    if current_assignments(shift).count() >= shift.required_count or current_assignments(shift).filter(employee=employee).exists():
        raise AssignmentRejected(AssignmentIssue("CAPACITY_FULL", "Ca đã đủ người hoặc bạn đã được xếp."))
    evaluation = evaluate_assignment(employee, shift)
    if evaluation.status != "OK":
        raise AssignmentRejected(*evaluation.issues)
    return OpenShiftClaim.objects.create(employee=employee, shift=shift)


@transaction.atomic
def decide_open_claim(actor, claim_id, *, approve, reason=""):
    from .services import assign_employee
    lock_schedule()
    claim = OpenShiftClaim.objects.select_related("shift", "employee").filter(pk=claim_id, shift__in=managed_shifts(actor)).first()
    if claim is None:
        raise PermissionDenied
    require_independent_reviewer(actor, employee_ids=(claim.employee_id,))
    if type(approve) is not bool:
        raise ValidationError("Hãy chọn đồng ý hoặc từ chối.")
    if claim.status != "PENDING":
        return claim
    if approve:
        if claim.shift.status != Shift.Status.OPEN:
            raise ValidationError("Ca không còn ở trạng thái mở.")
        assign_employee(actor, claim.shift.code, claim.employee.code)
    elif not 1 <= len(reason.strip()) <= 500:
        raise ValidationError("Cần lý do từ chối từ 1 đến 500 ký tự.")
    claim.status = "APPROVED" if approve else "REJECTED"
    claim.reason = "" if approve else reason.strip()
    claim.decided_by, claim.decided_at = actor, timezone.now()
    claim.save(update_fields=["status", "reason", "decided_by", "decided_at"])
    return claim
