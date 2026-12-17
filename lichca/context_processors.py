from django.conf import settings

from .access import is_admin, is_technical_superuser, managed_branches
from .models import Employee, EmployeeNotification


def schedule_navigation(request):
    route = (request.resolver_match.url_name or "") if request.resolver_match else ""
    if route.startswith("admin_"):
        category = "admin"
    elif route in ("my_profile", "custom_types") or route.startswith(("employee_", "evidence_", "branch_policy")):
        category = "people"
    elif route.startswith(("shift_", "swap_", "assignment_", "leave_")) or route in (
        "personal_schedule", "timetable", "my_swaps", "manage_swaps", "my_leaves", "manage_leaves",
        "my_availability", "manage_availability", "open_shifts", "open_claims", "my_shift_notices",
    ):
        category = "schedule"
    elif route == "login":
        category = "auth"
    else:
        category = "overview"
    user = request.user
    local_demo = getattr(settings, "SETTINGS_MODULE", "") == "config.settings_demo"
    if not user.is_authenticated:
        return {"ui_category": category, "dt05_local_demo": local_demo}
    can_manage = managed_branches(user).exists()
    unread_notes = EmployeeNotification.objects.filter(employee__user=user, kind="AVAILABILITY_REMINDER", is_read=False).count()
    has_employee_profile = Employee.objects.filter(user=user).exists()
    return {
        "ui_category": category,
        "dt05_local_demo": local_demo,
        "is_admin_user": is_admin(user),
        "is_technical_setup_user": is_technical_superuser(user),
        "can_manage_shifts": can_manage,
        "can_manage_hr": can_manage,
        "has_employee_profile": has_employee_profile,
        "can_review_evidence": can_manage,
        "unread_availability_notes": unread_notes,
    }
