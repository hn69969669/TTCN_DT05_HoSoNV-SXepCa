"""Guards shared by the disposable scenario loader, login command and local server."""
import re
import socket

from django.conf import settings
from django.core.exceptions import DisallowedHost, ImproperlyConfigured
from django.core.management.base import CommandError
from django.db import DatabaseError, connection
from django.http import HttpResponse, HttpResponseForbidden

# Explicitly unusable until the operator opts in. Do not unlock arbitrary "!" hashes.
DEMO_UNSET_PASSWORD = "!dt05-demo-no-login"
EXISTING_DEMO = "DT05_Demo"
_DEMO_NAME = re.compile(r"DT05_Demo(?:_[A-Za-z0-9][A-Za-z0-9_]{0,116})?", re.IGNORECASE)


def is_local_demo(host, name):
    return bool(
        re.fullmatch(r"(?:localhost|127\.0\.0\.1|\.)(?:\\[A-Za-z0-9_]+)?", host, re.I)
        and _DEMO_NAME.fullmatch(name) and name.startswith(EXISTING_DEMO)
    )


def reject_marked_demo(sender, connection, **kwargs):
    """Enforce the SQL/profile boundary even for other Django commands.

    No extra SQL for unrelated databases or non-SQL Server tests.
    """
    db = connection.settings_dict
    if db["ENGINE"] != "mssql":
        return
    try:
        if settings.SETTINGS_MODULE == "config.settings_demo":
            # Use this already-open wrapper, never resolve another connection here.
            _validate_connection(connection)
            return
        if not _DEMO_NAME.fullmatch(str(db["NAME"]).strip()):
            return
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT 1 FROM sys.extended_properties
                WHERE class = 0 AND major_id = 0 AND minor_id = 0 AND name = N'DT05_DEMO_DATABASE'
            """)
            marked = cursor.fetchone()
        if marked:
            raise ImproperlyConfigured("CSDL này chỉ chạy bằng scripts/start_local_demo.ps1.")
    except Exception:
        # Signal runs after the driver has assigned the connection; never leave it reusable.
        connection.close()
        raise


def require_demo_database():
    """A name alone cannot authorize writes: check the actual instance and SQL marker."""
    return _validate_connection(connection)


def _validate_connection(active):
    db = active.settings_dict
    if (
        settings.SETTINGS_MODULE != "config.settings_demo" or settings.DEBUG
        or settings.ALLOWED_HOSTS != ["127.0.0.1", "localhost"]
        or db["ENGINE"] != "mssql" or db.get("USER") or db.get("PASSWORD")
        or not is_local_demo(db.get("HOST") or "", db.get("NAME") or "")
        or db["OPTIONS"].get("extra_params") != "Encrypt=yes;TrustServerCertificate=yes"
        or db["OPTIONS"].get("dsn")
    ):
        raise CommandError("Use config.settings_demo with a dedicated local SQL database.")
    with active.cursor() as cursor:
        cursor.execute("""
            SELECT DB_NAME(), CONVERT(nvarchar(128), SERVERPROPERTY('MachineName')),
                   CONVERT(nvarchar(4000), value)
            FROM sys.extended_properties
            WHERE class = 0 AND major_id = 0 AND minor_id = 0 AND name = N'DT05_DEMO_DATABASE'
        """)
        row = cursor.fetchone()
    if (
        not row or row[0] != db["NAME"] or row[2] != db["NAME"]
        or not row[1] or row[1].casefold() != socket.gethostname().split(".")[0].casefold()
    ):
        raise CommandError("The local SQL instance, database or demo provenance marker did not match.")
    return row[0]


def loopback_demo(get_response):
    def middleware(request):
        try:
            host = request.get_host().partition(":")[0].lower()
        except DisallowedHost:
            return HttpResponseForbidden()
        if (
            host not in ("127.0.0.1", "localhost") or request.META.get("REMOTE_ADDR") != "127.0.0.1"
            or any(k.startswith(("HTTP_FORWARDED", "HTTP_X_FORWARDED", "HTTP_X_REAL_IP")) for k in request.META)
        ):
            return HttpResponseForbidden()
        try:
            require_demo_database()
        except (CommandError, DatabaseError):
            return HttpResponse("Không xác nhận được cơ sở dữ liệu mẫu.", status=503)
        return get_response(request)
    return middleware
