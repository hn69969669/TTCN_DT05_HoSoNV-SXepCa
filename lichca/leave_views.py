from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .access import managed_branches
from .leave_services import cancel_leave_request, decide_leave_request, submit_leave_request
from .models import Assignment, Employee, LeaveRequest, Shift


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def my_leaves(request):
    employees = Employee.objects.filter(user=request.user, active=True)
    if not employees.exists():
        raise PermissionDenied("Tài khoản chưa gắn hồ sơ nhân viên.")
    if request.method == "POST":
        code = request.POST.get("assignment_code", "").strip()
        try:
            submit_leave_request(request.user, code, request.POST.get("reason", ""))
        except ValidationError as error:
            messages.error(request, "; ".join(error.messages))
        else:
            messages.success(request, "Đã gửi đơn xin nghỉ ca cho quản lý.")
        return redirect("lichca:my_leaves")
    now = timezone.now()
    eligible_assignments = (
        Assignment.objects.filter(
            employee__in=employees,
            state=Assignment.State.ACTIVE,
            shift__status__in=[Shift.Status.PUBLISHED, Shift.Status.OPEN],
            shift__start_at__gt=now,
        )
        .exclude(leave_requests__status=LeaveRequest.Status.PENDING)
        .select_related("shift__branch", "shift__position")
        .order_by("shift__start_at")
    )
    leaves = (
        LeaveRequest.objects.filter(employee__in=employees)
        .select_related("assignment__shift__branch", "assignment__shift__position", "decided_by")
        .order_by("-created_at")
    )
    return render(request, "lichca/my_leaves.html", {
        "eligible_assignments": eligible_assignments,
        "leaves": leaves,
    })


@login_required
@require_POST
def leave_submit(request, code):
    try:
        submit_leave_request(request.user, code, request.POST.get("reason", ""))
    except ValidationError as error:
        messages.error(request, "; ".join(error.messages))
    else:
        messages.success(request, "Đã gửi đơn xin nghỉ ca cho quản lý.")
    return redirect("lichca:my_leaves")


@login_required
@require_POST
def leave_cancel(request, leave_id):
    try:
        cancel_leave_request(request.user, leave_id)
    except ValidationError as error:
        messages.error(request, "; ".join(error.messages))
    else:
        messages.success(request, "Đã hủy đơn xin nghỉ ca.")
    return redirect("lichca:my_leaves")


@never_cache
@login_required
@require_safe
def manage_leaves(request):
    branches = managed_branches(request.user)
    if not branches.exists():
        raise PermissionDenied("Chỉ Quản lý chi nhánh mới được duyệt đơn xin nghỉ ca.")
    leaves = (
        LeaveRequest.objects.filter(assignment__shift__branch__in=branches)
        .select_related("employee", "assignment__shift__branch", "assignment__shift__position", "decided_by")
        .order_by("status", "-created_at")
    )
    return render(request, "lichca/manage_leaves.html", {"leaves": leaves})


@login_required
@require_POST
def leave_decide(request, leave_id):
    decision = request.POST.get("decision", "")
    reason = request.POST.get("decision_reason", "")
    try:
        decide_leave_request(request.user, leave_id, decision, reason)
    except ValidationError as error:
        messages.error(request, "; ".join(error.messages))
    else:
        messages.success(request, "Đã ghi nhận quyết định đơn xin nghỉ ca.")
    return redirect("lichca:manage_leaves")
