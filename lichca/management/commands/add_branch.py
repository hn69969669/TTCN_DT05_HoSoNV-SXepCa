from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from lichca.models import Branch, Employee, ManagerBranch
from lichca.schedule_lock import lock_schedule


class Command(BaseCommand):
    help = "Thêm hoặc cập nhật chi nhánh mới và phân quyền quản lý."

    def add_arguments(self, parser):
        parser.add_argument("--code", required=True, help="Mã chi nhánh (vd: CN02)")
        parser.add_argument("--name", required=True, help="Tên chi nhánh (vd: Chi nhánh 2)")
        parser.add_argument("--manager", nargs="*", default=[], help="Tài khoản nghiệp vụ nhận quyền quản lý")

    @transaction.atomic
    def handle(self, *args, **options):
        lock_schedule()
        code = options["code"].strip().upper()
        name = options["name"].strip()
        manager_usernames = options["manager"] or []

        branch = Branch.objects.filter(code=code).first() or Branch(code=code)
        branch.name = name
        try:
            branch.full_clean()
        except ValidationError as error:
            raise CommandError("; ".join(error.messages)) from error
        user_model = get_user_model()
        users = []
        for username in dict.fromkeys(manager_usernames):
            try:
                user = user_model.objects.get(username=username, is_active=True, is_staff=False, is_superuser=False)
            except user_model.DoesNotExist as error:
                raise CommandError(f"Cần tài khoản nghiệp vụ đang hoạt động: {username}.") from error
            if Employee.objects.filter(user=user).exists():
                raise CommandError(f"{username} đã gắn hồ sơ nhân viên. Dùng tài khoản quản lý riêng.")
            if branch.pk and ManagerBranch.objects.filter(user=user, branch=branch).exclude(role=ManagerBranch.Role.MANAGER).exists():
                raise CommandError(f"{username} đang có vai trò khác tại {code}. Giữ nguyên quyền hiện có.")
            users.append(user)
        branch.save()
        for user in users:
            ManagerBranch.objects.get_or_create(user=user, branch=branch, defaults={"role": ManagerBranch.Role.MANAGER})
        self.stdout.write(self.style.SUCCESS(f"Đã lưu chi nhánh [{code}]: {name}. Quản lý được chỉ định: {len(users)}."))
