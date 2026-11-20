from django.core.management.base import CommandError
from django.db import connection
from django.db.transaction import TransactionManagementError


def lock_schedule():
    if not connection.in_atomic_block:
        raise TransactionManagementError("ScheduleGate must be locked in an atomic transaction.")

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM lichca_schedulegate WITH (UPDLOCK, HOLDLOCK) WHERE id = %s",
            [1],
        )
        if cursor.fetchone() is None:
            raise CommandError("ScheduleGate(id=1) missing. Run migrate first.")
