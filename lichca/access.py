from .models import Branch, Employee, ManagerBranch, Shift


def _branches_for(user, roles):
    return Branch.objects.filter(
        managerbranch__user_id=user.pk,
        managerbranch__user__is_active=True,
        managerbranch__role__in=roles,
    )


def managed_branches(user):
    return _branches_for(user, (ManagerBranch.Role.MANAGER, ManagerBranch.Role.OPERATIONS))


def hr_branches(user):
    return _branches_for(user, (ManagerBranch.Role.HR,))


def managed_shifts(user):
    return Shift.objects.filter(branch__in=managed_branches(user))


def managed_profiles(user):
    branches = _branches_for(user, (ManagerBranch.Role.MANAGER, ManagerBranch.Role.HR))
    return Employee.objects.filter(home_branch__in=branches)


def hr_profiles(user):
    return Employee.objects.filter(home_branch__in=hr_branches(user))


def employees_at(branch_id):
    return Employee.objects.filter(employeebranch__branch_id=branch_id)
