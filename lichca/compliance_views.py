from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Exists, F, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .access import admin_or_managed_branches, hr_branches, hr_profiles, managed_branches, managed_shifts
from .compliance_services import (
    RECORDS, branch_token, catalog_token, claim_open_shift, decide_open_claim,
    record_token, save_branch_policy, save_custom_type, save_record,
)
from .models import AveragingPeriod, Branch, CompensationDebt, EvidenceType, ExternalWork, OpenShiftClaim, Position, PositionRequirement, ProtectedRest, Shift
from .profile_services import own_employee
from .services import AssignmentRejected, visible_assignment_issues


class RecordFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field, forms.DateTimeField):
                field.widget = forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})
                field.help_text = "Giờ Berlin. Khi giờ đổi mùa bị lặp, nhập thời điểm có độ lệch UTC rõ ràng."
            elif isinstance(field, forms.DateField):
                field.widget = forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


class AverageForm(RecordFormMixin, forms.ModelForm):
    class Meta:
        model = AveragingPeriod
        fields = ("kind", "start_on", "end_on", "external_data_complete", "reference")
        labels = {"kind": "Kỳ kiểm bình quân", "start_on": "Từ ngày", "end_on": "Đến hết ngày",
                  "external_data_complete": "Đã xác minh đầy đủ khai báo giờ ngoài doanh nghiệp trong toàn kỳ",
                  "reference": "Căn cứ xác minh"}


class ExternalForm(RecordFormMixin, forms.ModelForm):
    class Meta:
        model = ExternalWork
        fields = ("start_at", "end_at", "break_start", "break_end", "federal_state", "restaurant_rest_exception", "reference")
        labels = {"start_at": "Bắt đầu làm nơi khác", "end_at": "Kết thúc", "break_start": "Bắt đầu nghỉ",
                  "break_end": "Kết thúc nghỉ", "federal_state": "Bang tại nơi làm", "restaurant_rest_exception": "Nơi làm có ngoại lệ nghỉ nhà hàng", "reference": "Nguồn khai báo đã kiểm"}


class RestForm(RecordFormMixin, forms.ModelForm):
    class Meta:
        model = ProtectedRest
        fields = ("kind", "source_day", "rest_on", "start_at", "end_at", "reference")
        labels = {"kind": "Loại nghỉ bù", "source_day": "Ngày phát sinh", "rest_on": "Ngày nghỉ bù",
                  "start_at": "Bắt đầu nghỉ liên tục", "end_at": "Kết thúc nghỉ liên tục", "reference": "Căn cứ xác minh giờ nghỉ"}


FORMS = {"average": AverageForm, "external": ExternalForm, "rest": RestForm}
TITLES = {"average": "Kỳ bình quân giờ làm", "external": "Giờ làm ngoài doanh nghiệp", "rest": "Nghỉ bù đã bố trí"}


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def employee_compliance(request, employee_id):
    employee = get_object_or_404(hr_profiles(request.user), pk=employee_id)
    kind = request.POST.get("record_kind") if request.method == "POST" else request.GET.get("kind", "average")
    if kind not in RECORDS:
        raise PermissionDenied
    raw_id = request.POST.get("record_id") if request.method == "POST" else request.GET.get("record_id")
    if raw_id and (not raw_id.isdecimal() or len(raw_id) > 18):
        raise PermissionDenied
    instance = get_object_or_404(RECORDS[kind], pk=int(raw_id), employee=employee) if raw_id else None
    form = FORMS[kind](request.POST if request.method == "POST" else None, instance=instance)
    if request.method == "POST" and (request.POST.get("action") == "delete" or form.is_valid()):
        try:
            save_record(request.user, employee.pk, kind, form.cleaned_data if form.is_valid() else {},
                        expected_state=request.POST.get("expected_state"), record_id=instance.pk if instance else None,
                        delete=request.POST.get("action") == "delete")
        except (ValidationError, AssignmentRejected) as error:
            form.add_error(None, error.messages if isinstance(error, ValidationError) else str(error))
        else:
            messages.success(request, "Đã lưu dữ liệu và kiểm lại lịch đã công bố.")
            return redirect(reverse("lichca:employee_compliance", args=[employee.pk]) + "?kind=" + kind)
    tables = []
    for key, model in RECORDS.items():
        records = list(model.objects.filter(employee=employee).order_by("pk"))
        for record in records:
            record.summary = str(record.start_on) + " – " + str(record.end_on) if key == "average" else timezone.localtime(record.start_at).strftime("%d/%m/%Y %H:%M UTC%z") + " – " + timezone.localtime(record.end_at).strftime("%d/%m/%Y %H:%M UTC%z")
            record.edit_url = reverse("lichca:employee_compliance", args=[employee.pk]) + f"?kind={key}&record_id={record.pk}"
        tables.append((key, TITLES[key], records))
    return render(request, "lichca/compliance_employee.html", {
        "employee": employee, "form": form, "kind": kind, "tables": tables, "title": TITLES[kind],
        "record_id": raw_id or "", "expected_state": request.POST.get("expected_state") if request.method == "POST" else record_token(employee),
        "debts": CompensationDebt.objects.filter(employee=employee).exclude(status="VOID").select_related("rest").order_by("due_at"),
    })


class BranchPolicyForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["federal_state"].required = True

    class Meta:
        model = Branch
        fields = ("federal_state", "restaurant_rest_exception", "bakery", "local_corpus_christi", "local_assumption", "augsburg_peace", "sunday_minimum", "tariff_reference")
        labels = {"federal_state": "Bang", "restaurant_rest_exception": "Cho theo dõi nghỉ 10–11 giờ và bù 12 giờ",
                  "bakery": "Cơ sở bánh mì (khung đêm 22:00–05:00)", "local_corpus_christi": "Địa phương áp dụng Fronleichnam tại SN/TH",
                  "local_assumption": "Địa phương Bayern áp dụng Mariä Himmelfahrt", "augsburg_peace": "Cơ sở tại thành phố Augsburg",
                  "sunday_minimum": "Quỹ Chủ nhật 15 hoặc 10", "tariff_reference": "Căn cứ thỏa ước tập thể"}


@never_cache
@login_required
@require_safe
def branch_policy_list(request):
    branches = list(admin_or_managed_branches(request.user).order_by("code"))
    if not branches:
        raise PermissionDenied
    return render(request, "lichca/compliance_form.html", {"title": "Chính sách chi nhánh", "branches": branches})


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def branch_policy(request, branch_id):
    branch = get_object_or_404(admin_or_managed_branches(request.user), pk=branch_id)
    form = BranchPolicyForm(request.POST if request.method == "POST" else None, instance=branch)
    token = request.POST.get("expected_state") if request.method == "POST" else branch_token(branch)
    if form.is_valid():
        try:
            save_branch_policy(request.user, branch.pk, form.cleaned_data, expected_state=token)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Đã lưu chính sách chi nhánh và kiểm lại lịch.")
            return redirect("lichca:branch_policy", branch_id=branch.pk)
    return render(request, "lichca/compliance_form.html", {"title": f"Chính sách {branch.code}", "form": form, "expected_state": token})


class CustomTypeForm(forms.ModelForm):
    positions = forms.ModelMultipleChoiceField(label="Vị trí cần chứng từ này", queryset=Position.objects.order_by("code"), required=False)

    class Meta:
        model = EvidenceType
        fields = ("code", "name", "branch", "category", "expiry_required", "active")
        labels = {"code": "Mã riêng", "name": "Tên chứng từ", "branch": "Chi nhánh áp dụng", "category": "Nhóm", "expiry_required": "Cần ngày hết hạn", "active": "Đang áp dụng"}

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["branch"].queryset = admin_or_managed_branches(actor).order_by("code")
        self.fields["branch"].required = True
        if self.instance.pk:
            self.fields["code"].disabled = True
            self.initial["positions"] = self.instance.positionrequirement_set.values_list("position_id", flat=True)


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def custom_types(request):
    allowed_branches = admin_or_managed_branches(request.user)
    if not allowed_branches.exists():
        raise PermissionDenied
    visible = EvidenceType.objects.filter(is_custom=True, branch__in=allowed_branches)
    raw_id = request.POST.get("type_id") if request.method == "POST" else request.GET.get("type_id")
    if raw_id and (not raw_id.isdecimal() or len(raw_id) > 18):
        raise PermissionDenied
    instance = get_object_or_404(visible, pk=int(raw_id)) if raw_id else None
    form = CustomTypeForm(request.POST if request.method == "POST" else None, actor=request.user, instance=instance)
    token = request.POST.get("expected_state") if request.method == "POST" else catalog_token(request.user)
    if form.is_valid():
        values = dict(form.cleaned_data)
        positions = values.pop("positions")
        try:
            save_custom_type(request.user, values, positions, expected_state=token, type_id=instance.pk if instance else None)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Đã lưu chứng từ tùy chọn trong chi nhánh và kiểm lại lịch.")
            return redirect("lichca:custom_types")
    return render(request, "lichca/compliance_form.html", {"title": "Chứng từ tùy chọn", "form": form, "expected_state": token,
        "type_id": raw_id or "", "custom_types": visible.order_by("code"), "branches": allowed_branches})


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def open_shifts(request):
    employee = own_employee(request.user)
    if request.method == "POST":
        if not employee.active:
            raise PermissionDenied
        raw = request.POST.get("shift", "")
        if not raw.isdecimal() or len(raw) > 18:
            raise PermissionDenied
        try:
            claim_open_shift(request.user, int(raw))
        except AssignmentRejected as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Đã đăng ký, đang chờ quản lý chọn và công bố cập nhật.")
        return redirect("lichca:open_shifts")
    claims = OpenShiftClaim.objects.filter(employee=employee)
    assigned = Shift.objects.filter(pk=OuterRef("pk"), assignment__employee=employee, assignment__removed_at__isnull=True)
    shifts = Shift.objects.filter(
        status=Shift.Status.OPEN, start_at__gt=timezone.now(),
        branch__in=employee.employeebranch_set.values("branch_id"),
    ).annotate(
        occupied=Count("assignment", filter=Q(assignment__removed_at__isnull=True)),
        pending_claim=Exists(claims.filter(shift_id=OuterRef("pk"), status="PENDING")),
    ).filter(occupied__lt=F("required_count")).filter(~Exists(assigned)).select_related("branch", "position").order_by("start_at")
    if not employee.active:
        shifts = shifts.none()
    return render(request, "lichca/open_shifts.html", {
        "shifts": shifts, "claims": claims.select_related("shift").order_by("-pk"),
        "debts": CompensationDebt.objects.filter(employee=employee, status__in=["OPEN", "OVERDUE"]).order_by("due_at"),
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def open_claims(request):
    if not managed_branches(request.user).exists():
        raise PermissionDenied
    visible = OpenShiftClaim.objects.filter(shift__in=managed_shifts(request.user))
    if request.method == "POST":
        raw = request.POST.get("claim", "")
        if not raw.isdecimal() or len(raw) > 18:
            raise PermissionDenied
        get_object_or_404(visible, pk=int(raw))
        if request.POST.get("action") not in {"approve", "reject"}:
            raise PermissionDenied
        try:
            claim = decide_open_claim(request.user, int(raw), approve=request.POST["action"] == "approve", reason=request.POST.get("reason", ""))
        except (AssignmentRejected, ValidationError) as error:
            messages.error(request, " ".join(error.messages) if isinstance(error, ValidationError) else " ".join(i.message for i in visible_assignment_issues(request.user, error.evaluation.issues)))
        else:
            if claim.status == "REJECTED":
                messages.success(request, "Đơn đã bị từ chối.")
            else:
                messages.success(request, "Đơn đã được chọn. Kiểm tra trạng thái công bố trong chi tiết ca.")
        return redirect("lichca:open_claims")
    return render(request, "lichca/open_claims.html", {
        "claims": visible.select_related("employee", "shift__branch", "shift__position").order_by("-pk"),
    })
