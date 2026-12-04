from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from lichca.demo_dataset import build_dataset, default_manager, sync_dataset, table_counts
from lichca.schedule_lock import lock_schedule


class Command(BaseCommand):
    help = "Import fictional DT05 data atomically; --full supplies 5+ rows per business table."

    def add_arguments(self, parser):
        parser.add_argument("--include-custom-demo", action="store_true", help="Explicit historical custom-certificate fixture for regression comparisons; not the standard dataset.")
        parser.add_argument("--manager", help="Existing local username; full demo defaults to quanly01.")
        parser.add_argument("--full", action="store_true", help="Include accounts, additional branches and swap history.")
        parser.add_argument("--allow-published-drafts", action="store_true", help="Preserve demo drafts published in the app.")
        parser.add_argument("--allow-draft-edits", action="store_true", help="Preserve changes to the schedule of demo drafts.")
        parser.add_argument("--allow-profile-edits", action="store_true", help="Preserve employee profiles and evidence edited in the app.")

    @transaction.atomic
    def handle(self, *args, **options):
        full = options["full"]
        lock_schedule()
        manager = options["manager"] or (default_manager() if full else None)
        if not manager:
            raise CommandError("Basic seed requires --manager with an existing local username.")
        rows = build_dataset(full=full, manager=manager, include_custom_demo=options["include_custom_demo"])
        created, attached = sync_dataset(
            rows, manager=manager, write=True, attach_users=full,
            allow_published_drafts=options["allow_published_drafts"],
            allow_draft_edits=options["allow_draft_edits"],
            allow_profile_edits=options["allow_profile_edits"],
        )
        counts = table_counts(full=full)
        self.stdout.write(self.style.SUCCESS(
            f"Sample import completed. Created {created} records. Attached {attached} employee accounts."
        ))
        for table, count, minimum in counts:
            self.stdout.write(f"  {table}: {count} (minimum {minimum})")
        if full:
            self.stdout.write(f"Primary sample manager: {manager}")
            self.stdout.write("Demo accounts have no login password. Use manage.py changepassword USERNAME to enable login.")
