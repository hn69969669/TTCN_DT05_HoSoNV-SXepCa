from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .access import managed_branches, managed_profiles, managed_shifts
from .forms import (
    WEEK, AssignmentForm, BranchScheduleForm, EmployeeForm, EvidenceForm, RemoveAssignmentForm, ScheduleWeekForm,
    ShiftCreateForm, ShiftEditForm, SundayBaselineForm, SundayYearForm,
)
from .models import Employee, Shift
from .services import (
    AssignmentRejected, assign_employee, create_shift, edit_shift, local_midnight_utc, publish_shift,
    published_shift_review, remove_assignment, save_employee, save_evidence, save_sunday_baseline,
)


class LoginView(DjangoLoginView):
    template_name = "lichca/login.html"

    def get_default_redirect_url(self):
        user = self.request.user
        if user.employee_profiles.exists() and not managed_branches(user).exists():
            return reverse("lichca:personal_schedule")
        return super().get_default_redirect_url()


def home(request):
    return render(request, "lichca/home.html")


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

    shifts = Shift.objects.filter(
        assignment__employee=employee,
        status=Shift.Status.PUBLISHED,
    )
    shifts = _shifts_in_week(shifts, week_start, branch_timezone).select_related("branch", "position")

    previous_week = week_start - WEEK
    return render(request, "lichca/personal_schedule.html", {
        "employee": employee,
        "form": form,
        "shifts": shifts.order_by("start_at", "code"),
        "week_start": week_start,
        "week_last_day": week_end - timedelta(days=1),
        "previous_week": previous_week if previous_week > date.min else None,
        "next_week": week_end if week_end <= date.max - WEEK else None,
    })


@login_required
@require_safe
def employee_list(request):
    employees = managed_profiles(request.user).select_related("home_branch").order_by("code")
    return render(request, "lichca/employee_list.html", {"employees": employees})


def _managed_employee(user, employee_id):
    profiles = managed_profiles(user).select_related("home_branch")
    return get_object_or_404(profiles, pk=employee_id)


@login_required
@require_safe
def employee_detail(request, employee_id):
    employee = _managed_employee(request.user, employee_id)
    evidence = employee.evidence_set.select_related("evidence_type", "verified_by").order_by("evidence_type__code", "-valid_from")
    workplaces = employee.employeebranch_set.select_related("branch").order_by("branch__code")
    return render(request, "lichca/employee_detail.html", {
        "employee": employee,
        "evidence": evidence,
        "workplaces": workplaces,
        "baseline_year": timezone.localdate(timezone=timezone.get_default_timezone()).year,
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
