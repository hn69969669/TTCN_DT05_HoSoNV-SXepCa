from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError

from lichca.models import ManagerBranch
from lichca.services import configure_account


class Command(BaseCommand):
    help = "Gắn tài khoản với hồ sơ hoặc đặt phạm vi quản lý bằng tài khoản quản trị kỹ thuật local."

    def add_arguments(self, parser):
        parser.add_argument("--actor", required=True, help="Superuser cài đặt, không gắn hồ sơ hay chi nhánh.")
        parser.add_argument("--username", required=True, help="Tài khoản nghiệp vụ đã tạo, không có quyền staff/superuser.")
        scope = parser.add_mutually_exclusive_group(required=True)
        scope.add_argument("--employee", help="Mã hồ sơ cần gắn. Không thay liên kết đã có của người khác.")
        scope.add_argument("--branches", nargs="*", help="Toàn bộ mã chi nhánh được quản lý; để trống để thu hồi hết.")
        parser.add_argument("--role", choices=ManagerBranch.Role.values, default=ManagerBranch.Role.MANAGER,
                            help="Vai trò: MANAGER (quản lý các chi nhánh được giao) hoặc ADMIN (quản trị nghiệp vụ).")

    def handle(self, *args, **options):
        try:
            actor = get_user_model().objects.get(username=options["actor"])
        except get_user_model().DoesNotExist as error:
            raise CommandError("Không tìm thấy quản trị kỹ thuật.") from error
        try:
            user = configure_account(
                actor, options["username"], employee_code=options["employee"], branch_codes=options["branches"],
                branch_role=options["role"],
            )
        except (PermissionDenied, ValidationError) as error:
            raise CommandError(str(error)) from error
        if options["employee"]:
            scope = "hồ sơ " + options["employee"]
        else:
            branches = ", ".join(options["branches"]) or "(đã thu hồi hết)"
            scope = f"{ManagerBranch.Role(options['role']).label}, chi nhánh {branches}"
        self.stdout.write(self.style.SUCCESS(f"Đã cấu hình {user.username}: {scope}."))
