from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Case, Count, F, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .access import managed_branches, managed_profiles, managed_shifts
from .forms import (
    WEEK, AssignmentForm, BranchScheduleForm, EmployeeForm, EvidenceForm, RemoveAssignmentForm, ScheduleWeekForm,
    ShiftCreateForm, ShiftEditForm, SundayBaselineForm, SundayYearForm, SwapRejectForm, SwapRequestForm,
)
from .models import Assignment, Employee, Shift, SwapRequest
from .services import (
    AssignmentRejected, assign_employee, classify_evidence_record, collect_evidence_alerts, create_shift,
    decide_swap, edit_shift, local_midnight_utc, publish_shift, published_shift_review, remove_assignment,
    request_swap, save_employee, save_evidence, save_sunday_baseline,
)


class LoginView(DjangoLoginView):
    template_name = "lichca/login.html"

    def get_default_redirect_url(self):
        user = self.request.user
        if user.employee_profiles.exists() and not managed_branches(user).exists():
            return reverse("lichca:personal_schedule")
        return super().get_default_redirect_url()


def home(request):
    context = {}
    if request.user.is_authenticated:
        branches = managed_branches(request.user)
        if branches.exists():
            draft_shortage = (
                Shift.objects.filter(branch__in=branches, status=Shift.Status.DRAFT)
                .annotate(headcount=Count("assignment"))
                .filter(headcount__lt=F("required_count"))
                .count()
            )
            pending_swaps = SwapRequest.objects.filter(
                status=SwapRequest.Status.PENDING,
                assignment_a__shift__branch__in=branches,
                assignment_b__shift__branch__in=branches,
            ).count()
            alerts = collect_evidence_alerts(managed_profiles(request.user))
            context["manager_dashboard"] = {
                "draft_shortage": draft_shortage,
                "pending_swaps": pending_swaps,
                "alerts": alerts,
                "alert_count": len(alerts),
            }

        employee = Employee.objects.filter(user=request.user).first()
        if employee is not None:
            now = timezone.now()
            upcoming_shifts = Assignment.objects.filter(
                employee=employee,
                shift__status=Shift.Status.PUBLISHED,
                shift__start_at__gt=now,
            ).count()
            my_pending_swaps = SwapRequest.objects.filter(
                status=SwapRequest.Status.PENDING,
            ).filter(
                Q(original_a_employee=employee) | Q(original_b_employee=employee)
            ).count()
            personal_alerts = collect_evidence_alerts(Employee.objects.filter(pk=employee.pk))
            context["employee_dashboard"] = {
                "employee": employee,
                "upcoming_shifts": upcoming_shifts,
                "pending_swaps": my_pending_swaps,
                "alerts": personal_alerts,
            }
    return render(request, "lichca/home.html", context)


def _shifts_in_week(shifts, week_start, branch_timezone):
    return shifts.filter(
        start_at__lt=local_midnight_utc(week_start + WEEK, branch_timezone),
        end_at__gt=local_midnight_utc(week_start, branch_timezone),
    )


@login_required
@require_safe
def shift_list(request):
    form = BranchScheduleForm(request.GET, actor=request.user)
    shifts = managed_shifts(request.user)
    week_start = None
    if form.is_valid():
        branch = form.cleaned_data["chi_nhanh"]
        if branch is not None:
            shifts = shifts.filter(branch=branch)
        week_start = form.cleaned_data["tuan"]
        if week_start is not None:
            shifts = _shifts_in_week(shifts, week_start, timezone.get_default_timezone())
    else:
        shifts = shifts.none()

    shifts = shifts.select_related("branch", "position").annotate(
        headcount=Count("assignment"),
        remaining_count=F("required_count") - Count("assignment"),
    )
    return render(request, "lichca/shift_list.html", {
        "form": form,
        "shifts": shifts.order_by("start_at", "code"),
        "week_start": week_start,
        "week_last_day": week_start + timedelta(days=6) if week_start is not None else None,
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def shift_create(request):
    if not managed_branches(request.user).exists():
        raise PermissionDenied

    form = ShiftCreateForm(request.POST if request.method == "POST" else None, actor=request.user)
    if form.is_valid():
        try:
            shift = create_shift(request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Đã tạo ca nháp {shift.code}.")
            return redirect("lichca:shift_detail", shift_id=shift.pk)
    return render(request, "lichca/shift_form.html", {"form": form, "page_title": "Tạo ca nháp"})


def _managed_shift(user, shift_id):
    shifts = managed_shifts(user).select_related("branch", "position", "published_by")
    return get_object_or_404(shifts, pk=shift_id)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def shift_edit(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    if shift.status != Shift.Status.DRAFT:
        raise PermissionDenied("Chỉ có thể sửa ca nháp.")

    form = ShiftEditForm(request.POST if request.method == "POST" else None, instance=shift)
    if form.is_valid():
        try:
            edit_shift(request.user, shift.code, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        except AssignmentRejected as error:
            for issue in error.evaluation.issues:
                field = issue.field if issue.field in form.fields else None
                message = issue.message
                if issue.employee and issue.employee not in message:
                    message = f"{issue.employee} · {message}"
                form.add_error(field, ValidationError(message, code=issue.code))
        else:
            messages.success(request, f"Đã cập nhật ca nháp {shift.code}.")
            return redirect("lichca:shift_detail", shift_id=shift.pk)
    return render(request, "lichca/shift_form.html", {"form": form, "shift": shift, "page_title": "Sửa ca nháp"})


def _render_shift(request, shift, form=None, *, removal_form=None, publication_issues=(), eligibility_issues=()):
    assignments = list(shift.assignment_set.select_related("employee").order_by("employee__code"))
    headcount = len(assignments)
    if form is None and shift.status == Shift.Status.DRAFT:
        form = AssignmentForm(branch_id=shift.branch_id)
    review_issues = published_shift_review(shift, assignments)
    missing_sundays = {issue.employee: issue.actual[:4]
                      for issue in (*publication_issues, *eligibility_issues, *review_issues)
                      if issue.code == "SUNDAY_DATA_MISSING"}
    baseline_links = [
        {"employee": employee, "year": missing_sundays[employee.code]}
        for employee in managed_profiles(request.user).filter(code__in=missing_sundays)
    ]
    return render(request, "lichca/shift_detail.html", {
        "shift": shift,
        "headcount": headcount,
        "remaining_count": shift.required_count - headcount,
        "assignments": assignments,
        "form": form,
        "removal_form": removal_form,
        "publication_issues": publication_issues,
        "review_issues": review_issues,
        "baseline_links": baseline_links,
    })


@never_cache
@login_required
@require_safe
def shift_detail(request, shift_id):
    return _render_shift(request, _managed_shift(request.user, shift_id))


@login_required
@require_POST
def shift_assign(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    form = AssignmentForm(request.POST, branch_id=shift.branch_id)
    eligibility_issues = ()
    if form.is_valid():
        try:
            assignment, _ = assign_employee(request.user, shift.code, form.cleaned_data["employee"])
        except AssignmentRejected as error:
            eligibility_issues = error.evaluation.issues
            for issue in error.evaluation.issues:
                form.add_error("employee", ValidationError(issue.message, code=issue.code))
        else:
            messages.success(request, f"Đã phân công {assignment.employee.code} vào {shift.code}.")
            return redirect("lichca:shift_detail", shift_id=shift.pk)

    return _render_shift(request, _managed_shift(request.user, shift_id), form, eligibility_issues=eligibility_issues)


@login_required
@require_POST
def shift_remove_assignment(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    form = RemoveAssignmentForm(request.POST)
    if form.is_valid():
        try:
            assignment, _ = remove_assignment(request.user, shift.code, form.cleaned_data["assignment"])
        except AssignmentRejected as error:
            for issue in error.evaluation.issues:
                form.add_error("assignment", ValidationError(issue.message, code=issue.code))
        else:
            messages.success(request, f"Đã bỏ phân công {assignment.employee.code} khỏi {shift.code}.")
            return redirect("lichca:shift_detail", shift_id=shift.pk)
    return _render_shift(request, _managed_shift(request.user, shift_id), removal_form=form)


@login_required
@require_POST
def shift_publish(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    try:
        publish_shift(request.user, shift.code)
    except AssignmentRejected as error:
        return _render_shift(
            request, _managed_shift(request.user, shift_id), publication_issues=error.evaluation.issues,
        )

    messages.success(request, f"Ca {shift.code} đã được công bố.")
    return redirect("lichca:shift_detail", shift_id=shift.pk)


@never_cache
@login_required
@require_safe
def personal_schedule(request):
    employee = get_object_or_404(Employee, user=request.user)
    branch_timezone = timezone.get_default_timezone()
    today = timezone.localdate(timezone=branch_timezone)
    current_week = today - timedelta(days=today.weekday())
    form_data = request.GET if "tuan" in request.GET else None
    form = ScheduleWeekForm(form_data, initial={"tuan": current_week})
    selected_week = form.cleaned_data["tuan"] if form.is_valid() else None
    week_start = selected_week or current_week
    week_end = week_start + WEEK

    assignments = Assignment.objects.filter(
        employee=employee,
        shift__status=Shift.Status.PUBLISHED,
        shift__start_at__lt=local_midnight_utc(week_end, branch_timezone),
        shift__end_at__gt=local_midnight_utc(week_start, branch_timezone),
    ).select_related("shift", "shift__branch", "shift__position").order_by("shift__start_at", "shift__code")

    previous_week = week_start - WEEK
    return render(request, "lichca/personal_schedule.html", {
        "employee": employee,
        "form": form,
        "assignments": assignments,
        "now": timezone.now(),
        "week_start": week_start,
        "week_last_day": week_end - timedelta(days=1),
        "previous_week": previous_week if previous_week > date.min else None,
        "next_week": week_end if week_end <= date.max - WEEK else None,
    })


@login_required
@require_safe
def employee_list(request):
    employees = list(managed_profiles(request.user).select_related("home_branch").order_by("code"))
    alerts = collect_evidence_alerts(managed_profiles(request.user))
    alerts_by_emp = {}
    for alert in alerts:
        emp_id = alert["employee"].pk
        bucket = alerts_by_emp.setdefault(emp_id, {"expired": 0, "warning": 0})
        if alert["code"] == "EXPIRED":
            bucket["expired"] += 1
        else:
            bucket["warning"] += 1
    for emp in employees:
        emp.evidence_summary = alerts_by_emp.get(emp.pk, {"expired": 0, "warning": 0})
    return render(request, "lichca/employee_list.html", {"employees": employees, "alerts": alerts})


def _managed_employee(user, employee_id):
    profiles = managed_profiles(user).select_related("home_branch")
    return get_object_or_404(profiles, pk=employee_id)


@login_required
@require_safe
def employee_detail(request, employee_id):
    employee = _managed_employee(request.user, employee_id)
    today = timezone.localdate(timezone=timezone.get_default_timezone())
    evidence = list(
        employee.evidence_set.select_related("evidence_type", "verified_by").order_by("evidence_type__code", "-valid_from")
    )
    for record in evidence:
        record.status_code, record.status_label, record.status_tone = classify_evidence_record(record, today=today)
    alerts = collect_evidence_alerts(Employee.objects.filter(pk=employee.pk), today=today)
    workplaces = employee.employeebranch_set.select_related("branch").order_by("branch__code")
    return render(request, "lichca/employee_detail.html", {
        "employee": employee,
        "evidence": evidence,
        "alerts": alerts,
        "workplaces": workplaces,
        "baseline_year": today.year,
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def employee_sundays(request, employee_id):
    employee = _managed_employee(request.user, employee_id)
    current_year = timezone.localdate(timezone=timezone.get_default_timezone()).year
    year_data = request.POST if request.method == "POST" else (request.GET or {"year": current_year})
    year_form = SundayYearForm(year_data)
    form = None
    known_count = 0
    if year_form.is_valid():
        year = year_form.cleaned_data["year"]
        records = list(employee.sundaybaseline_set.filter(sunday_date__year=year))
        known_count = len(records)
        form = SundayBaselineForm(
            request.POST if request.method == "POST" else None,
            employee=employee, year=year, records=records,
        )
        if request.method == "POST" and form.is_valid():
            try:
                save_sunday_baseline(request.user, employee.pk, **form.cleaned_data)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, f"Đã lưu lịch nền Chủ nhật năm {year} của {employee.code}.")
                return redirect(reverse("lichca:employee_sundays", args=[employee.pk]) + f"?year={year}")
    return render(request, "lichca/sunday_baseline.html", {
        "employee": employee, "year_form": year_form, "form": form, "known_count": known_count,
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def employee_write(request, employee_id=None):
    if employee_id is None:
        if not managed_branches(request.user).exists():
            raise PermissionDenied
        employee = None
    else:
        employee = _managed_employee(request.user, employee_id)

    data = request.POST if request.method == "POST" else None
    form = EmployeeForm(data, instance=employee, actor=request.user)
    if form.is_valid():
        try:
            saved = save_employee(request.user, employee_id=employee_id, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Đã lưu hồ sơ {saved.code}.")
            return redirect("lichca:employee_detail", employee_id=saved.pk)
    return render(request, "lichca/profile_form.html", {
        "employee": employee, "form": form,
        "page_title": "Sửa hồ sơ" if employee is not None else "Tạo hồ sơ",
        "submit_label": "Lưu hồ sơ",
        "reload_url": request.path if employee_id is not None else None,
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def employee_evidence(request, employee_id, evidence_id=None):
    employee = _managed_employee(request.user, employee_id)
    evidence = get_object_or_404(employee.evidence_set, pk=evidence_id) if evidence_id is not None else None
    data = request.POST if request.method == "POST" else None
    form = EvidenceForm(data, instance=evidence)
    if form.is_valid():
        try:
            save_evidence(request.user, employee.pk, evidence_id=evidence_id, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Đã lưu minh chứng của {employee.code}.")
            return redirect("lichca:employee_detail", employee_id=employee.pk)
    return render(request, "lichca/profile_form.html", {
        "employee": employee, "form": form,
        "page_title": "Sửa minh chứng" if evidence is not None else "Thêm minh chứng",
        "submit_label": "Lưu minh chứng", "show_renewal_hint": evidence is None,
        "reload_url": request.path if evidence_id is not None else None,
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def swap_create(request):
    employee = get_object_or_404(Employee, user=request.user)
    initial = {}
    if request.method != "POST" and request.GET.get("phan_cong"):
        initial["assignment_a"] = request.GET["phan_cong"]
    form = SwapRequestForm(request.POST if request.method == "POST" else None, employee=employee, initial=initial)
    if form.is_valid():
        try:
            swap = request_swap(
                request.user,
                form.cleaned_data["assignment_a"].public_code,
                form.cleaned_data["assignment_b_code"],
            )
        except PermissionDenied:
            raise
        except ValidationError as error:
            form.add_error(None, error)
        except AssignmentRejected as error:
            for issue in error.evaluation.issues:
                form.add_error(None, ValidationError(issue.message, code=issue.code))
        else:
            messages.success(
                request,
                f"Đã gửi yêu cầu đổi ca #{swap.pk} ({swap.assignment_a.shift.code} ↔ {swap.assignment_b.shift.code}).",
            )
            return redirect("lichca:my_swaps")
    return render(request, "lichca/swap_form.html", {"employee": employee, "form": form})


@never_cache
@login_required
@require_safe
def my_swaps(request):
    employee = get_object_or_404(Employee, user=request.user)
    swaps = (
        SwapRequest.objects.filter(
            Q(original_a_employee=employee)
            | Q(original_b_employee=employee)
            | Q(assignment_a__employee=employee)
            | Q(assignment_b__employee=employee)
        )
        .select_related(
            "assignment_a__shift__branch",
            "assignment_a__shift__position",
            "assignment_a__employee",
            "assignment_b__shift__branch",
            "assignment_b__shift__position",
            "assignment_b__employee",
            "original_a_employee",
            "original_b_employee",
            "decided_by",
        )
        .distinct()
        .order_by("-created_at", "-pk")
    )
    return render(request, "lichca/my_swaps.html", {"employee": employee, "swaps": swaps})


def _render_manage_swaps(request, *, error_swap_id=None, action_issues=(), reject_forms=None):
    branches = managed_branches(request.user)
    if not branches.exists():
        raise PermissionDenied
    swaps = list(
        SwapRequest.objects.filter(
            assignment_a__shift__branch__in=branches,
            assignment_b__shift__branch__in=branches,
        )
        .select_related(
            "assignment_a__shift__branch",
            "assignment_a__shift__position",
            "assignment_a__employee",
            "assignment_b__shift__branch",
            "assignment_b__shift__position",
            "assignment_b__employee",
            "original_a_employee",
            "original_b_employee",
            "created_by",
            "decided_by",
        )
        .annotate(
            status_order=Case(
                When(status=SwapRequest.Status.PENDING, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        )
        .order_by("status_order", "-created_at", "-pk")
    )
    reject_forms = reject_forms or {}
    for swap in swaps:
        swap.reject_form = reject_forms.get(swap.pk) or SwapRejectForm()
        swap.action_issues = action_issues if swap.pk == error_swap_id else ()
        swap.is_stale = (
            swap.status == SwapRequest.Status.PENDING
            and (
                swap.assignment_a.employee_id != swap.original_a_employee_id
                or swap.assignment_b.employee_id != swap.original_b_employee_id
            )
        )
    return render(request, "lichca/manage_swaps.html", {"swaps": swaps})


@never_cache
@login_required
@require_safe
def manage_swaps(request):
    return _render_manage_swaps(request)


@login_required
@require_POST
def swap_approve(request, swap_id):
    try:
        swap = decide_swap(request.user, swap_id, SwapRequest.Status.APPROVED)
    except AssignmentRejected as error:
        return _render_manage_swaps(
            request, error_swap_id=swap_id, action_issues=error.evaluation.issues,
        )
    messages.success(
        request,
        f"Đã duyệt đơn đổi ca #{swap.pk}: {swap.assignment_a.shift.code} ↔ {swap.assignment_b.shift.code}.",
    )
    return redirect("lichca:manage_swaps")


@login_required
@require_POST
def swap_reject(request, swap_id):
    form = SwapRejectForm(request.POST)
    if not form.is_valid():
        return _render_manage_swaps(request, error_swap_id=swap_id, reject_forms={swap_id: form})
    try:
        swap = decide_swap(request.user, swap_id, SwapRequest.Status.REJECTED, reason=form.cleaned_data["reason"])
    except ValidationError as error:
        form.add_error(None, error)
        return _render_manage_swaps(request, error_swap_id=swap_id, reject_forms={swap_id: form})
    messages.success(request, f"Đã từ chối đơn đổi ca #{swap.pk}.")
    return redirect("lichca:manage_swaps")
