from django.db.models import Q

from .models import Branch, Employee, EvidenceSubmission, ManagerBranch, Shift


def is_admin(user):
    """Kiểm tra quyền Quản trị hệ thống (superuser hoặc vai trò ADMIN)."""
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    return ManagerBranch.objects.filter(
        user_id=user.pk,
        role=ManagerBranch.Role.ADMIN,
    ).exists()


def _branches_for(user, roles):
    if not user or not user.is_authenticated or not user.is_active:
        return Branch.objects.none()
    return Branch.objects.filter(
        managerbranch__user_id=user.pk,
        managerbranch__user__is_active=True,
        managerbranch__role__in=roles,
    ).distinct()


def managed_branches(user):
    """Chi nhánh mà Quản lý được phân công vận hành; Admin quản lý toàn bộ chi nhánh."""
    if is_admin(user):
        return Branch.objects.all()
    return _branches_for(
        user,
        (ManagerBranch.Role.MANAGER, ManagerBranch.Role.HR, ManagerBranch.Role.OPERATIONS),
    )


def hr_branches(user):
    """Trong mô hình 3 tác nhân, Quản lý chi nhánh quản lý luôn hồ sơ & tuân thủ của chi nhánh mình."""
    return managed_branches(user)


def operations_branches(user):
    """Trong mô hình 3 tác nhân, Quản lý chi nhánh có quyền giảm định biên và hủy ca đã công bố."""
    return managed_branches(user)


def admin_or_managed_branches(user):
    """Admin xem toàn bộ chi nhánh để cấu hình; Quản lý xem chi nhánh được giao."""
    if is_admin(user):
        return Branch.objects.all()
    return managed_branches(user)


def managed_shifts(user):
    return Shift.objects.filter(branch__in=managed_branches(user))


def review_branches(user):
    return managed_branches(user)


def managed_profiles(user):
    if is_admin(user):
        return Employee.objects.all()
    return Employee.objects.filter(home_branch__in=managed_branches(user))


def hr_profiles(user):
    return managed_profiles(user)


def reviewable_submissions(user):
    return EvidenceSubmission.objects.filter(employee__in=hr_profiles(user))


def visible_submissions(user):
    return EvidenceSubmission.objects.filter(
        Q(employee__user_id=user.pk) | Q(employee__in=hr_profiles(user)),
    ) if user and user.is_active else EvidenceSubmission.objects.none()


def employees_at(branch_id):
    return Employee.objects.filter(employeebranch__branch_id=branch_id)
