from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor

from lichca.demo_dataset import build_dataset, default_manager, sync_dataset, table_counts
from lichca.schedule_lock import lock_schedule
from lichca.sql_demo import migration_plan, schema_checks


class Command(BaseCommand):
    help = "Read-only verification of schema, constraints and every key in the full DT05 dataset."

    def add_arguments(self, parser):
        parser.add_argument("--include-custom-demo", action="store_true", help="Explicit historical custom-certificate fixture for regression comparisons; not the standard dataset.")
        parser.add_argument("--manager")
        parser.add_argument("--allow-published-drafts", action="store_true", help="Allow demo drafts published in the app.")
        parser.add_argument("--allow-draft-edits", action="store_true", help="Allow changes to the schedule of demo drafts.")
        parser.add_argument("--allow-profile-edits", action="store_true", help="Allow employee profiles and evidence edited in the app.")

    @transaction.atomic
    def handle(self, *args, **options):
        executor = MigrationExecutor(connection)
        if executor.migration_plan(executor.loader.graph.leaf_nodes()):
            raise CommandError("Unapplied migrations. Run migrate before checking sample data.")
        lock_schedule()
        manager = options["manager"] or default_manager()
        _, names = migration_plan()
        with connection.cursor() as cursor:
            cursor.execute(schema_checks(names))
        sync_dataset(
            build_dataset(full=True, manager=manager, include_custom_demo=options["include_custom_demo"]), manager=manager,
            allow_published_drafts=options["allow_published_drafts"],
            allow_draft_edits=options["allow_draft_edits"],
            allow_profile_edits=options["allow_profile_edits"],
        )
        counts = table_counts(full=True)
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT name FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1
                UNION ALL
                SELECT name FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1
            """)
            disabled = [row[0] for row in cursor.fetchall()]
        if disabled:
            raise CommandError(f"Disabled or untrusted constraints: {', '.join(disabled)}")
        for table, count, minimum in counts:
            self.stdout.write(f"OK {table}: {count} / minimum {minimum}")
        self.stdout.write(self.style.SUCCESS("DATA READY: full DT05 mock dataset verified. This does not certify application features."))
