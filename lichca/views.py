from datetime import UTC, date, datetime, time, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .access import employees_at, is_admin, managed_branches, managed_profiles, managed_shifts, reviewable_submissions
from .forms import (
    WEEK, AssignmentForm, BranchScheduleForm, EmployeeForm, EvidenceForm, RemoveAssignmentForm, ScheduleWeekForm,
    ShiftAdjustmentForm, ShiftBreakFormSet, ShiftCreateForm, ShiftEditForm, ShiftScheduleForm, SundayBaselineForm, SundayYearForm,
    break_start_choices, resolve_branch_time, SwapRequestForm,
)
from .models import Assignment, Branch, Employee, EmployeeAvailability, EmployeePosition, EvidenceSubmission, EvidenceType, LeaveRequest, Position, Shift, SwapRequest
from .legal_rules import pause_problems, work_intervals
from .services import (
    AssignmentRejected, adjust_published_shift, assign_employee, batch_create_and_assign_shifts, create_shift, current_assignments,
    delete_draft_shift, edit_shift, local_midnight_utc, publish_shift, published_assignment_issues, remove_assignment,
    save_employee, save_evidence, save_sunday_baseline, visible_assignment_issues,
    decide_swap, evaluate_assignment, evaluate_swap, request_swap, respond_swap, set_planned_breaks,
    share_assignment, shared_assignments, classify_evidence_record, collect_evidence_alerts,
)
from .state_tokens import shift_adjustment_token, shift_batch_create_token, shift_delete_token, shift_draft_publish_token
from .schedule_display import calendar_days
from .shift_notices import shift_change_notices, shift_receipts


class LoginView(DjangoLoginView):
    template_name = "lichca/login.html"

    def get_default_redirect_url(self):
        return reverse("lichca:home")


@never_cache
@require_safe
def home(request):
    context = {}
    if request.user.is_authenticated:
        now = timezone.now()
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        next_week_start = week_start + WEEK
        if is_admin(request.user):
            context["admin_dashboard"] = {
                "active_users": User.objects.filter(is_active=True, is_staff=False, is_superuser=False).count(),
                "branch_count": Branch.objects.count(),
                "active_employees": Employee.objects.filter(active=True).count(),
                "custom_evidence_count": EvidenceType.objects.filter(is_custom=True).count(),
            }
        pending_profiles = reviewable_submissions(request.user).filter(status=EvidenceSubmission.Status.PENDING)
        if managed_branches(request.user).exists():
            context["review_dashboard"] = {
                "pending_count": pending_profiles.count(),
                "pending": pending_profiles.select_related("employee__home_branch", "evidence_type")[:5],
            }
        branches = managed_branches(request.user)
        if branches.exists():
            shortage_shifts = (
                Shift.objects.filter(branch__in=branches, status=Shift.Status.DRAFT, end_at__gt=now)
                .annotate(headcount=Count("assignment", filter=Q(
                    assignment__removed_at__isnull=True,
                    assignment__state__in=(Assignment.State.ACTIVE, Assignment.State.PENDING),
                )))
                .filter(headcount__lt=F("required_count"))
                .select_related("branch", "position").order_by("start_at", "code")
            )
            review_shifts = Shift.objects.filter(branch__in=branches, end_at__gt=now).filter(
                Q(status=Shift.Status.OPEN) | Q(status=Shift.Status.PUBLISHED, assignment__state=Assignment.State.ACTION_REQUIRED),
            ).distinct().select_related("branch", "position").order_by("start_at", "code")
            week_shifts = _shifts_in_week(managed_shifts(request.user), week_start, timezone.get_default_timezone()).select_related("branch", "position").annotate(
                headcount=Count("assignment", filter=Q(assignment__removed_at__isnull=True, assignment__state__in=(Assignment.State.ACTIVE, Assignment.State.PENDING))),
            ).order_by("start_at", "code")
            pending_swaps_qs = SwapRequest.objects.filter(
                status=SwapRequest.Status.PENDING,
                assignment_a__shift__branch__in=branches,
                assignment_b__shift__branch__in=branches,
            ).select_related("original_a_employee", "original_b_employee", "assignment_a__shift", "assignment_b__shift").order_by("-created_at")
            pending_leaves_qs = LeaveRequest.objects.filter(
                status=LeaveRequest.Status.PENDING,
                assignment__shift__branch__in=branches,
            ).select_related("employee", "assignment__shift__branch", "assignment__shift__position").order_by("assignment__shift__start_at")
            availability_note_count = EmployeeAvailability.objects.filter(
                employee__home_branch__in=branches,
                work_date__gte=week_start,
                work_date__lt=next_week_start + WEEK,
                available=False,
            ).count()
            alerts = collect_evidence_alerts(managed_profiles(request.user))
            context["manager_dashboard"] = {
                "draft_shortage": shortage_shifts.count(), "shortage_shifts": shortage_shifts[:5],
                "review_shifts": review_shifts[:5], "review_count": review_shifts.count(),
                "week_shifts": week_shifts[:6], "week_shift_count": week_shifts.count(), "week_start": week_start,
                "pending_swaps": pending_swaps_qs.count(),
                "pending_swap_items": pending_swaps_qs[:5],
                "pending_leaves": pending_leaves_qs.count(),
                "pending_leave_items": pending_leaves_qs[:5],
                "availability_note_count": availability_note_count,
                "alerts": alerts[:5],
                "alert_count": len(alerts),
            }

        employee = Employee.objects.filter(user=request.user).first()
        if employee is not None:
            now = timezone.now()
            upcoming = Assignment.objects.filter(
                employee=employee, state=Assignment.State.ACTIVE, removed_at__isnull=True,
                shift__status__in=(Shift.Status.PUBLISHED, Shift.Status.OPEN),
                shift__start_at__gt=now,
            ).select_related("shift__branch", "shift__position").order_by("shift__start_at", "pk")
            # Use the same eligibility check as the personal calendar before showing a confirmed next shift.
            confirmed = []
            for row in upcoming:
                row.employee = employee
                if not published_assignment_issues(row.shift, row, now=now):
                    confirmed.append(row)
            my_pending_swaps = SwapRequest.objects.filter(
                status__in=(SwapRequest.Status.WAITING_PARTNER, SwapRequest.Status.PENDING),
            ).filter(
                Q(original_a_employee=employee) | Q(original_b_employee=employee)
            ).count()
            incoming_swaps = SwapRequest.objects.filter(
                status=SwapRequest.Status.WAITING_PARTNER,
                original_b_employee=employee,
            ).select_related("original_a_employee", "assignment_a__shift", "assignment_b__shift").order_by("-created_at")
            pending_leaves = LeaveRequest.objects.filter(
                employee=employee,
                status=LeaveRequest.Status.PENDING,
            ).count()
            next_week_busy_count = EmployeeAvailability.objects.filter(
                employee=employee,
                work_date__gte=next_week_start,
                work_date__lt=next_week_start + WEEK,
                available=False,
            ).count()
            personal_alerts = collect_evidence_alerts(Employee.objects.filter(pk=employee.pk))
            unread_shift_changes = shift_change_notices(employee).filter(is_read=False)
            context["employee_dashboard"] = {
                "employee": employee,
                "unread_shift_changes": unread_shift_changes[:5],
                "unread_shift_change_count": unread_shift_changes.count(),
                "upcoming_shifts": len(confirmed), "next_shift": confirmed[0].shift if confirmed else None,
                "pending_profiles": employee.evidence_submissions.filter(status=EvidenceSubmission.Status.PENDING).count(),
                "pending_swaps": my_pending_swaps,
                "incoming_swaps": incoming_swaps[:5],
                "incoming_swap_count": incoming_swaps.count(),
                "pending_leaves": pending_leaves,
                "next_week_start": next_week_start,
                "next_week_busy_count": next_week_busy_count,
                "alerts": personal_alerts,
            }
    return render(request, "lichca/home.html", context)


def _return_url(request, default):
    url = request.POST.get("next") or request.GET.get("next") or default
    return url if url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}, require_https=request.is_secure()) else default


def _shift_destination(request, shift):
    url = reverse("lichca:shift_detail", args=[shift.pk])
    if request.POST.get("next") or request.GET.get("next"):
        url += "?" + urlencode({"next": _return_url(request, reverse("lichca:shift_list"))})
    return url


def _shifts_in_week(shifts, week_start, branch_timezone):
    return shifts.filter(
        start_at__lt=local_midnight_utc(week_start + WEEK, branch_timezone),
        end_at__gt=local_midnight_utc(week_start, branch_timezone),
    )


@never_cache
@login_required
@require_safe
def shift_list(request):
    view_mode = request.GET.get("view", request.session.get("schedule_view", "list"))
    if view_mode not in ("list", "week"):
        view_mode = "list"
    if request.GET.get("view") in ("list", "week"):
        request.session["schedule_view"] = view_mode
    today = timezone.localdate()
    current_week = today - timedelta(days=today.weekday())
    data = request.GET.copy()
    if "tuan" not in data:
        data["tuan"] = current_week.isoformat()
    form = BranchScheduleForm(data, actor=request.user)
    shifts = managed_shifts(request.user)
    alerts = shifts.filter(end_at__gt=timezone.now()).filter(
        Q(status=Shift.Status.OPEN)
        | Q(status=Shift.Status.PUBLISHED, assignment__state=Assignment.State.ACTION_REQUIRED),
    ).distinct().select_related("branch").order_by("start_at", "code")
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

    assigned = Count("assignment", filter=Q(assignment__state__in=(Assignment.State.ACTIVE, Assignment.State.PENDING)))
    shifts = shifts.select_related("branch", "position").annotate(
        headcount=assigned, remaining_count=F("required_count") - assigned,
        blocked_count=Count("assignment", filter=Q(assignment__state=Assignment.State.ACTION_REQUIRED)),
    )
    shortage_only = request.GET.get("shortage") == "1"
    if shortage_only:
        shifts = shifts.exclude(status=Shift.Status.CANCELLED).filter(remaining_count__gt=0)
    shifts = list(shifts.order_by("start_at", "code"))
    filter_params = {"tuan": data.get("tuan", ""), "chi_nhanh": data.get("chi_nhanh", ""),
                     "view": view_mode}
    if shortage_only:
        filter_params["shortage"] = "1"
    week_links = []
    if week_start:
        for label, offset in (("Tuần trước", -7), ("Tuần này", 0), ("Tuần sau", 7)):
            try:
                target = current_week if offset == 0 else week_start + timedelta(days=offset)
                params = filter_params | {"tuan": target.isoformat()}
                week_links.append((label, "?" + urlencode(params)))
            except OverflowError:
                pass
    return render(request, "lichca/shift_list.html", {
        "form": form,
        "shifts": shifts,
        "calendar_days": calendar_days(shifts, week_start),
        "view_mode": view_mode, "shortage_only": shortage_only,
        "list_url": "?" + urlencode(filter_params | {"view": "list"}),
        "week_url": "?" + urlencode(filter_params | {"view": "week"}),
        "alerts": alerts,
        "week_start": week_start,
        "week_last_day": week_start + timedelta(days=6) if week_start is not None else None,
        "week_links": week_links,
        "create_query": urlencode({"day": (today if week_start == current_week else (week_start or today)).isoformat(), "chi_nhanh": data.get("chi_nhanh", ""), "next": request.get_full_path()}),
        "return_query": urlencode({"next": request.get_full_path()}),
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def shift_create(request):
    if not managed_branches(request.user).exists():
        raise PermissionDenied

    source = _managed_shift(request.user, request.GET["source"]) if request.GET.get("source", "").isdigit() else None
    return _shift_editor(request, source=source)


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def shift_batch_create(request):
    branches = list(managed_branches(request.user).order_by("code"))
    if not branches:
        raise PermissionDenied
    posting = request.method == "POST"
    raw_branch = (request.POST.get("branch") if posting else request.GET.get("chi_nhanh")) or ""
    matched_branch = next((b for b in branches if str(b.pk) == raw_branch.strip()), None)
    selected_branch = matched_branch or branches[0]
    day_str = (request.POST.get("day", "") if posting else request.GET.get("ngay", "")) or ""
    creation_key = request.POST.get("creation_key", "") if posting else shift_batch_create_token(request.user)
    try:
        day_obj = date.fromisoformat(day_str.strip())
    except ValueError:
        day_obj = None
    if not posting and day_obj is None:
        day_obj = timezone.localdate()
        day_str = day_obj.isoformat()
    start_str = request.POST.get("start_time", "").strip() if posting else "08:00"
    end_str = request.POST.get("end_time", "").strip() if posting else "14:00"
    positions = list(Position.objects.order_by("code"))

    from .availability_services import availability_conflicts, slots_for_work_intervals

    required_slots = ()
    try:
        if posting and matched_branch is None:
            raise ValidationError("Chi nhánh không hợp lệ hoặc bạn không còn quyền xếp ca tại đây.")
        if day_obj is None:
            raise ValidationError("Hãy chọn ngày làm hợp lệ.")
        st_t = time.fromisoformat(start_str)
        en_t = time.fromisoformat(end_str)
        end_day = day_obj if en_t > st_t else day_obj + timedelta(days=1)
        # For repeated times use the regular shift form, which supports choosing the fold.
        start_at = resolve_branch_time(day_obj, st_t, None)
        end_at = resolve_branch_time(end_day, en_t, None)
        required_slots = slots_for_work_intervals([(start_at, end_at)])
        if request.method == "POST" and request.POST.get("action") != "preview":
            items = []
            if len(creation_key) > 1024:
                raise ValidationError("Biểu mẫu xếp ca không hợp lệ. Hãy mở lại màn hình xếp ca.")
            for pos in positions:
                raw_cnt = (request.POST.get(f"count_{pos.pk}") or "0").strip()
                if not raw_cnt.isascii() or not raw_cnt.isdecimal() or len(raw_cnt) > 2 or int(raw_cnt) > 20:
                    raise ValidationError(f"{pos.name}: định biên phải là số nguyên từ 0 đến 20.")
                cnt = int(raw_cnt)
                emp_codes = request.POST.getlist(f"emps_{pos.pk}")
                if len(emp_codes) > cnt:
                    raise ValidationError(f"{pos.name}: số người đã chọn vượt định biên.")
                if cnt > 0:
                    items.append((pos, cnt, emp_codes))
            created = batch_create_and_assign_shifts(
                request.user, branch=selected_branch, start_at=start_at, end_at=end_at, items=items,
                creation_key=creation_key,
            )
            messages.success(request, f"Đã tạo và xếp {len(created)} ca theo vị trí tại {selected_branch.code}.")
            return redirect(f"{reverse('lichca:shift_list')}?tuan={day_obj.isoformat()}")
    except (OverflowError, ValueError, ValidationError, AssignmentRejected) as error:
        if isinstance(error, AssignmentRejected):
            msg = "; ".join(i.message for i in visible_assignment_issues(request.user, error.evaluation.issues))
        elif isinstance(error, ValidationError):
            msg = "; ".join(error.messages)
        else:
            msg = "Giờ bắt đầu/kết thúc hoặc số người không hợp lệ."
        messages.error(request, msg)

    branch_emps = list(
        employees_at(selected_branch.pk).filter(active=True)
        .prefetch_related("employee_positions__position")
        .order_by("code")
    )
    avail_by_emp = {}
    records = EmployeeAvailability.objects.filter(employee__in=branch_emps)
    has_history = set(records.values_list("employee_id", flat=True).order_by().distinct())
    for row in records.filter(work_date__in={day for day, _ in required_slots}):
        avail_by_emp.setdefault(row.employee_id, {})[(row.work_date, row.slot)] = row.available

    position_rows = []
    for pos in positions:
        pos_emps = []
        selected_codes = set(request.POST.getlist(f"emps_{pos.pk}"))
        for emp in branch_emps:
            emp_pos_ids = {ep.position_id for ep in emp.employee_positions.all()}
            if emp_pos_ids and pos.pk not in emp_pos_ids:
                continue
            missing_weeks, busy = availability_conflicts(
                required_slots, avail_by_emp.get(emp.pk, {}), has_history=emp.pk in has_history,
            )
            notes = []
            if missing_weeks:
                notes.append("Chưa xác nhận đủ lịch báo bận cho ca")
            if busy:
                notes.append("Đã báo bận trong khoảng làm việc của ca")
            pos_emps.append({
                "code": emp.code,
                "display_name": emp.display_name,
                "is_available": not (missing_weeks or busy),
                "avail_note": "; ".join(notes),
                "selected": emp.code in selected_codes,
            })
        position_rows.append({"position": pos, "count": request.POST.get(f"count_{pos.pk}", 0), "employees": pos_emps})

    return render(request, "lichca/shift_batch.html", {
        "creation_key": creation_key,
        "branches": branches,
        "selected_branch": selected_branch,
        "day_str": day_str,
        "start_time": start_str,
        "end_time": end_str,
        "position_rows": position_rows,
    })


def _managed_shift(user, shift_id):
    shifts = managed_shifts(user).select_related("branch", "position", "published_by")
    return get_object_or_404(shifts, pk=shift_id)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def shift_edit(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    if shift.status != Shift.Status.DRAFT:
        raise PermissionDenied("Chỉ có thể sửa ca nháp.")

    return _shift_editor(request, shift=shift)


def _shift_editor(request, shift=None, source=None):
    original = list((shift or source).break_intervals) if shift or source else []
    initial = {}
    if source:
        start, end = timezone.localtime(source.start_at), timezone.localtime(source.end_at)
        initial = {"branch": source.branch_id, "position": source.position_id, "day": start.date(),
                   "start_time": start.time(), "end_time": end.time(), "required_count": source.required_count,
                   "start_fold": str(start.fold), "end_fold": str(end.fold)}
        if end.date() != start.date() + timedelta(days=end.time() <= start.time()):
            initial["end_day"] = end.date()
    elif not shift:
        branch = managed_branches(request.user).filter(code=request.GET.get("chi_nhanh")).first()
        if branch:
            initial["branch"] = branch.pk
        if request.GET.get("day"):
            initial["day"] = request.GET["day"]
    data = request.POST if request.method == "POST" else None
    action = request.POST.get("action")
    preparing = action in {"preview", "add_break"}
    if shift:
        form = ShiftEditForm(data, instance=shift)
    else:
        form = ShiftCreateForm(data, actor=request.user, initial=initial)
    valid = form.is_valid() if data is not None and not preparing else False
    candidate = form.instance if valid else (shift or source)
    schedule_valid = valid
    if data is not None and form.compact:
        schedule = ShiftScheduleForm(data)
        schedule_valid = schedule.is_valid()
        if schedule_valid:
            candidate = schedule.instance
        if preparing:
            valid = schedule_valid
            if action == "preview":
                form = schedule
    break_day = (data or {}).get("break_day", "")
    if data is None and candidate:
        break_day = timezone.localtime(candidate.start_at).date().isoformat()
    breakset = None
    preview = None
    compact = form.compact
    if candidate and (schedule_valid or data is None):
        rows = []
        for start, end in original:
            minutes = (end.astimezone(UTC) - start.astimezone(UTC)).total_seconds() / 60
            rows.append({"start": start.astimezone(UTC).isoformat(),
                         "duration": str(int(minutes)) if minutes in {15, 30, 45, 60} else "stored"})
        break_data = data if compact and data is not None else None
        if schedule_valid and compact and data.get("break_day"):
            break_data = data.copy()
            try:
                old_day = date.fromisoformat(data["break_day"])
                new_day = timezone.localtime(candidate.start_at).date()
                for index in range(min(int(data.get("breaks-TOTAL_FORMS", "0")), 1000)):
                    key = f"breaks-{index}-start"
                    if break_data.get(key) and old_day != new_day:
                        at = timezone.localtime(datetime.fromisoformat(break_data[key]))
                        shifted = new_day + (at.date() - old_day)
                        break_data[key] = resolve_branch_time(shifted, at.time(), str(at.fold)).isoformat()
                break_day = new_day.isoformat()
            except (ValueError, OverflowError, ValidationError):
                form.add_error(None, "Không thể chuyển giờ nghỉ sang ngày mới. Hãy kiểm tra lại từng lần nghỉ.")
                valid = schedule_valid = False
        elif schedule_valid and compact:
            break_day = timezone.localtime(candidate.start_at).date().isoformat()
        breakset = ShiftBreakFormSet(break_data, prefix="breaks", initial=rows, shift=candidate, original=original)
        if data is None:
            candidate._planned_breaks = original
        elif schedule_valid and compact:
            if breakset.is_valid():
                try:
                    set_planned_breaks(candidate, breakset.intervals)
                    if action != "add_break":
                        form.cleaned_data["breaks"] = candidate.break_intervals
                except ValidationError as error:
                    form.add_error(None, " ".join(error.messages))
                    valid = schedule_valid = False
            else:
                valid = schedule_valid = False
        if (schedule_valid or data is None) and candidate.start_at and candidate.end_at:
            preview = _schedule_preview(candidate)
    if request.POST.get("action") == "preview":
        displayed = breakset.intervals if valid and compact and breakset is not None else (candidate.break_intervals if valid else [])
        return JsonResponse({"valid": valid, "summary": preview,
                             "errors": form.errors, "break_errors": [row.errors for row in breakset] if breakset else [],
                             "non_form_errors": list(breakset.non_form_errors()) if breakset else [],
                             "choices": break_start_choices(candidate, candidate.break_intervals) if valid else [],
                             "starts": [pair[0].isoformat() for pair in displayed],
                             "ends": [pair[1].isoformat() for pair in displayed],
                             "row_starts": [row["start"].value() for row in breakset] if valid and breakset is not None else [],
                             "row_ends": [row.cleaned_data.get("interval", (None, None))[1] for row in breakset] if valid and breakset is not None else [],
                             "break_day": timezone.localtime(candidate.start_at).date().isoformat() if valid else None})
    if request.POST.get("action") == "add_break" and valid and compact:
        # Preparing another row preserves input without requiring job/profile fields yet.
        form = ShiftEditForm(instance=shift) if shift else ShiftCreateForm(actor=request.user)
        form.initial.update(data.dict())
        expanded = break_data.copy()
        index = breakset.total_form_count()
        expanded["breaks-TOTAL_FORMS"] = str(index + 1)
        expanded[f"breaks-{index}-start"] = preview["suggested_start"]
        expanded[f"breaks-{index}-duration"] = "30"
        breakset = ShiftBreakFormSet(expanded, prefix="breaks", initial=rows, shift=candidate, original=original)
        valid = False
    elif valid:
        try:
            if shift:
                saved = edit_shift(request.user, shift.code, **form.cleaned_data)
            else:
                saved = create_shift(request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, " ".join(error.messages))
        except AssignmentRejected as error:
            for issue in visible_assignment_issues(request.user, error.evaluation.issues):
                field = issue.field if issue.field in form.fields else None
                message = issue.message
                if issue.employee and issue.employee not in message:
                    message = f"{issue.employee} · {message}"
                form.add_error(field, ValidationError(message, code=issue.code))
        else:
            messages.success(request, f"Đã lưu ca nháp {saved.code}.")
            return redirect(_shift_destination(request, saved))
    if breakset is None:
        # A valid empty candidate supplies the widgets even before hours are chosen.
        dummy = Shift(start_at=timezone.now(), end_at=timezone.now() + timedelta(hours=8))
        breakset = ShiftBreakFormSet(data if compact and data is not None else None, prefix="breaks", shift=dummy, original=original)
    return render(request, "lichca/shift_form.html", {
        "form": form, "breakset": breakset, "shift": shift, "source": source, "preview": preview,
        "break_day": break_day,
        "next": _return_url(request, reverse("lichca:shift_list")),
        "page_title": "Sửa ca nháp" if shift else ("Tạo ca tương tự" if source else "Tạo ca nháp"),
    })


def _schedule_preview(shift):
    intervals = work_intervals(shift)
    gross = shift.end_at.astimezone(UTC) - shift.start_at.astimezone(UTC)
    work = sum((end - start for start, end in intervals), timedelta())
    suggestions = sorted(intervals, key=lambda pair: pair[1] - pair[0], reverse=True)
    suggested = ""
    if suggestions and suggestions[0][1] - suggestions[0][0] > timedelta(minutes=30):
        start, end = suggestions[0]
        middle = (end - start - timedelta(minutes=30)) / 2
        steps = int(middle.total_seconds() // 900)
        suggested = (start + (timedelta(minutes=15 * steps) if steps else middle)).isoformat()
    warnings = pause_problems(shift)
    if work > timedelta(hours=10):
        warnings.append("Giờ làm thực vượt trần 10 giờ; không thể phân công nhân viên vào ca này.")
    elif work > timedelta(hours=8):
        warnings.append("Ca trên 8 giờ làm thực: cần kiểm kỳ bình quân và điều kiện riêng của từng nhân viên khi phân công, công bố.")
    return {"gross": gross.total_seconds() / 60, "pause": (gross - work).total_seconds() / 60,
            "work": work.total_seconds() / 60, "warnings": warnings, "suggested_start": suggested,
            "end_label": timezone.localtime(shift.end_at).strftime("%H:%M ngày %d/%m/%Y")}


def _render_shift(request, shift, form=None, *, removal_form=None, publication_issues=(), eligibility_issues=(), adjustment_errors=()):
    detail_url = _shift_destination(request, shift)
    assignments = list(current_assignments(shift).select_related("employee").order_by("employee__code"))
    now = timezone.now()
    reviews = {row.pk: published_assignment_issues(shift, row, now=now) for row in assignments}
    review_issues = tuple(issue for issues in reviews.values() for issue in issues)
    for row in assignments:
        row.needs_action = bool(reviews[row.pk])
    headcount = sum(not row.needs_action for row in assignments) if shift.status != Shift.Status.CANCELLED else 0
    can_fill = shift.status == Shift.Status.DRAFT or (shift.status == Shift.Status.OPEN and shift.start_at > now)
    can_publish = can_fill and shift.start_at > now
    can_adjust = shift.start_at > now and shift.status in (Shift.Status.PUBLISHED, Shift.Status.OPEN)
    can_reduce_or_cancel = (
        shift.start_at > now and shift.status in (Shift.Status.OPEN, Shift.Status.PUBLISHED)
        and managed_branches(request.user).filter(pk=shift.branch_id).exists()
    )
    events = shift.events.select_related("assignment__employee", "actor").order_by("-pk")
    revision = events.values_list("pk", flat=True).first()
    token = shift_adjustment_token(shift, assignments, revision) if can_adjust or can_reduce_or_cancel else None
    publication_token = shift_draft_publish_token(shift, assignments) if can_publish and shift.status == Shift.Status.DRAFT else None
    if form is None and can_fill:
        form = AssignmentForm(branch_id=shift.branch_id)
    assigned_ids = {row.employee_id for row in assignments}
    candidates = []
    if can_fill:
        contact_ids = set(managed_profiles(request.user).values_list("pk", flat=True))
        for employee in employees_at(shift.branch_id).filter(active=True).exclude(pk__in=assigned_ids).prefetch_related("employee_positions").order_by("code"):
            emp_pos_ids = {ep.position_id for ep in employee.employee_positions.all()}
            if emp_pos_ids and shift.position_id not in emp_pos_ids:
                continue
            evaluation = evaluate_assignment(employee, shift)
            issues = list(visible_assignment_issues(request.user, evaluation.issues))
            links = []
            if managed_profiles(request.user).filter(pk=employee.pk).exists():
                params = urlencode({"next": detail_url})
                links.append(("Bổ sung hồ sơ", reverse("lichca:employee_detail", args=[employee.pk]) + "?" + params))
                for issue in issues:
                    if issue.code == "SUNDAY_DATA_MISSING":
                        params = urlencode({"year": issue.actual[:4], "next": detail_url})
                        links.append(("Bổ sung lịch nền", reverse("lichca:employee_sundays", args=[employee.pk]) + "?" + params))
            contact_url = ""
            if employee.pk in contact_ids:
                contact_url = reverse("lichca:employee_detail", args=[employee.pk]) + "?" + urlencode({"next": detail_url})
            candidates.append({"employee": employee, "status": evaluation.status, "issues": issues, "links": links,
                               "contact_url": contact_url})
        candidates.sort(key=lambda row: (row["status"] != "OK", row["employee"].code))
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
        "can_fill": can_fill, "can_adjust": can_adjust, "adjustment_token": token,
        "publication_token": publication_token, "can_publish": can_publish,
        "can_reduce_or_cancel": can_reduce_or_cancel,
        "adjustment_errors": adjustment_errors, "events": events,
        "shift_receipts": shift_receipts(shift),
        "roster_count": len(assignments),
        "assignments": assignments,
        "form": form,
        "removal_form": removal_form,
        "publication_issues": tuple(visible_assignment_issues(request.user, publication_issues)),
        "review_issues": tuple(visible_assignment_issues(request.user, review_issues)),
        "baseline_links": baseline_links,
        "candidates": candidates, "next": _return_url(request, reverse("lichca:shift_list")),
        "eligible_candidates": [row for row in candidates if row["status"] == "OK"],
        "blocked_candidates": [row for row in candidates if row["status"] != "OK"],
        "detail_url": detail_url,
        "context_query": urlencode({"next": _return_url(request, reverse("lichca:shift_list"))}) if request.GET.get("next") or request.POST.get("next") else "",
    })


@never_cache
@login_required
@require_safe
def shift_detail(request, shift_id):
    return _render_shift(request, _managed_shift(request.user, shift_id))


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def shift_delete(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    errors = []
    if request.method == "POST":
        try:
            delete_draft_shift(request.user, shift.code, expected_state=request.POST.get("expected_state"))
        except AssignmentRejected as error:
            errors = [issue.message for issue in visible_assignment_issues(request.user, error.evaluation.issues)]
        except ValidationError as error:
            errors = error.messages
        else:
            messages.success(request, f"Đã xóa ca nháp {shift.code} và các phân công nháp.")
            return redirect(_return_url(request, reverse("lichca:shift_list")))
        shift = _managed_shift(request.user, shift_id)
    return render(request, "lichca/shift_delete.html", {
        "shift": shift, "assignments": current_assignments(shift).select_related("employee").order_by("employee__code"),
        "expected_state": shift_delete_token(shift), "errors": errors,
        "next": _return_url(request, reverse("lichca:shift_list")),
    })


@login_required
@require_POST
def shift_assign(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    selected_codes = [c.strip() for c in request.POST.getlist("employees") if c.strip()]
    if selected_codes:
        added = 0
        for emp_code in selected_codes:
            try:
                assign_employee(request.user, shift.code, emp_code)
                added += 1
            except AssignmentRejected as error:
                for issue in visible_assignment_issues(request.user, error.evaluation.issues):
                    messages.error(request, issue.message)
                break
        if added:
            messages.success(request, f"Đã phân công {added} nhân viên vào {shift.code}.")
        return redirect(_shift_destination(request, shift))

    form = AssignmentForm(request.POST, branch_id=shift.branch_id)
    eligibility_issues = ()
    if form.is_valid():
        try:
            assignment, _ = assign_employee(request.user, shift.code, form.cleaned_data["employee"])
        except AssignmentRejected as error:
            eligibility_issues = error.evaluation.issues
            for issue in visible_assignment_issues(request.user, error.evaluation.issues):
                form.add_error("employee", ValidationError(issue.message, code=issue.code))
        else:
            messages.success(request, f"Đã phân công {assignment.employee.code} vào {shift.code}.")
            return redirect(_shift_destination(request, shift))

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
            for issue in visible_assignment_issues(request.user, error.evaluation.issues):
                form.add_error("assignment", ValidationError(issue.message, code=issue.code))
        else:
            messages.success(request, f"Đã bỏ phân công {assignment.employee.code} khỏi {shift.code}.")
            return redirect(_shift_destination(request, shift))
    return _render_shift(request, _managed_shift(request.user, shift_id), removal_form=form)


@login_required
@require_POST
def shift_adjust(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    form = ShiftAdjustmentForm(request.POST)
    if not form.is_valid():
        errors = [error for field_errors in form.errors.values() for error in field_errors]
    else:
        try:
            shift = adjust_published_shift(request.user, shift.code, **form.cleaned_data)
        except AssignmentRejected as error:
            errors = [issue.message for issue in visible_assignment_issues(request.user, error.evaluation.issues)]
        except ValidationError as error:
            errors = error.messages
        else:
            feedback = {
                "remove": "Đã gỡ phân công không hợp lệ. Hãy chọn người thay hoặc giảm định biên rồi công bố cập nhật.",
                "reduce": "Đã lưu định biên mới. Hãy kiểm tra và công bố cập nhật.",
                "cancel": f"Đã hủy ca {shift.code}.",
            }
            messages.success(request, feedback[form.cleaned_data["action"]])
            return redirect(_shift_destination(request, shift))
    return _render_shift(request, _managed_shift(request.user, shift_id), adjustment_errors=errors)


@login_required
@require_POST
def shift_publish(request, shift_id):
    shift = _managed_shift(request.user, shift_id)
    try:
        publish_shift(request.user, shift.code, expected_state=request.POST.get("expected_state", ""))
    except AssignmentRejected as error:
        return _render_shift(
            request, _managed_shift(request.user, shift_id), publication_issues=error.evaluation.issues,
        )
    except ValidationError as error:
        return _render_shift(request, _managed_shift(request.user, shift_id), adjustment_errors=error.messages)

    messages.success(request, f"Ca {shift.code} đã được công bố.")
    return redirect(_shift_destination(request, shift))


@never_cache
@login_required
@require_safe
def personal_schedule(request):
    from .models import CompensationDebt, ProtectedRest
    employee = get_object_or_404(Employee, user=request.user)
    branch_timezone = timezone.get_default_timezone()
    today = timezone.localdate(timezone=branch_timezone)
    current_week = today - timedelta(days=today.weekday())
    form_data = request.GET if "tuan" in request.GET else None
    form = ScheduleWeekForm(form_data, initial={"tuan": current_week})
    selected_week = form.cleaned_data["tuan"] if form.is_valid() else None
    week_start = selected_week or current_week
    week_end = week_start + WEEK

    shifts_this_week = _shifts_in_week(Shift.objects.exclude(status=Shift.Status.DRAFT), week_start, branch_timezone)
    assignments = Assignment.objects.filter(employee=employee, shift__in=shifts_this_week).select_related(
        "shift__branch", "shift__position",
    ).order_by("shift__start_at", "shift__code", "pk")
    shifts, notices = [], []
    now = timezone.now()
    latest_by_shift = {row.shift_id: row for row in assignments}
    for assignment in latest_by_shift.values():
        assignment.employee = employee
        shift = assignment.shift
        if shift.status == Shift.Status.CANCELLED:
            if assignment.state != Assignment.State.PENDING:
                notices.append((shift, "Ca đã hủy"))
        elif assignment.state == Assignment.State.REMOVED:
            notices.append((shift, "Bạn đã được gỡ khỏi ca"))
        elif assignment.state == Assignment.State.PENDING:
            notices.append((shift, "Chờ công bố. Chưa nhận ca"))
        elif published_assignment_issues(shift, assignment, now=now):
            notices.append((shift, "Không được làm ca này. Liên hệ quản lý"))
        else:
            shift.personal_assignment = assignment
            shifts.append(shift)

    previous_week = week_start - WEEK
    return render(request, "lichca/personal_schedule.html", {
        "employee": employee,
        "form": form,
        "shifts": shifts, "notices": notices,
        "week_start": week_start,
        "week_last_day": week_end - timedelta(days=1),
        "previous_week": previous_week if previous_week > date.min else None,
        "next_week": week_end if week_end <= date.max - WEEK else None,
        "now": now,
        "protected_rests": ProtectedRest.objects.filter(employee=employee, compensationdebt__status="FULFILLED",
            start_at__lt=local_midnight_utc(week_end, branch_timezone), end_at__gt=local_midnight_utc(week_start, branch_timezone)).distinct().order_by("start_at"),
        "compensation_debts": CompensationDebt.objects.filter(employee=employee, status__in=["OPEN", "OVERDUE"]).order_by("due_at"),
    })


@login_required
@require_safe
def employee_list(request):
    profiles = managed_profiles(request.user)
    profile_ids = set(profiles.values_list("pk", flat=True))
    employees = profiles.select_related("home_branch").order_by("code")
    alerts = collect_evidence_alerts(profiles)
    alerts_by_emp = {}
    for alert in alerts:
        emp_id = alert["employee"].pk
        bucket = alerts_by_emp.setdefault(emp_id, {"expired": 0, "warning": 0})
        if alert["code"] == "EXPIRED":
            bucket["expired"] += 1
        else:
            bucket["warning"] += 1
    employees = list(employees)
    for emp in employees:
        emp.can_view_profile = emp.pk in profile_ids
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
    evidence = list(employee.evidence_set.select_related("evidence_type", "verified_by").order_by("evidence_type__code", "-valid_from"))
    for record in evidence:
        record.status_code, record.status_label, record.status_tone = classify_evidence_record(record, today=today)
    alerts = collect_evidence_alerts(Employee.objects.filter(pk=employee.pk), today=today)
    workplaces = employee.employeebranch_set.select_related("branch").order_by("branch__code")
    return render(request, "lichca/employee_detail.html", {
        "employee": employee,
        "evidence": evidence, "alerts": alerts,
        "workplaces": workplaces,
        "can_edit": managed_profiles(request.user).filter(pk=employee.pk).exists(),
        "baseline_year": timezone.localdate(timezone=timezone.get_default_timezone()).year,
        "next": _return_url(request, ""),
        "context_query": urlencode({"next": _return_url(request, reverse("lichca:employee_detail", args=[employee.pk]))}) if request.GET.get("next") else "",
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
    if year_form.is_valid():
        year = year_form.cleaned_data["year"]
        records = list(employee.sundaybaseline_set.filter(sunday_date__year=year))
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
                if request.POST.get("next"):
                    return redirect(_return_url(request, reverse("lichca:employee_detail", args=[employee.pk])))
                return redirect(reverse("lichca:employee_sundays", args=[employee.pk]) + f"?year={year}")
    return render(request, "lichca/sunday_baseline.html", {
        "employee": employee, "year_form": year_form, "form": form,
        "next": _return_url(request, reverse("lichca:employee_detail", args=[employee.pk])),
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
            return redirect(_return_url(request, reverse("lichca:employee_detail", args=[saved.pk])))
    return render(request, "lichca/profile_form.html", {
        "employee": employee, "form": form,
        "page_title": "Sửa hồ sơ" if employee is not None else "Tạo hồ sơ",
        "submit_label": "Lưu hồ sơ",
        "reload_url": request.path if employee_id is not None else None,
        "next": _return_url(request, reverse("lichca:employee_detail", args=[employee_id]) if employee_id else reverse("lichca:employee_list")),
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
            return redirect(_return_url(request, reverse("lichca:employee_detail", args=[employee.pk])))
    return render(request, "lichca/profile_form.html", {
        "employee": employee, "form": form,
        "page_title": "Sửa minh chứng" if evidence is not None else "Thêm minh chứng",
        "submit_label": "Lưu minh chứng", "show_renewal_hint": evidence is None,
        "reload_url": request.path if evidence_id is not None else None,
        "next": _return_url(request, reverse("lichca:employee_detail", args=[employee.pk])),
    })


def _my_assignment(request, code):
    return get_object_or_404(Assignment.objects.select_related("shift__branch", "shift__position", "employee"),
                             public_code=code, employee__user=request.user)


@never_cache
@login_required
@require_POST
def assignment_share(request, code):
    assignment = _my_assignment(request, code)
    try:
        share_assignment(request.user, code, available=request.POST.get("available") == "1")
    except AssignmentRejected:
        messages.error(request, "Ca chưa thể chia sẻ đổi. Hãy liên hệ quản lý kiểm tra điều kiện.")
    else:
        messages.success(request, "Đã cập nhật trạng thái sẵn sàng đổi.")
    return redirect(_return_url(request, reverse("lichca:personal_schedule")))


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def swap_create(request, code):
    own = _my_assignment(request, code)
    if (own.shift.status != Shift.Status.PUBLISHED or own.shift.start_at <= timezone.now()
            or own.removed_at is not None or own.state != Assignment.State.ACTIVE):
        raise PermissionDenied("Chỉ đề nghị đổi ca tương lai đã công bố.")
    local_start = timezone.localtime(own.shift.start_at)
    week_monday = local_start.date() - timedelta(days=local_start.weekday())
    zone = timezone.get_default_timezone()
    week_start_dt = timezone.make_aware(datetime.combine(week_monday, time.min), zone)
    week_end_dt = week_start_dt + timedelta(days=7)
    targets = (
        shared_assignments()
        .filter(
            shift__branch=own.shift.branch,
            shift__position=own.shift.position,
            shift__start_at__gte=week_start_dt,
            shift__start_at__lt=week_end_dt,
        )
        .exclude(employee=own.employee)
        .exclude(shift=own.shift)
    )
    error = None
    selected = None
    if request.method == "POST":
        target_code = request.POST.get("target", "").strip()
        send = request.POST.get("action") == "send"
        if send and target_code:
            existing = _visible_swaps(request).filter(
                Q(assignment_a=own, assignment_b__public_code__iexact=target_code)
                | Q(assignment_b=own, assignment_a__public_code__iexact=target_code),
                status__in=[SwapRequest.Status.WAITING_PARTNER, SwapRequest.Status.PENDING],
            ).first()
            if existing:
                messages.info(request, "Đề nghị cho hai ca này đang được xử lý.")
                return redirect("lichca:swap_detail", swap_id=existing.pk)
        selected = targets.filter(public_code__iexact=target_code).first()
        if selected is None:
            error = "Ca vừa ngừng chia sẻ hoặc đã thay đổi."
        elif send:
            try:
                swap = request_swap(request.user, code, selected.public_code)
            except AssignmentRejected as rejected:
                if rejected.evaluation.issues[0].code == "SWAP_DUPLICATE":
                    existing = _visible_swaps(request).filter(
                        Q(assignment_a=own, assignment_b=selected) | Q(assignment_a=selected, assignment_b=own),
                        status__in=[SwapRequest.Status.WAITING_PARTNER, SwapRequest.Status.PENDING],
                    ).first()
                    if existing:
                        messages.info(request, "Đề nghị cho hai ca này đang được xử lý.")
                        return redirect("lichca:swap_detail", swap_id=existing.pk)
                error = rejected.evaluation.issues[0].message
                if rejected.evaluation.issues[0].code in {"SWAP_UNAVAILABLE", "SWAP_NOT_SHARED"}:
                    selected = None
            else:
                messages.success(request, "Đã gửi đề nghị. Đang chờ đối tác xác nhận.")
                return redirect("lichca:swap_detail", swap_id=swap.pk)
    return render(request, "lichca/swap_create.html", {"own": own, "targets": targets.order_by("shift__start_at"),
                                                        "selected": selected, "error": error})


def _visible_swaps(request, *, manager=False):
    swaps = SwapRequest.objects.select_related(
        "assignment_a__shift__branch", "assignment_a__shift__position", "assignment_b__shift__branch", "assignment_b__shift__position",
        "assignment_a__employee", "assignment_b__employee", "original_a_employee", "original_b_employee",
        "partner_responded_by", "decided_by",
    ).prefetch_related("assignment_a__shift__breaks", "assignment_b__shift__breaks")
    if manager:
        branches = managed_branches(request.user)
        if not branches.exists():
            raise PermissionDenied
        return swaps.filter(assignment_a__shift__branch__in=branches, assignment_b__shift__branch__in=branches)
    return swaps.filter(Q(original_a_employee__user=request.user) | Q(original_b_employee__user=request.user))


@never_cache
@login_required
@require_safe
def swap_list(request, manager=False):
    swaps = _visible_swaps(request, manager=manager).order_by("-created_at", "-pk")
    status = request.GET.get("status", "")
    if status in SwapRequest.Status.values:
        swaps = swaps.filter(status=status)
    return render(request, "lichca/swap_list.html", {"swaps": swaps, "manager": manager,
                                                       "statuses": SwapRequest.Status.choices, "selected_status": status})


@never_cache
@login_required
@require_safe
def swap_detail(request, swap_id):
    # A branch role must not erase the employee's access to their own request.
    swap = None
    if managed_branches(request.user).exists():
        swap = _visible_swaps(request, manager=True).filter(pk=swap_id).first()
    manager = swap is not None
    if swap is None:
        swap = get_object_or_404(_visible_swaps(request), pk=swap_id)
    return _render_swap_detail(request, swap, manager=manager)


def _render_swap_detail(request, swap, *, manager, reason=""):
    issues = ()
    if manager and swap.status == SwapRequest.Status.PENDING:
        try:
            issues = evaluate_swap(swap)
        except AssignmentRejected as error:
            issues = error.evaluation.issues
        issues = tuple(visible_assignment_issues(request.user, issues))
    return render(request, "lichca/swap_detail.html", {
        "swap": swap, "manager": manager, "issues": issues, "reason": reason,
        "can_respond": swap.status == SwapRequest.Status.WAITING_PARTNER and swap.original_b_employee.user_id == request.user.pk,
    })


@login_required
@require_POST
def swap_respond(request, swap_id):
    get_object_or_404(_visible_swaps(request), pk=swap_id)
    action = request.POST.get("action")
    if action not in {"accept", "decline"}:
        raise PermissionDenied
    try:
        respond_swap(request.user, swap_id, accept=action == "accept")
    except AssignmentRejected:
        messages.error(request, "Ca đã thay đổi. Hãy từ chối đề nghị cũ và lập đề nghị mới.")
    return redirect("lichca:swap_detail", swap_id=swap_id)


@login_required
@require_POST
def swap_decide(request, swap_id, action=None):
    get_object_or_404(_visible_swaps(request, manager=True), pk=swap_id)
    action = action or request.POST.get("action")
    if action not in {"approve", "reject"}:
        raise PermissionDenied
    reason = request.POST.get("reason", "")
    try:
        decide_swap(request.user, swap_id, approve=action == "approve", reason=reason)
    except AssignmentRejected as error:
        for issue in visible_assignment_issues(request.user, error.evaluation.issues):
            messages.error(request, issue.message)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Đã ghi nhận quyết định đổi ca.")
        return redirect("lichca:swap_detail", swap_id=swap_id)
    swap = get_object_or_404(_visible_swaps(request, manager=True), pk=swap_id)
    return _render_swap_detail(request, swap, manager=True, reason=reason)


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def swap_create_legacy(request):
    employee = get_object_or_404(Employee, user=request.user, active=True)
    if request.method != "POST":
        code = request.GET.get("phan_cong")
        if code:
            own = _my_assignment(request, code)
            return redirect("lichca:swap_create", code=own.public_code)
        return redirect("lichca:personal_schedule")
    form = SwapRequestForm(request.POST, employee=employee)
    if form.is_valid():
        try:
            swap = request_swap(request.user, form.cleaned_data["assignment_a"].public_code,
                                form.cleaned_data["assignment_b_code"])
        except (AssignmentRejected, ValidationError) as error:
            if isinstance(error, AssignmentRejected):
                for issue in error.evaluation.issues:
                    form.add_error(None, issue.message)
            else:
                form.add_error(None, error)
        else:
            return redirect("lichca:swap_detail", swap_id=swap.pk)
    return render(request, "lichca/swap_form.html", {"employee": employee, "form": form})


@login_required
@require_POST
def swap_approve(request, swap_id):
    if not _visible_swaps(request, manager=True).filter(pk=swap_id).exists():
        raise PermissionDenied
    return swap_decide(request, swap_id, action="approve")


@login_required
@require_POST
def swap_reject(request, swap_id):
    if not _visible_swaps(request, manager=True).filter(pk=swap_id).exists():
        raise PermissionDenied
    return swap_decide(request, swap_id, action="reject")
