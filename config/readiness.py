"""Technical readiness for the local reverse proxy monitor; never mutates the database."""

import logging

from django.db import DatabaseError, connections
from django.db.migrations.exceptions import InconsistentMigrationHistory, NodeNotFoundError
from django.db.migrations.executor import MigrationExecutor
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


logger = logging.getLogger(__name__)


def database_ready():
    connection = connections["default"]
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        row = cursor.fetchone()
        if not row or row[0] != 1:
            return False
    executor = MigrationExecutor(connection)
    loader = executor.loader
    loader.check_consistent_history(connection)
    # Do not serve an older release over a schema this release does not understand.
    unknown_app_migrations = {
        name for name in loader.applied_migrations if name[0] == "lichca" and name not in loader.disk_migrations
    }
    return not unknown_app_migrations and not executor.migration_plan(loader.graph.leaf_nodes())


@require_safe
@never_cache
def readiness(request):
    try:
        ready = database_ready()
    except (DatabaseError, InconsistentMigrationHistory, NodeNotFoundError, OSError):
        logger.warning("Readiness database/schema check failed.")
        ready = False
    return JsonResponse({"status": "ready" if ready else "not_ready"}, status=200 if ready else 503)
