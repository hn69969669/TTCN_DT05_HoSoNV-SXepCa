from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .access import reviewable_submissions, visible_submissions
from .models import Employee, EvidenceSubmission
from .private_files import CONTENT_TYPES
from .profile_forms import ContactForm, EvidenceDecisionForm, EvidenceSubmissionForm
from .profile_services import decide_evidence, own_employee, save_contact, submit_evidence
from .services import classify_evidence_record, collect_evidence_alerts


def _form_error(form, error):
    if hasattr(error, "error_dict"):
        for field, errors in error.error_dict.items():
            form.add_error(field if field in form.fields else None, errors)
    else:
        form.add_error(None, error)


def _optional_record(queryset, value, **filters):
    if not value:
        return None
    try:
        pk = int(value)
    except (ValueError, TypeError) as error:
        raise Http404 from error
    if not 0 < pk < 2**63:
        raise Http404
    return get_object_or_404(queryset, pk=pk, **filters)


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def my_profile(request):
    employee = own_employee(request.user)
    form = ContactForm(request.POST if request.method == "POST" else None, instance=employee)
    if request.method == "POST" and form.is_valid():
        try:
            save_contact(request.user, **form.cleaned_data)
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, "Đã lưu thông tin liên hệ.")
            return redirect("lichca:my_profile")
    evidence = list(employee.evidence_set.select_related("evidence_type", "verified_by").order_by("evidence_type__category", "evidence_type__code", "-valid_from"))
    for record in evidence:
        record.status_code, record.status_label, record.status_tone = classify_evidence_record(record)
    submissions = employee.evidence_submissions.select_related("evidence_type", "decided_by", "approved_evidence").all()
    return render(request, "lichca/my_profile.html", {
        "employee": employee, "form": form, "evidence": evidence, "submissions": submissions,
        "alerts": collect_evidence_alerts(Employee.objects.filter(pk=employee.pk)),
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def evidence_submit(request):
    employee = own_employee(request.user)
    renewal = _optional_record(employee.evidence_set, request.GET.get("renewal"))
    previous = _optional_record(employee.evidence_submissions, request.GET.get("previous"), status=EvidenceSubmission.Status.RETURNED)
    if previous:
        renewal = previous.renewal_of
    form = EvidenceSubmissionForm(request.POST if request.method == "POST" else None, request.FILES or None,
                                  employee=employee, renewal=renewal, previous=previous, category=request.GET.get("category"))
    if request.method == "POST" and form.is_valid():
        try:
            submit_evidence(request.user, **form.cleaned_data)
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, "Đã gửi để xác nhận. Hồ sơ đã duyệt hiện có tiếp tục được dùng để xếp ca.")
            return redirect("lichca:my_profile")
    return render(request, "lichca/evidence_submit.html", {"employee": employee, "form": form, "previous": previous, "renewal": renewal})


@never_cache
@login_required
@require_safe
def evidence_queue(request):
    from .access import managed_branches
    from django.core.exceptions import PermissionDenied
    if not managed_branches(request.user).exists():
        raise PermissionDenied
    pending = reviewable_submissions(request.user).filter(status=EvidenceSubmission.Status.PENDING)
    return render(request, "lichca/evidence_queue.html", {
        "submissions": pending.select_related("employee__home_branch", "evidence_type"),
        "pending_count": pending.count(),
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def evidence_review(request, submission_id):
    submission = get_object_or_404(reviewable_submissions(request.user).select_related("employee__home_branch", "evidence_type", "submitted_by", "decided_by", "renewal_of"), pk=submission_id)
    form = EvidenceDecisionForm(request.POST if request.method == "POST" else None, submission=submission)
    if request.method == "POST" and form.is_valid():
        try:
            decide_evidence(request.user, submission.pk, **form.cleaned_data)
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, "Đã xác nhận hồ sơ." if form.cleaned_data["action"] == "approve" else "Đã trả lại kèm lý do.")
            return redirect("lichca:evidence_review", submission_id=submission.pk)
    current_evidence = submission.employee.evidence_set.select_related("evidence_type", "verified_by").order_by("evidence_type__code", "-valid_from")
    return render(request, "lichca/evidence_review.html", {"submission": submission, "form": form, "current_evidence": current_evidence,
                                                          "can_decide": submission.status == EvidenceSubmission.Status.PENDING})


@never_cache
@login_required
@require_safe
def evidence_attachment(request, submission_id):
    submission = get_object_or_404(visible_submissions(request.user), pk=submission_id)
    if not submission.attachment:
        raise Http404
    try:
        handle = submission.attachment.open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    suffix = Path(submission.attachment.name).suffix.lower()
    response = FileResponse(handle, as_attachment=True, filename=f"minh-chung-{submission.pk}{suffix}", content_type=CONTENT_TYPES.get(suffix, "application/octet-stream"))
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "sandbox; default-src 'none'"
    return response
