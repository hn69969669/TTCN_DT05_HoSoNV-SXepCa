from django.db.models import Q

from .models import Branch, Employee, EvidenceSubmission, ManagerBranch, Shift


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


def operations_branches(user):
    return _branches_for(user, (ManagerBranch.Role.OPERATIONS,))


def managed_shifts(user):
    return Shift.objects.filter(branch__in=managed_branches(user))


def managed_profiles(user):
    return Employee.objects.filter(home_branch__in=review_branches(user))


def review_branches(user):
    return _branches_for(user, (ManagerBranch.Role.MANAGER, ManagerBranch.Role.HR))


def hr_profiles(user):
    return Employee.objects.filter(home_branch__in=hr_branches(user))


def reviewable_submissions(user):
    return EvidenceSubmission.objects.filter(employee__in=hr_profiles(user))


def visible_submissions(user):
    return EvidenceSubmission.objects.filter(
        Q(employee__user_id=user.pk) | Q(employee__in=hr_profiles(user)),
    ) if user.is_active else EvidenceSubmission.objects.none()


def employees_at(branch_id):
    return Employee.objects.filter(employeebranch__branch_id=branch_id)
