from django.core.management.base import BaseCommand

from lichca.services import recheck_published_shifts


class Command(BaseCommand):
    help = "Đối chiếu ca đã công bố còn hiệu lực và cập nhật cảnh báo sau khi nâng cấp hoặc nhập dữ liệu ngoài web."

    def handle(self, *args, **options):
        changed = recheck_published_shifts()
        self.stdout.write(self.style.SUCCESS(f"Đã kiểm lại các ca. {changed} phân công đổi trạng thái."))
