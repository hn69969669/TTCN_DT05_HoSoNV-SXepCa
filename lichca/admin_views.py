from urllib.parse import urlencode

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from django.contrib import messages

from .access import can_manage_accounts, is_technical_superuser
from .models import Branch, Employee, EmployeePosition, ManagerBranch, Position
from .schedule_lock import lock_schedule
from .services import _refresh_published_assignments, employee_position_change


User = get_user_model()


class AccountForm(forms.Form):
    username = forms.CharField(label="Tên đăng nhập", max_length=150)
    password = forms.CharField(
        label="Mật khẩu",
        required=False,
        widget=forms.PasswordInput(render_value=False),
        help_text="Để trống khi sửa nếu giữ mật khẩu hiện tại. Mật khẩu mới phải đáp ứng chính sách bảo mật.",
    )
    is_active = forms.BooleanField(label="Đang hoạt động", required=False, initial=True)
    is_admin_role = forms.BooleanField(
        label="Admin nghiệp vụ (mọi chi nhánh, không có quyền kỹ thuật Django)",
        required=False,
    )
    manager_branches = forms.ModelMultipleChoiceField(
        label="Quản lý chi nhánh",
        queryset=Branch.objects.order_by("code"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Quản lý được xếp ca, duyệt hồ sơ, đổi ca, nghỉ ca và ca mở trong các chi nhánh đã chọn.",
    )
    employee = forms.ModelChoiceField(
        label="Gắn hồ sơ nhân viên",
        queryset=Employee.objects.none(),
        required=False,
        help_text="Chọn nếu tài khoản này dùng không gian Nhân viên (Lịch của tôi, Đổi ca, Xin nghỉ ca).",
    )
    employee_positions = forms.ModelMultipleChoiceField(
        label="Vị trí công việc (khi gắn nhân viên)",
        queryset=Position.objects.order_by("code"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Nếu nhân viên đã có vị trí, hãy giữ ít nhất một vị trí hoặc chọn vị trí thay thế.",
    )

    def __init__(self, *args, instance_user=None, can_assign_admin=False, **kwargs):
        self.instance_user = instance_user
        super().__init__(*args, **kwargs)
        if not can_assign_admin:
            self.fields.pop("is_admin_role")
        self.fields["employee"].queryset = Employee.objects.filter(
            Q(user__isnull=True) | Q(user=instance_user)
        ).order_by("code")
        if instance_user is not None and not self.is_bound:
            self.initial["username"] = instance_user.username
            self.initial["is_active"] = instance_user.is_active
            if can_assign_admin:
                self.initial["is_admin_role"] = _holds_admin_role(instance_user)
            self.initial["manager_branches"] = list(
                Branch.objects.filter(
                    managerbranch__user=instance_user,
                    managerbranch__role=ManagerBranch.Role.MANAGER,
                ).values_list("pk", flat=True)
            )
            linked = Employee.objects.filter(user=instance_user).first()
            if linked:
                self.initial["employee"] = linked.pk
                self.initial["employee_positions"] = list(
                    EmployeePosition.objects.filter(employee=linked).values_list("position_id", flat=True)
                )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        qs = User.objects.filter(username=username)
        if self.instance_user is not None:
            qs = qs.exclude(pk=self.instance_user.pk)
        if qs.exists():
            raise forms.ValidationError("Tên đăng nhập đã tồn tại.")
        return username

    def clean_password(self):
        password = self.cleaned_data.get("password") or ""
        if self.instance_user is None and not password:
            raise ValidationError("Hãy nhập mật khẩu cho tài khoản mới.", code="required")
        if password:
            target = self.instance_user
            candidate = User(
                username=self.cleaned_data.get("username", target.username if target else ""),
                first_name=target.first_name if target else "",
                last_name=target.last_name if target else "",
                email=target.email if target else "",
            )
            validate_password(password, user=candidate)
        return password


def _require_admin(user):
    if not can_manage_accounts(user):
        raise PermissionDenied("Tài khoản này không được quản lý tài khoản nghiệp vụ.")


def _business_accounts():
    return User.objects.filter(is_staff=False, is_superuser=False)


def _holds_admin_role(user):
    return ManagerBranch.objects.filter(user=user, role=ManagerBranch.Role.ADMIN).exists()


def _edit_target(user_id, can_assign_admin):
    if user_id is None:
        return None
    target = get_object_or_404(_business_accounts(), pk=user_id)
    if not can_assign_admin and _holds_admin_role(target):
        raise PermissionDenied("Chỉ tài khoản cài đặt được thay đổi tài khoản Admin nghiệp vụ.")
    return target


@never_cache
@login_required
@require_safe
def account_list(request):
    _require_admin(request.user)
    query = (request.GET.get("q") or "").strip()[:150]
    status = request.GET.get("status", "")
    if status not in {"active", "inactive"}:
        status = ""
    can_assign_admin = is_technical_superuser(request.user)
    users = _business_accounts().order_by("username", "pk")
    if query:
        users = users.filter(username__icontains=query)
    if status:
        users = users.filter(is_active=status == "active")
    users = users.prefetch_related(
        Prefetch("managerbranch_set", queryset=ManagerBranch.objects.select_related("branch").order_by("branch__code"),
                 to_attr="listed_roles"),
        Prefetch("employee_profiles", queryset=Employee.objects.select_related("home_branch").order_by("pk"),
                 to_attr="listed_profiles"),
    )
    page = Paginator(users, 30).get_page(request.GET.get("page"))
    rows = []
    for account in page:
        roles = account.listed_roles
        emp = next(iter(account.listed_profiles), None)
        is_adm = any(r.role == ManagerBranch.Role.ADMIN for r in roles)
        mgr_codes = [r.branch.code for r in roles if r.role == ManagerBranch.Role.MANAGER]
        rows.append({
            "user": account,
            "is_admin": is_adm,
            "can_edit": can_assign_admin or not is_adm,
            "manager_branches": mgr_codes,
            "employee": emp,
        })
    filters = {key: value for key, value in {"q": query, "status": status}.items() if value}
    return render(request, "lichca/admin_accounts.html", {
        "accounts": rows, "query": query, "account_status": status, "account_page": page,
        "previous_account_page": "?" + urlencode(filters | {"page": page.previous_page_number()}) if page.has_previous() else "",
        "next_account_page": "?" + urlencode(filters | {"page": page.next_page_number()}) if page.has_next() else "",
    })


@transaction.atomic
def _save_account_edit(request, user_id):
    # Use the same gate as profile changes and shift publication. Read the
    # account and bind its form after locking, so profile choices stay current.
    lock_schedule()
    actor = User.objects.filter(pk=request.user.pk).first()
    _require_admin(actor)
    can_assign_admin = is_technical_superuser(actor)
    target = _edit_target(user_id, can_assign_admin)
    if not can_assign_admin and "is_admin_role" in request.POST:
        raise PermissionDenied("Chỉ tài khoản cài đặt được cấp vai trò Admin nghiệp vụ.")
    form = AccountForm(request.POST, instance_user=target, can_assign_admin=can_assign_admin)
    if not form.is_valid():
        return form, target, False
    data = form.cleaned_data
    employee = data["employee"]
    selected_branches = list(data["manager_branches"])
    admin_anchor = None
    if data.get("is_admin_role"):
        if employee is not None or selected_branches:
            form.add_error("is_admin_role", "Admin nghiệp vụ không kiêm hồ sơ nhân viên hoặc quyền quản lý từng chi nhánh.")
            return form, target, False
        admin_anchor = Branch.objects.order_by("code").first()
        if admin_anchor is None:
            form.add_error("is_admin_role", "Cần tạo ít nhất một chi nhánh trước khi cấp vai trò Admin nghiệp vụ.")
            return form, target, False
    if employee is not None:
        try:
            previous_ids, position_ids = employee_position_change(employee, data["employee_positions"])
        except ValidationError as error:
            form.add_error("employee_positions", error)
            return form, target, False

    if target is None:
        target = User.objects.create_user(
            username=data["username"],
            password=data["password"],
            is_active=data["is_active"],
        )
    else:
        target.username = data["username"]
        target.is_active = data["is_active"]
        if data["password"]:
            target.set_password(data["password"])
        target.save(update_fields=["username", "is_active"] + (["password"] if data["password"] else []))

    roles = ManagerBranch.objects.filter(user=target)
    if admin_anchor is not None:
        roles.exclude(branch=admin_anchor).delete()
        roles.update_or_create(user=target, branch=admin_anchor, defaults={"role": ManagerBranch.Role.ADMIN})
    else:
        roles.exclude(branch__in=selected_branches).delete()
        roles.filter(role=ManagerBranch.Role.ADMIN).delete()
        for branch in selected_branches:
            roles.get_or_create(user=target, branch=branch, defaults={"role": ManagerBranch.Role.MANAGER})

    Employee.objects.filter(user=target).exclude(pk=employee.pk if employee else 0).update(user=None)
    if employee is not None:
        was_active = employee.active
        employee.user = target
        if not data["is_active"]:
            employee.active = False
            employee.save(update_fields=["user", "active"])
        else:
            employee.save(update_fields=["user"])
        positions = EmployeePosition.objects.filter(employee=employee)
        if previous_ids != position_ids:
            positions.exclude(position_id__in=position_ids).delete()
            for position_id in sorted(position_ids - previous_ids):
                EmployeePosition.objects.create(employee=employee, position_id=position_id)
        if was_active != employee.active or previous_ids != position_ids:
            _refresh_published_assignments(employee_ids=[employee.pk], actor=actor)
    return form, target, True


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def account_edit(request, user_id=None):
    _require_admin(request.user)
    if request.method == "POST":
        form, target, saved = _save_account_edit(request, user_id)
        if saved:
            messages.success(request, f"Đã lưu tài khoản {target.username}.")
            return redirect("lichca:admin_accounts")
    else:
        can_assign_admin = is_technical_superuser(request.user)
        target = _edit_target(user_id, can_assign_admin)
        form = AccountForm(instance_user=target, can_assign_admin=can_assign_admin)
    return render(request, "lichca/admin_account_form.html", {"form": form, "target_user": target})
