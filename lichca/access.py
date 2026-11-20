from .models import Branch, Employee, Shift


def managed_branches(user):
    return Branch.objects.filter(
        managerbranch__user_id=user.pk,
        managerbranch__user__is_active=True,
    )


def managed_shifts(user):
    return Shift.objects.filter(branch__in=managed_branches(user))


def managed_profiles(user):
    return Employee.objects.filter(home_branch__in=managed_branches(user))


def employees_at(branch_id):
    return Employee.objects.filter(employeebranch__branch_id=branch_id)
