from django.contrib import admin
from django.db.models import Count, Q

from . import models


admin.site.site_header = "DT05 · Quản trị hệ thống"
admin.site.site_title = "Quản trị DT05"
admin.site.index_title = "Quản trị hệ thống"


class TechnicalReadOnlyAdmin(admin.ModelAdmin):
    """Inspect all demo branches using the local technical administrator."""

    actions = None
    list_select_related = True
    change_list_template = "admin/dt05_change_list.html"
    change_form_template = "admin/dt05_change_form.html"

    def has_view_permission(self, request, obj=None):
        user = request.user
        if user.is_superuser:
            return True
        if not user.is_staff or not user.has_perm(f"lichca.view_{self.opts.model_name}"):
            return False
        # A business account keeps its branch scope even if staff permissions are granted.
        if not hasattr(request, "_dt05_technical_account"):
            request._dt05_technical_account = (
                not models.ManagerBranch.objects.filter(user=user).exists()
                and not models.Employee.objects.filter(user=user).exists()
            )
        return request._dt05_technical_account

    def has_module_permission(self, request):
        return self.has_view_permission(request)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.AveragingPeriod)
class AveragingPeriodAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "kind", "start_on", "end_on", "external_data_complete")
    search_fields = ("employee__code", "employee__display_name", "reference")


@admin.register(models.ExternalWork)
class ExternalWorkAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "start_at", "end_at", "federal_state", "reference")
    search_fields = ("employee__code", "employee__display_name", "reference")


@admin.register(models.ProtectedRest)
class ProtectedRestAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "kind", "source_day", "start_at", "end_at")
    search_fields = ("employee__code", "employee__display_name", "reference")


@admin.register(models.CompensationDebt)
class CompensationDebtAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "kind", "source_day", "due_at", "status")
    search_fields = ("employee__code", "employee__display_name")


@admin.register(models.OpenShiftClaim)
class OpenShiftClaimAdmin(TechnicalReadOnlyAdmin):
    list_display = ("shift", "employee", "status", "created_at", "decided_at")
    list_filter = ("status",)
    search_fields = ("employee__code", "employee__display_name", "shift__code")


@admin.register(models.Branch, models.Position)
class CatalogAdmin(TechnicalReadOnlyAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(models.ManagerBranch)
class ManagerBranchAdmin(TechnicalReadOnlyAdmin):
    list_display = ("user", "branch", "role")
    search_fields = ("user__username", "branch__code")


@admin.register(models.Employee)
class EmployeeAdmin(TechnicalReadOnlyAdmin):
    list_display = ("code", "display_name", "home_branch", "started_on", "active")
    search_fields = ("code", "display_name")
    list_filter = ("active", "home_branch")


@admin.register(models.EmployeeBranch)
class EmployeeBranchAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "branch")
    search_fields = ("employee__code", "employee__display_name", "branch__code")


@admin.register(models.EvidenceType)
class EvidenceTypeAdmin(CatalogAdmin):
    list_display = ("code", "name", "category", "expiry_required")


@admin.register(models.PositionRequirement)
class PositionRequirementAdmin(TechnicalReadOnlyAdmin):
    list_display = ("position", "evidence_type")
    search_fields = ("position__code", "evidence_type__code")


@admin.register(models.Evidence)
class EvidenceAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "evidence_type", "reference", "valid_from", "valid_until", "verified_by")
    search_fields = ("employee__code", "employee__display_name", "reference", "evidence_type__code")
    list_filter = ("evidence_type",)


@admin.register(models.EvidenceSubmission)
class EvidenceSubmissionAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "evidence_type", "reference", "status", "submitted_at", "decided_by")
    search_fields = ("employee__code", "reference")
    list_filter = ("status", "evidence_type")
    exclude = ("attachment",)  # FileField widgets must never attempt a public storage URL.


@admin.register(models.SundayBaseline)
class SundayBaselineAdmin(TechnicalReadOnlyAdmin):
    list_display = ("employee", "sunday_date", "worked_elsewhere")
    search_fields = ("employee__code", "employee__display_name")
    list_filter = ("worked_elsewhere",)


@admin.register(models.Shift)
class ShiftAdmin(TechnicalReadOnlyAdmin):
    list_display = ("code", "status", "staffing", "branch", "position", "start_at", "end_at")
    search_fields = ("code", "branch__code")
    list_filter = ("status", "branch")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(assigned_count=Count(
            "assignment", filter=Q(assignment__state__in=(models.Assignment.State.ACTIVE, models.Assignment.State.PENDING)),
        ))

    @admin.display(description="Đã xếp / cần", ordering="assigned_count")
    def staffing(self, shift):
        if shift.status == models.Shift.Status.CANCELLED:
            return "Đã hủy"
        return f"{shift.assigned_count}/{shift.required_count}"


@admin.register(models.Assignment)
class AssignmentAdmin(TechnicalReadOnlyAdmin):
    list_display = ("public_code", "shift", "employee", "state", "removed_at")
    search_fields = ("public_code", "shift__code", "employee__code", "employee__display_name")


@admin.register(models.ShiftEvent)
class ShiftEventAdmin(TechnicalReadOnlyAdmin):
    list_display = ("shift", "kind", "assignment", "occurred_at", "actor")
    search_fields = ("shift__code", "assignment__employee__code")
    list_filter = ("kind",)


@admin.register(models.SwapRequest)
class SwapRequestAdmin(TechnicalReadOnlyAdmin):
    list_display = ("id", "original_a_employee", "original_b_employee", "status", "created_at", "decided_at")
    search_fields = (
        "original_a_employee__code", "original_b_employee__code",
        "assignment_a__shift__code", "assignment_b__shift__code",
    )
    list_filter = ("status",)


@admin.register(models.ShiftBreak)
class ShiftBreakAdmin(TechnicalReadOnlyAdmin):
    list_display = ("shift", "sequence", "start_at", "end_at")
    search_fields = ("shift__code",)


@admin.register(models.ScheduleGate)
class ScheduleGateAdmin(TechnicalReadOnlyAdmin):
    list_display = ("id",)
    fields = ("id",)
    readonly_fields = ("id",)
