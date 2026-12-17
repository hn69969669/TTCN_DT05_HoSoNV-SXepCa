from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .access import managed_branches, require_independent_reviewer
from .models import Assignment, LeaveRequest, Shift, ShiftEvent, SwapRequest
from .schedule_lock import lock_schedule
from .services import _refresh_published_assignments
from .shift_notices import record_shift_change


def submit_leave_request(actor, assignment_code, reason):
    """Nhân viên gửi đơn xin nghỉ cho một phân công tương lai đã công bố."""
    reason = (reason or "").strip()
    if not 1 <= len(reason) <= 500:
        raise ValidationError("Vui lòng nhập lý do xin nghỉ (tối đa 500 ký tự).")
    with transaction.atomic():
        lock_schedule()
        now = timezone.now()
        assignment = (
            Assignment.objects.select_related("shift", "employee", "shift__branch")
            .filter(public_code=assignment_code)
            .first()
        )
        if assignment is None or assignment.employee.user_id != actor.pk:
            raise PermissionDenied("Bạn chỉ được xin nghỉ cho ca làm của chính mình.")
        if assignment.state != Assignment.State.ACTIVE or assignment.shift.status not in {Shift.Status.PUBLISHED, Shift.Status.OPEN}:
            raise ValidationError("Chỉ xin nghỉ được ca đã công bố đang nhận.")
        if assignment.shift.start_at <= now:
            raise ValidationError("Không thể xin nghỉ ca đã bắt đầu hoặc đã qua.")
        if LeaveRequest.objects.filter(assignment=assignment, status=LeaveRequest.Status.PENDING).exists():
            raise ValidationError("Ca này đã có đơn xin nghỉ đang chờ quản lý duyệt.")
        return LeaveRequest.objects.create(
            assignment=assignment,
            employee=assignment.employee,
            reason=reason,
            status=LeaveRequest.Status.PENDING,
        )


def cancel_leave_request(actor, leave_id):
    """Nhân viên hủy đơn xin nghỉ đang chờ duyệt."""
    with transaction.atomic():
        lock_schedule()
        leave = LeaveRequest.objects.select_related("employee").filter(pk=leave_id).first()
        if leave is None or leave.employee.user_id != actor.pk:
            raise PermissionDenied("Không có quyền hủy đơn xin nghỉ này.")
        if leave.status != LeaveRequest.Status.PENDING:
            raise ValidationError("Chỉ hủy được đơn đang chờ duyệt.")
        leave.status = LeaveRequest.Status.CANCELLED
        leave.decided_by = actor
        leave.decided_at = timezone.now()
        leave.save(update_fields=["status", "decided_by", "decided_at"])
        return leave


def decide_leave_request(actor, leave_id, decision, decision_reason=""):
    """Quản lý chi nhánh duyệt hoặc từ chối đơn xin nghỉ ca."""
    decision_reason = (decision_reason or "").strip()
    if decision not in {"approve", "reject"}:
        raise ValidationError("Quyết định không hợp lệ.")
    if decision == "reject" and not 1 <= len(decision_reason) <= 500:
        raise ValidationError("Khi từ chối cần ghi rõ lý do (tối đa 500 ký tự).")
    if len(decision_reason) > 500:
        raise ValidationError("Lý do duyệt không được quá 500 ký tự.")
    with transaction.atomic():
        lock_schedule()
        now = timezone.now()
        leave = (
            LeaveRequest.objects.select_related("assignment__shift", "employee")
            .filter(pk=leave_id)
            .first()
        )
        if leave is None:
            raise ValidationError("Không tìm thấy đơn xin nghỉ.")
        shift = leave.assignment.shift
        if not managed_branches(actor).filter(pk=shift.branch_id).exists():
            raise PermissionDenied("Bạn không có quyền duyệt đơn nghỉ của chi nhánh này.")
        require_independent_reviewer(actor, employee_ids=(leave.employee_id,))
        if leave.status != LeaveRequest.Status.PENDING:
            raise ValidationError("Đơn xin nghỉ này đã được xử lý trước đó.")
        if decision == "approve":
            if shift.start_at <= now:
                raise ValidationError("Ca đã bắt đầu, không thể duyệt nghỉ ca.")
            assignment = leave.assignment
            if (
                assignment.employee_id != leave.employee_id
                or assignment.state != Assignment.State.ACTIVE
                or assignment.removed_at is not None
                or shift.status not in {Shift.Status.PUBLISHED, Shift.Status.OPEN}
            ):
                raise ValidationError(
                    "Phân công đã thay đổi hoặc ca không còn hiệu lực. Không thể duyệt đơn nghỉ này.",
                )
            assignment.state = Assignment.State.REMOVED
            assignment.removed_at = now
            assignment.swap_available = False
            assignment.save(update_fields=["state", "removed_at", "swap_available"])

            # Close requests that can no longer be completed with the removed assignment.
            SwapRequest.objects.filter(
                Q(assignment_a_id=assignment.pk) | Q(assignment_b_id=assignment.pk),
                status__in=[SwapRequest.Status.WAITING_PARTNER, SwapRequest.Status.PENDING],
            ).update(
                status=SwapRequest.Status.REJECTED,
                decided_by=actor,
                decided_at=now,
                reason="Phân công không còn hiệu lực sau khi cập nhật ca.",
            )
            if shift.status == Shift.Status.PUBLISHED:
                shift.status = Shift.Status.OPEN
                shift.save(update_fields=["status"])
            change = ShiftEvent.objects.create(
                shift=shift,
                kind=ShiftEvent.Kind.REMOVED,
                assignment=assignment,
                occurred_at=now,
                actor=actor,
                reason="Duyệt đơn nghỉ ca.",
            )
            record_shift_change(change, [leave.employee_id])
            leave.status = LeaveRequest.Status.APPROVED
            leave.decided_by = actor
            leave.decided_at = now
            leave.decision_reason = decision_reason
            leave.save(update_fields=["status", "decided_by", "decided_at", "decision_reason"])
            _refresh_published_assignments(employee_ids=[leave.employee_id], actor=actor)
        else:
            leave.status = LeaveRequest.Status.REJECTED
            leave.decided_by = actor
            leave.decided_at = now
            leave.decision_reason = decision_reason
            leave.save(update_fields=["status", "decided_by", "decided_at", "decision_reason"])
        return leave
