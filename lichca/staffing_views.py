from datetime import date, datetime, time, timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .access import operations_branches
from .models import Shift, StaffingFloor
from .staffing_services import planned_coverage_report, save_staffing_floor


class StaffingFloorForm(forms.Form):
    minimum_on_duty = forms.IntegerField(
        label="Số người trực tối thiểu", min_value=0, max_value=32767,
        help_text="Nhập 0 để tắt kiểm tra cho vị trí này tại chi nhánh.",
    )


class CoverageFilterForm(forms.Form):
    chi_nhanh = forms.ModelChoiceField(label="Chi nhánh", queryset=None, empty_label=None)
    tu = forms.DateField(label="Từ ngày", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    den = forms.DateField(label="Đến ngày", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))

    def __init__(self, *args, branches, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["chi_nhanh"].queryset = branches

    def clean(self):
        cleaned = super().clean()
        first, last = cleaned.get("tu"), cleaned.get("den")
        if first and last and (first.year < 2 or last == date.max or not 0 <= (last - first).days < 14):
            raise forms.ValidationError("Chọn khoảng từ 1 đến 14 ngày, tính cả ngày kết thúc.")
        return cleaned


@never_cache
@login_required
@require_http_methods(["GET", "HEAD"])
def staffing_dashboard(request):
    branches = operations_branches(request.user).order_by("code")
    default = branches.first()
    if not default:
        raise PermissionDenied
    zone = timezone.get_default_timezone()
    today = timezone.localdate(timezone=zone)
    form = CoverageFilterForm(
        {
            "chi_nhanh": request.GET.get("chi_nhanh", default.pk),
            "tu": request.GET.get("tu", today.isoformat()),
            "den": request.GET.get("den", (today + timedelta(days=6)).isoformat()),
        },
        branches=branches,
    )
    report = None
    selected_branch_code = None
    if form.is_valid():
        filters = form.cleaned_data
        start = datetime.combine(filters["tu"], time.min, zone)
        end = datetime.combine(filters["den"] + timedelta(days=1), time.min, zone)
        report = planned_coverage_report(request.user, filters["chi_nhanh"].pk, start, end)
        selected_branch_code = filters["chi_nhanh"].code
    elif "chi_nhanh" in form.errors:
        raise Http404("Không tìm thấy chi nhánh trong phạm vi quản lý.")
    return render(request, "lichca/staffing_dashboard.html", {
        "filter_form": form, "report": report, "selected_branch_code": selected_branch_code,
    }, status=400 if form.errors else 200)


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
