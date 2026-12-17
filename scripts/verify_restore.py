"""Rehearse an upgrade and native SQL Server restore with synthetic data only."""

import argparse
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
import os
from pathlib import Path, PureWindowsPath
import re
from secrets import token_urlsafe
import shutil
import sys
from time import monotonic
from uuid import uuid4

import pyodbc


ROOT = Path(__file__).resolve().parent.parent
LEGACY = ("lichca", "0011_minor_evening_clearance")
CODE = "DRILL-SHIFT"
DOCUMENT = b"%PDF-1.4\n% DT05 synthetic restore drill (not personal data)\n%%EOF\n"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    from hashlib import file_digest

    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def sql_string(value):
    return "N'" + str(value).replace("'", "''") + "'"


def identifier(value):
    require(re.fullmatch(r"test_DT05_Drill_[0-9a-f]{16}_(Source|Restored)", value), "Unsafe drill database name.")
    return f"[{value}]"


@contextmanager
def synthetic_workspace(parent, name):
    # Python 3.13 tempfile uses mode 0700 on Windows, stripping inherited
    # service access. Create a unique child with ordinary inherited ACLs.
    workspace = parent / name
    workspace.mkdir()
    try:
        yield workspace
    finally:
        require(workspace.resolve() == workspace and workspace.parent == parent, "Refusing unsafe temporary cleanup.")
        shutil.rmtree(workspace)


def use_database(connection, name):
    identifier(name)
    connection.close()
    connection.settings_dict["NAME"] = name
    with connection.cursor() as cursor:
        cursor.execute("SELECT DB_NAME()")
        require(cursor.fetchone()[0] == name, "Django connected to an unexpected database.")


def migrate_from_legacy(call_command, connection):
    from django.db.migrations.executor import MigrationExecutor
    from lichca.models import EmployeePosition, Shift

    call_command("migrate", *LEGACY, interactive=False, verbosity=0)
    prior = MigrationExecutor(connection).loader.project_state([LEGACY]).apps
    branch = prior.get_model("lichca", "Branch").objects.create(code="DRILL", name="Nhà hàng giả lập")
    outside = prior.get_model("lichca", "Branch").objects.create(code="OUTSIDE", name="Chi nhánh giả lập khác")
    users = prior.get_model("auth", "User").objects
    employee_user = users.create(username="drill_employee")
    hr = users.create(username="drill_hr")
    outside_hr = users.create(username="drill_outside")
    prior.get_model("lichca", "ManagerBranch").objects.bulk_create([
        prior.get_model("lichca", "ManagerBranch")(user=hr, branch=branch, role="HR"),
        prior.get_model("lichca", "ManagerBranch")(user=outside_hr, branch=outside, role="HR"),
    ])
    employee = prior.get_model("lichca", "Employee").objects.create(
        code="DRILL-NV", display_name="Nhân viên giả lập", user=employee_user,
        home_branch=branch, started_on=date(2026, 1, 1),
    )
    position = prior.get_model("lichca", "Position").objects.create(code="DRILL-PV", name="Phục vụ")
    starts = datetime(2026, 10, 1, 8, tzinfo=UTC)
    shift = prior.get_model("lichca", "Shift").objects.create(
        code=CODE, branch=branch, position=position, start_at=starts, end_at=starts + timedelta(hours=4),
        required_count=1, status="PUBLISHED", published_at=starts - timedelta(days=1), published_by=hr,
    )
    prior.get_model("lichca", "Assignment").objects.create(public_code="DRILL-ASSIGN", shift=shift, employee=employee)
    for _ in range(2):
        call_command("migrate", interactive=False, verbosity=0)
        executor = MigrationExecutor(connection)
        require(not executor.migration_plan(executor.loader.graph.leaf_nodes()), "Unapplied migration.")
        require(Shift.objects.get(code=CODE).pk == shift.pk, "Published shift did not survive migration.")
        require(EmployeePosition.objects.filter(employee_id=employee.pk, position_id=position.pk).count() == 1,
                "Employee position backfill was lost or duplicated.")
    print("PASS: synthetic 0011 assignment migrated, position backfilled once, repeat migration is clean.", flush=True)


def seed_attachment():
    from django.core.files.base import ContentFile
    from lichca.models import Employee, EvidenceSubmission, EvidenceType

    employee = Employee.objects.get(code="DRILL-NV")
    category = EvidenceType.objects.create(code="DRILL_DOC", name="Minh chứng giả lập", category="TRAINING")
    item = EvidenceSubmission(
        employee=employee, submitted_by=employee.user, evidence_type=category, issued_on=date(2026, 9, 15),
        valid_from=date(2026, 9, 15), reference="DRILL-DOC", issuer_name="Đơn vị giả lập",
    )
    item.attachment.save("synthetic.pdf", ContentFile(DOCUMENT), save=False)
    item.save()


def verify_restored(private_root):
    from django.contrib.auth import get_user_model
    from django.test import Client
    from django.urls import reverse
    from lichca.models import Assignment, EvidenceSubmission, Shift

    require(Shift.objects.filter(code=CODE, status="PUBLISHED").count() == 1, "Published shift not restored.")
    require(Assignment.objects.filter(shift__code=CODE, employee__code="DRILL-NV", state="ACTIVE").count() == 1,
            "Published assignment not restored.")
    expected = sha256(DOCUMENT).hexdigest()
    items = EvidenceSubmission.objects.exclude(attachment="")
    require(items.count() == 1, "Unexpected number of private attachment references in synthetic database.")
    item = items.get()
    require(digest(private_root / item.attachment.name) == expected, "Restored attachment checksum differs.")
    url = reverse("lichca:evidence_attachment", args=[item.pk])
    require(Client().get(url).status_code == 302, "Anonymous download was not redirected to login.")
    for username, expected_status in (("drill_hr", 200), ("drill_employee", 200), ("drill_outside", 404)):
        client = Client()
        client.force_login(get_user_model().objects.get(username=username))
        response = client.get(url)
        try:
            require(response.status_code == expected_status, f"Incorrect download permission for {username}.")
            if expected_status == 200:
                require(sha256(b"".join(response.streaming_content)).hexdigest() == expected, "Download checksum differs.")
        finally:
            response.close()
    print("PASS: published assignment, 1/1 attachment integrity, HR/owner allowed, other branch/anonymous denied.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, help=r"Local SQL Server, for example .\SQLEXPRESS.")
    parser.add_argument("--driver", default="ODBC Driver 17 for SQL Server",
                        choices=["ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server"])
    parser.add_argument("--backup-root", required=True, type=Path,
                        help="Local directory writable by both this user and SQL Server service. Synthetic backups only.")
    args = parser.parse_args()
    if not re.fullmatch(r"(?:\.|localhost|127\.0\.0\.1)(?:\\[A-Za-z0-9_]+)?", args.server, re.IGNORECASE):
        parser.error("Only a local SQL Server instance with integrated authentication is allowed.")
    backup_root = args.backup_root.resolve(strict=True)
    if str(backup_root).startswith("\\\\") or not backup_root.is_dir():
        parser.error("Choose a local directory.")
    started = monotonic()
    name = "test_DT05_Drill_" + uuid4().hex[:16]
    source, restored = name + "_Source", name + "_Restored"
    sname, rname = identifier(source), identifier(restored)
    pyodbc.pooling = False
    sys.path.insert(0, str(ROOT))
    with synthetic_workspace(backup_root, name) as tmp:
        originals, copies = tmp / "evidence-original", tmp / "evidence-restored"
        bak = tmp / "synthetic.bak"
        # The drill never loads the project .env or connects to its configured database.
        os.environ.update(DJANGO_SETTINGS_MODULE="config.settings", DJANGO_SECRET_KEY=token_urlsafe(48),
                          DJANGO_ALLOWED_HOSTS="testserver", DJANGO_DEBUG="false", DT05_ENV_FILE=str(tmp / "unused.env"),
                          DT05_SQL_HOST=args.server, DT05_SQL_DATABASE=source, DT05_SQL_DRIVER=args.driver,
                          DT05_SQL_USER="", DT05_SQL_PASSWORD="", DT05_SQL_ENCRYPT="yes", DT05_SQL_TRUST_CERTIFICATE="yes",
                          DT05_PRIVATE_EVIDENCE_ROOT=str(originals))
        import django
        from django.conf import settings
        from django.core.management import call_command
        from django.db import connection
        from unittest.mock import patch

        settings.DATABASE_CONNECTION_POOLING = False
        django.setup()
        from lichca.models import EvidenceSubmission

        raw = pyodbc.connect(
            f"DRIVER={{{args.driver}}};SERVER={args.server};DATABASE=master;Trusted_Connection=yes;"
            "Encrypt=yes;TrustServerCertificate=yes;", autocommit=True, timeout=10,
        )
        made = []
        try:
            cursor = raw.cursor()
            require(cursor.execute("SELECT DB_NAME()").fetchone()[0] == "master", "Admin channel is not connected to master.")
            require(not any(cursor.execute("SELECT DB_ID(?)", db).fetchone()[0] for db in (source, restored)),
                    "An isolated drill database unexpectedly exists already.")
            cursor.execute(f"CREATE DATABASE {sname}")
            made.append(source)
            use_database(connection, source)
            migrate_from_legacy(call_command, connection)
            seed_attachment()
            connection.close()
            cursor.execute(f"BACKUP DATABASE {sname} TO DISK={sql_string(bak)} WITH COPY_ONLY, CHECKSUM")
            while cursor.nextset():
                pass
            cursor.execute(f"RESTORE VERIFYONLY FROM DISK={sql_string(bak)} WITH CHECKSUM")
            while cursor.nextset():
                pass
            backup_hash = digest(bak)
            manifest = {path.relative_to(originals): digest(path) for path in originals.rglob("*") if path.is_file()}
            require(len(manifest) == 1, "Expected one synthetic private file.")
            shutil.copytree(originals, copies)
            require(all(digest(copies / rel) == value for rel, value in manifest.items()), "Private copy checksum differs.")
            files = cursor.execute(f"RESTORE FILELISTONLY FROM DISK={sql_string(bak)}").fetchall()
            require(len(files) == 2 and {row.Type for row in files} == {"D", "L"}, "Unexpected SQL Server backup layout.")
            moves = ", ".join(
                f"MOVE {sql_string(row.LogicalName)} TO "
                + sql_string(PureWindowsPath(row.PhysicalName).with_name(restored + (".mdf" if row.Type == "D" else ".ldf")))
                for row in files
            )
            require(digest(bak) == backup_hash, "Backup checksum changed before restore.")
            cursor.execute(f"RESTORE DATABASE {rname} FROM DISK={sql_string(bak)} WITH CHECKSUM, {moves}")
            made.append(restored)
            while cursor.nextset():
                pass
            use_database(connection, restored)
            storage = EvidenceSubmission._meta.get_field("attachment").storage
            with patch.object(storage, "_location", str(copies)):
                for key in ("base_location", "location"):
                    storage.__dict__.pop(key, None)
                verify_restored(copies)
            print(f"PASS: native BACKUP/VERIFYONLY/RESTORE (SHA-256 {backup_hash}); {monotonic() - started:.1f}s.", flush=True)
        finally:
            connection.close()
            try:
                with raw.cursor() as cursor:
                    for db in reversed(made):
                        quoted = identifier(db)
                        cursor.execute(f"ALTER DATABASE {quoted} SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
                        cursor.execute(f"DROP DATABASE {quoted}")
                print("Removed only the databases created by this drill.", flush=True)
            finally:
                raw.close()


if __name__ == "__main__":
    main()