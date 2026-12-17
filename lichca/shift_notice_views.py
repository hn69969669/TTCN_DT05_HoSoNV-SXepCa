from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from .access import managed_branches
from .models import EmployeeNotification, ShiftEvent
from .profile_services import own_employee
from .shift_notices import FOLLOW_UP_HOURS, managed_unread_shift_changes, shift_change_notices


@never_cache
@login_required
@require_safe
def my_shift_notices(request):
    employee = own_employee(request.user)
    page = Paginator(shift_change_notices(employee), 20).get_page(request.GET.get("trang"))
    return render(request, "lichca/shift_notices.html", {"page_obj": page})


@never_cache
@login_required
@require_POST
def ack_shift_notice(request, notice_id):
    employee = own_employee(request.user)
    notice = get_object_or_404(shift_change_notices(employee), pk=notice_id)
    EmployeeNotification.objects.filter(pk=notice.pk, employee=employee, is_read=False).update(
        is_read=True, read_at=timezone.now(),
    )
    return redirect("lichca:home" if request.POST.get("return_home") == "1" else "lichca:my_shift_notices")


@never_cache
@login_required
@require_safe
def managed_shift_notice_queue(request):
    branches = managed_branches(request.user).order_by("code")
    if not branches.exists():
        raise PermissionDenied
    raw_branch = request.GET.get("chi_nhanh", "")
    branch = None
    if raw_branch:
        if not (raw_branch.isascii() and raw_branch.isdecimal() and len(raw_branch) <= 18):
            raise Http404
        branch = get_object_or_404(branches, pk=int(raw_branch))
    notices = managed_unread_shift_changes(request.user, branch_id=branch.pk if branch else None)
    replacements = notices.filter(shift_event__kind=ShiftEvent.Kind.ASSIGNED)
    other = notices.exclude(shift_event__kind=ShiftEvent.Kind.ASSIGNED)
    return render(request, "lichca/managed_shift_notice_queue.html", {
        "branches": branches,
        "selected_branch": branch,
        "follow_up_hours": FOLLOW_UP_HOURS,
        "replacement_page": Paginator(replacements, 20).get_page(request.GET.get("trang_phan_cong")),
        "other_page": Paginator(other, 20).get_page(request.GET.get("trang_khac")),
    })
