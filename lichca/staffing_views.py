from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .access import operations_branches
from .models import Shift, StaffingFloor
from .staffing_services import save_staffing_floor


class StaffingFloorForm(forms.Form):
    minimum_on_duty = forms.IntegerField(
        label="Số người trực tối thiểu", min_value=0, max_value=32767,
        help_text="Nhập 0 để tắt kiểm tra cho vị trí này tại chi nhánh.",
    )


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def staffing_floor(request, shift_id):
    shift = get_object_or_404(
        Shift.objects.filter(branch__in=operations_branches(request.user)).select_related("branch", "position"),
        pk=shift_id,
    )
    if request.method == "POST":
        form = StaffingFloorForm(request.POST)
        if form.is_valid():
            save_staffing_floor(request.user, shift, form.cleaned_data["minimum_on_duty"])
            messages.success(request, "Đã lưu cấu hình số người trực tối thiểu.")
            return redirect("lichca:shift_staffing_floor", shift_id=shift.pk)
    else:
        minimum = StaffingFloor.objects.filter(branch_id=shift.branch_id, position_id=shift.position_id).values_list(
            "minimum_on_duty", flat=True,
        ).first()
        form = StaffingFloorForm(initial={"minimum_on_duty": minimum or 0})
    return render(request, "lichca/staffing_floor.html", {"form": form, "shift": shift})
