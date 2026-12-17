"""Employee self service and one-person, home-branch evidence review."""

from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .access import require_independent_reviewer, reviewable_submissions
from .legal_rules import IFSG_INITIAL, IFSG_REFRESHER
from .models import Employee, Evidence, EvidenceSubmission, EvidenceType
from .private_files import validate_attachment
from .schedule_lock import lock_schedule
from .services import _check_profile_edit_state, _save_verified_evidence
from .state_tokens import employee_state, evidence_state


CONTACT_SALT = "lichca.contact"
SUBMISSION_SALT = "lichca.submission"
REVIEW_SALT = "lichca.evidence-review"
SUBMISSION_FIELDS = ("evidence_type", "issued_on", "valid_from", "valid_until", "reference", "issuer_name")


def own_employee(actor):
    try:
        return Employee.objects.select_related("home_branch").get(user_id=actor.pk, user__is_active=True)
    except Employee.DoesNotExist as error:
        raise PermissionDenied from error


def contact_token(employee):
    return signing.dumps(contact_state(employee), salt=CONTACT_SALT)


def contact_state(employee):
    return {"id": employee.pk, "user": employee.user_id, "phone": employee.phone, "contact_email": employee.contact_email}


@transaction.atomic
def save_contact(actor, *, phone, contact_email, expected_state):
    lock_schedule()
    employee = own_employee(actor)
    _check_profile_edit_state(expected_state, contact_state(employee), salt=CONTACT_SALT,
                             message="Thông tin liên hệ đã thay đổi. Hãy tải lại trước khi lưu.", code="CONTACT_CONFLICT")
    employee.phone, employee.contact_email = phone.strip(), contact_email.strip()
    employee.full_clean()
    employee.save(update_fields=["phone", "contact_email"])
    return employee


def submission_token(employee, *, renewal_of=None, previous_submission=None):
    return signing.dumps({"employee": employee.pk, "user": employee.user_id,
                          "renewal": renewal_of, "previous": previous_submission}, salt=SUBMISSION_SALT)


def review_state(submission):
    values = {}
    for field in ("id", "employee_id", "evidence_type_id", "issued_on", "valid_from", "valid_until", "reference",
                  "issuer_name", "renewal_of_id", "previous_submission_id", "status", "submitted_by_id",
                  "submitted_at", "decided_by_id", "decided_at", "approved_evidence_id", "reason"):
        value = getattr(submission, field)
        values[field] = value.isoformat() if hasattr(value, "isoformat") else value
    values["attachment"] = submission.attachment.name
    values["profile"] = employee_state(submission.employee)
    values["user"] = submission.employee.user_id
    values["evidence"] = [evidence_state(row) for row in submission.employee.evidence_set.order_by("pk")]
    evidence_type = EvidenceType.objects.get(pk=submission.evidence_type_id)
    values["type"] = [evidence_type.code, evidence_type.category, evidence_type.expiry_required]
    return values


def review_token(submission):
    return signing.dumps(review_state(submission), salt=REVIEW_SALT, compress=True)


def submit_evidence(actor, *, expected_state, attachment=None, **data):
    """Keep self declarations separate. A file is optional and never grants approval."""
    stored_file = None
    try:
        with transaction.atomic():
            lock_schedule()
            employee = own_employee(actor)
            try:
                state = signing.loads(expected_state, salt=SUBMISSION_SALT)
            except (signing.BadSignature, TypeError, ValueError):
                state = {}
            if not isinstance(state, dict) or state.get("employee") != employee.pk or state.get("user") != actor.pk:
                raise ValidationError("Biểu mẫu không còn hợp lệ. Hãy mở lại từ Hồ sơ của tôi.", code="SUBMISSION_CONFLICT")
            renewal = None
            if state.get("renewal"):
                try:
                    renewal = employee.evidence_set.get(pk=state["renewal"])
                except Evidence.DoesNotExist as error:
                    raise PermissionDenied from error
            previous = None
            if state.get("previous"):
                previous = employee.evidence_submissions.filter(pk=state["previous"], status=EvidenceSubmission.Status.RETURNED).first()
                if previous is None or EvidenceSubmission.objects.filter(previous_submission=previous).exists():
                    raise ValidationError("Yêu cầu đã được gửi lại. Hãy xem trạng thái mới trong hồ sơ.", code="SUBMISSION_CONFLICT")
                renewal = previous.renewal_of
            values = {name: data[name] for name in SUBMISSION_FIELDS}
            from .models import EvidenceType
            evidence_type = EvidenceType.objects.get(pk=values["evidence_type"].pk)
            if not evidence_type.active or evidence_type.branch_id and not employee.employeebranch_set.filter(branch_id=evidence_type.branch_id).exists():
                raise ValidationError({"evidence_type": "Loại chứng từ không còn áp dụng cho phạm vi của bạn."})
            values["evidence_type"] = evidence_type
            # Re-read the catalog after the lock, including expiry/category changes.
            values["evidence_type"] = EvidenceType.objects.get(pk=values["evidence_type"].pk)
            submission = EvidenceSubmission(employee=employee, submitted_by=actor, renewal_of=renewal,
                                            previous_submission=previous, **values)
            if Evidence.objects.filter(reference=submission.reference).exists():
                raise ValidationError({"reference": "Mã chứng từ này đã được sử dụng. Gia hạn cần mã mới."})
            submission.full_clean()
            if attachment:
                validate_attachment(attachment)
                submission.attachment.save(attachment.name, attachment, save=False)
                stored_file = submission.attachment
            elif previous and previous.attachment:
                submission.attachment.name = previous.attachment.name
            submission.save()
            return submission
    except Exception:
        if stored_file:
            stored_file.storage.delete(stored_file.name)
        raise


@transaction.atomic
def decide_evidence(actor, submission_id, *, action, expected_state, reason="", issuer_kind="", participation_documented=False):
    lock_schedule()
    try:
        submission = reviewable_submissions(actor).select_related("employee", "evidence_type").get(pk=submission_id)
    except EvidenceSubmission.DoesNotExist as error:
        raise PermissionDenied from error
    require_independent_reviewer(
        actor, employee_ids=(submission.employee_id,), participant_user_ids=(submission.submitted_by_id,),
    )
    if submission.status != EvidenceSubmission.Status.PENDING:
        raise ValidationError("Yêu cầu đã được xử lý. Hãy xem kết quả mới nhất.", code="SUBMISSION_ALREADY_DECIDED")
    _check_profile_edit_state(
        expected_state, review_state(submission), salt=REVIEW_SALT,
        message="Yêu cầu hoặc hồ sơ đối chiếu đã thay đổi. Hãy tải lại trước khi quyết định.", code="REVIEW_CONFLICT",
    )
    if action == "return":
        if not reason.strip():
            raise ValidationError({"reason": "Hãy ghi lý do trả lại để nhân viên sửa."})
        submission.status = EvidenceSubmission.Status.RETURNED
        submission.reason = reason.strip()
    elif action == "approve":
        code = submission.evidence_type.code
        kinds = {Evidence.IssuerKind.HEALTH_AUTHORITY, Evidence.IssuerKind.AUTHORIZED_DOCTOR}
        if (code == IFSG_INITIAL and issuer_kind not in kinds) or (code == IFSG_REFRESHER and issuer_kind != Evidence.IssuerKind.EMPLOYER):
            raise ValidationError({"issuer_kind": "Hãy xác nhận đúng loại đơn vị cấp / hướng dẫn IfSG."})
        if code == IFSG_REFRESHER and not participation_documented:
            raise ValidationError({"participation_documented": "Cần đối chiếu hồ sơ tham gia trước khi xác nhận hướng dẫn lại."})
        submission.full_clean()
        evidence = _save_verified_evidence(
            actor, submission.employee, **{field: getattr(submission, field) for field in SUBMISSION_FIELDS},
            issuer_kind=issuer_kind, participation_documented=participation_documented,
        )
        submission.approved_evidence = evidence
        submission.status = EvidenceSubmission.Status.APPROVED
    else:
        raise ValidationError("Thao tác không hợp lệ.")
    submission.decided_by, submission.decided_at = actor, timezone.now()
    submission.full_clean()
    submission.save(update_fields=["status", "decided_by", "decided_at", "reason", "approved_evidence"])
    return submission
