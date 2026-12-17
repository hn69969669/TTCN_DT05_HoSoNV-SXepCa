"""No automatic migrate/seed and no externally reachable bind address."""
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.management.base import BaseCommand, CommandError
from django.core.servers.basehttp import run
from django.core.wsgi import get_wsgi_application

from lichca.demo_safety import require_demo_database


class Command(BaseCommand):
    help = "Chạy bản thử nghiệm độc lập trên 127.0.0.1, không tự tạo hoặc đổi dữ liệu."

    def add_arguments(self, parser):
        parser.add_argument("--port", type=int, default=8082)

    def handle(self, *, port, **options):
        if not 1024 <= port <= 65535:
            raise CommandError("Select a local port from 1024 to 65535.")
        require_demo_database()
        run(
            "127.0.0.1", port, StaticFilesHandler(get_wsgi_application()), threading=True,
            on_bind=lambda value: self.stdout.write(f"DT05 demo: http://127.0.0.1:{value}/"),
        )
