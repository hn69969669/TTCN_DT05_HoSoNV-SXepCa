from .access import hr_branches, managed_branches


def schedule_navigation(request):
    user = request.user
    if not user.is_authenticated:
        return {}
    return {"can_manage_shifts": managed_branches(user).exists(), "can_manage_hr": hr_branches(user).exists()}
