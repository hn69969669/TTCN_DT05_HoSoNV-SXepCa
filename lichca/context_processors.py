from .access import hr_branches, managed_branches, review_branches


def schedule_navigation(request):
    route = (request.resolver_match.url_name or "") if request.resolver_match else ""
    if route in ("my_profile", "custom_types", "branch_policy") or route.startswith(("employee_", "evidence_")):
        category = "people"
    elif route.startswith(("shift_", "swap_", "assignment_")) or route in ("personal_schedule", "my_swaps", "manage_swaps", "open_shifts", "open_claims"):
        category = "schedule"
    elif route == "login":
        category = "auth"
    else:
        category = "overview"
    user = request.user
    if not user.is_authenticated:
        return {"ui_category": category}
    return {"ui_category": category, "can_manage_shifts": managed_branches(user).exists(), "can_manage_hr": hr_branches(user).exists(),
            "can_review_evidence": hr_branches(user).exists()}
