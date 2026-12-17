from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from .models import EmployeeNotification
from .profile_services import own_employee
from .shift_notices import shift_change_notices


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
