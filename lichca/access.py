from django.core.exceptions import PermissionDenied
from django.db.models import Q

from .models import Branch, Employee, EvidenceSubmission, ManagerBranch, Shift


def is_admin(user):
    """Quản trị nghiệp vụ toàn hệ thống, tách khỏi quyền kỹ thuật Django."""
    if not user or not user.is_authenticated or not user.is_active or user.is_superuser or user.is_staff:
        return False
    return ManagerBranch.objects.filter(
        user_id=user.pk,
        role=ManagerBranch.Role.ADMIN,
    ).exists()


def is_technical_superuser(user):
    """Tài khoản cài đặt riêng, không kiêm quản lý hay nhân viên."""
    return (
        bool(user and user.is_authenticated and user.is_active and user.is_superuser)
        and not ManagerBranch.objects.filter(user_id=user.pk).exists()
        and not Employee.objects.filter(user_id=user.pk).exists()
    )


def can_manage_accounts(user):
    return is_admin(user) or is_technical_superuser(user)


def require_independent_reviewer(user, *, employee_ids=(), participant_user_ids=()):
    if user.pk in participant_user_ids or Employee.objects.filter(pk__in=employee_ids, user_id=user.pk).exists():
        raise PermissionDenied("Cần người có thẩm quyền khác xử lý hồ sơ hoặc yêu cầu của chính bạn.")


def _branches_for(user, roles):
    if not user or not user.is_authenticated or not user.is_active or user.is_superuser or user.is_staff:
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
