from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from django.contrib import messages

from .access import is_admin
from .models import Branch, Employee, EmployeePosition, ManagerBranch, Position


User = get_user_model()


class AccountForm(forms.Form):
    username = forms.CharField(label="Tên đăng nhập", max_length=150)
    password = forms.CharField(
        label="Mật khẩu",
        required=False,
        widget=forms.PasswordInput(render_value=False),
        help_text="Để trống khi sửa nếu giữ nguyên mật khẩu hiện tại. Tối thiểu 8 ký tự khi đặt mới.",
    )
    is_active = forms.BooleanField(label="Đang hoạt động", required=False, initial=True)
    is_admin_role = forms.BooleanField(
        label="Admin hệ thống (quản lý tài khoản & cấu hình)",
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
        help_text="Phân quyền vị trí cho nhân viên (ví dụ: Bếp, Phục vụ, Pha chế). Bỏ qua nếu chỉ là Quản lý/Admin.",
    )

    def __init__(self, *args, instance_user=None, **kwargs):
        self.instance_user = instance_user
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = Employee.objects.filter(
            Q(user__isnull=True) | Q(user=instance_user)
        ).order_by("code")
        if instance_user is not None and not self.is_bound:
            self.initial["username"] = instance_user.username
            self.initial["is_active"] = instance_user.is_active
            self.initial["is_admin_role"] = instance_user.is_superuser or ManagerBranch.objects.filter(
                user=instance_user, role=ManagerBranch.Role.ADMIN
            ).exists()
            self.initial["manager_branches"] = list(
                Branch.objects.filter(
                    managerbranch__user=instance_user,
                    managerbranch__role__in=[ManagerBranch.Role.MANAGER, ManagerBranch.Role.HR, ManagerBranch.Role.OPERATIONS],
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
        if self.instance_user is None and len(password) < 8:
            raise forms.ValidationError("Tài khoản mới cần mật khẩu ít nhất 8 ký tự.")
        if password and len(password) < 8:
            raise forms.ValidationError("Mật khẩu mới cần ít nhất 8 ký tự.")
        return password


def _require_admin(user):
    if not is_admin(user):
        raise PermissionDenied("Chỉ Admin hệ thống mới được quản lý tài khoản.")


@never_cache
@login_required
@require_safe
def account_list(request):
    _require_admin(request.user)
    query = (request.GET.get("q") or "").strip()
    users = User.objects.order_by("username")
    if query:
        users = users.filter(username__icontains=query)
    rows = []
    for account in users:
        roles = list(ManagerBranch.objects.filter(user=account).select_related("branch").order_by("branch__code"))
        emp = Employee.objects.filter(user=account).select_related("home_branch").first()
        is_adm = account.is_superuser or any(r.role == ManagerBranch.Role.ADMIN for r in roles)
        mgr_codes = [r.branch.code for r in roles if r.role in (ManagerBranch.Role.MANAGER, ManagerBranch.Role.HR, ManagerBranch.Role.OPERATIONS)]
        rows.append({
            "user": account,
            "is_admin": is_adm,
            "manager_branches": mgr_codes,
            "employee": emp,
        })
    return render(request, "lichca/admin_accounts.html", {"accounts": rows, "query": query})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def account_edit(request, user_id=None):
    _require_admin(request.user)
    target = get_object_or_404(User, pk=user_id) if user_id is not None else None
    form = AccountForm(request.POST if request.method == "POST" else None, instance_user=target)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        if target is not None and target.pk == request.user.pk and (not data["is_active"] or not data["is_admin_role"]):
            form.add_error(None, "Không thể tự khóa hoặc tự gỡ quyền Admin của chính tài khoản đang đăng nhập.")
        else:
            with transaction.atomic():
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
                    target.save()
                target.is_superuser = bool(data["is_admin_role"])
                target.is_staff = bool(data["is_admin_role"])
                target.save(update_fields=["is_superuser", "is_staff"])

                ManagerBranch.objects.filter(user=target).delete()
                selected_branches = list(data["manager_branches"])
                for branch in selected_branches:
                    ManagerBranch.objects.create(user=target, branch=branch, role=ManagerBranch.Role.MANAGER)
                if data["is_admin_role"] and not selected_branches:
                    first_branch = Branch.objects.order_by("code").first()
                    if first_branch is not None:
                        ManagerBranch.objects.create(user=target, branch=first_branch, role=ManagerBranch.Role.ADMIN)

                Employee.objects.filter(user=target).exclude(pk=data["employee"].pk if data["employee"] else 0).update(user=None)
                if data["employee"] is not None:
                    emp = data["employee"]
                    emp.user = target
                    if not data["is_active"]:
                        emp.active = False
                        emp.save(update_fields=["user", "active"])
                    else:
                        emp.save(update_fields=["user"])
                    pos_ids = {p.pk for p in data.get("employee_positions") or []}
                    EmployeePosition.objects.filter(employee=emp).exclude(position_id__in=pos_ids).delete()
                    for pid in sorted(pos_ids):
                        EmployeePosition.objects.get_or_create(employee=emp, position_id=pid)

            messages.success(request, f"Đã lưu tài khoản {target.username}.")
            return redirect("lichca:admin_accounts")
    return render(request, "lichca/admin_account_form.html", {"form": form, "target_user": target})
