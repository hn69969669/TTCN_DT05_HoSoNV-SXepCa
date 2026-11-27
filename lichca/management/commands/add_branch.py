from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from lichca.models import Branch, ManagerBranch


class Command(BaseCommand):
    help = "Thêm hoặc cập nhật chi nhánh mới và phân quyền quản lý."

    def add_arguments(self, parser):
        parser.add_argument("--code", required=True, help="Mã chi nhánh (vd: CN02)")
        parser.add_argument("--name", required=True, help="Tên chi nhánh (vd: Chi nhánh 2)")
        parser.add_argument("--manager", nargs="*", default=["curtiamm"], help="Tài khoản quản lý chi nhánh (mặc định: curtiamm)")

    def handle(self, *args, **options):
        code = options["code"].strip().upper()
        name = options["name"].strip()
        manager_usernames = options["manager"] or []

        branch, created = Branch.objects.get_or_create(code=code, defaults={"name": name})
        if not created and branch.name != name:
            branch.name = name
            branch.save(update_fields=["name"])
            self.stdout.write(self.style.SUCCESS(f"Đã cập nhật chi nhánh [{code}]: {name}"))
        elif created:
            self.stdout.write(self.style.SUCCESS(f"Đã tạo mới chi nhánh [{code}]: {name}"))
        else:
            self.stdout.write(f"Chi nhánh [{code}] đã tồn tại: {branch.name}")

        user_model = get_user_model()
        for username in manager_usernames:
            try:
                user = user_model.objects.get(username=username)
                _, mb_created = ManagerBranch.objects.get_or_create(user=user, branch=branch)
                if mb_created:
                    self.stdout.write(self.style.SUCCESS(f"Đã cấp quyền quản lý [{code}] cho tài khoản '{username}'"))
                else:
                    self.stdout.write(f"Tài khoản '{username}' đã có quyền quản lý [{code}]")
            except user_model.DoesNotExist:
                self.stderr.write(self.style.WARNING(f"Không tìm thấy tài khoản '{username}'"))
