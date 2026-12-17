from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "The historical standalone SQL installer is retired. Use Django migrations."

    def add_arguments(self, parser):
        parser.add_argument("--output", help="Historical argument; no file is written.")

    def handle(self, *args, **options):
        raise CommandError(
            "Standalone SQL installer retired. Use manage.py migrate and see scripts/HUONG_DAN_IMPORT.md."
        )