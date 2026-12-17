"""Rehearse an upgrade and native SQL Server restore with synthetic data only."""

import argparse
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
import json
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
sys.path.insert(0, str(ROOT))

from scripts.restore_integrity import (  # noqa: E402
    attachment_inventory, checkout_state, digest, json_digest, require, verify_pair,
)


LEGACY = ("lichca", "0011_minor_evening_clearance")
CODE = "DRILL-SHIFT"
DOCUMENTS = {
    "DRILL-FIRST": b"%PDF-1.4\n% Synthetic training form A\n%%EOF\n",
    "DRILL-SECOND": b"%PDF-1.4\n% Synthetic training form B\n%%EOF\n",
}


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


def seed_attachments():
    from django.core.files.base import ContentFile
    from lichca.models import Employee, EvidenceSubmission, EvidenceType

    employee = Employee.objects.get(code="DRILL-NV")
    category = EvidenceType.objects.create(code="DRILL_DOC", name="Minh chứng giả lập", category="TRAINING")
    for reference, content in DOCUMENTS.items():
        item = EvidenceSubmission(
            employee=employee, submitted_by=employee.user, evidence_type=category, issued_on=date(2026, 9, 15),
            valid_from=date(2026, 9, 15), reference=reference, issuer_name="Đơn vị giả lập",
        )
        item.attachment.save("synthetic.pdf", ContentFile(content), save=False)
        item.save()


def database_snapshot(connection):
    from django.db.migrations.executor import MigrationExecutor
    from lichca.models import Assignment, Branch, Employee, EvidenceSubmission, ManagerBranch, Shift

    executor = MigrationExecutor(connection)
    require(not executor.migration_plan(executor.loader.graph.leaf_nodes()), "Snapshot database is missing migrations.")
    require(Shift.objects.filter(code=CODE, status="PUBLISHED").count() == 1, "Published shift not found.")
    require(Assignment.objects.filter(shift__code=CODE, employee__code="DRILL-NV", state="ACTIVE").count() == 1,
            "Published assignment not found.")
    items = list(EvidenceSubmission.objects.order_by("pk").values_list(
        "pk", "attachment", "employee_id", "submitted_by_id", "reference", "status",
    ))
    require(len(items) == len(DOCUMENTS) and all(row[1] for row in items), "Incomplete synthetic evidence in SQL.")
    shifts = []
    for code, status, branch, position, start, end in Shift.objects.order_by("pk").values_list(
        "code", "status", "branch_id", "position_id", "start_at", "end_at",
    ):
        shifts.append([code, status, branch, position, start.isoformat(), end.isoformat()])
    snapshot = {
        "migrations": sorted(executor.loader.applied_migrations),
        "branches": list(Branch.objects.order_by("pk").values_list("pk", "code")),
        "employees": list(Employee.objects.order_by("pk").values_list("pk", "code", "home_branch_id", "user_id")),
        "scopes": list(ManagerBranch.objects.order_by("pk").values_list("user_id", "branch_id", "role")),
        "assignments": list(Assignment.objects.order_by("pk").values_list(
            "public_code", "shift_id", "employee_id", "state",
        )),
        "shifts": shifts,
        "evidence": items,
    }
    return json_digest(snapshot), [row[1] for row in items]


def verify_restored(private_root):
    from django.contrib.auth import get_user_model
    from django.test import Client
    from django.urls import reverse
    from lichca.models import EvidenceSubmission

    checks = 0
    for item in EvidenceSubmission.objects.order_by("pk"):
        expected = sha256(DOCUMENTS[item.reference]).hexdigest()
        require(digest(private_root / item.attachment.name) == expected, "Restored attachment checksum differs.")
        url = reverse("lichca:evidence_attachment", args=[item.pk])
        require(Client().get(url).status_code == 302, "Anonymous download was not redirected to login.")
        checks += 1
        for username, status in (("drill_hr", 200), ("drill_employee", 200), ("drill_outside", 404)):
            client = Client()
            client.force_login(get_user_model().objects.get(username=username))
            response = client.get(url)
            try:
                require(response.status_code == status, f"Incorrect download permission for {username}.")
                if status == 200:
                    require(sha256(b"".join(response.streaming_content)).hexdigest() == expected, "Download checksum differs.")
            finally:
                response.close()
            checks += 1
    return checks


def reject_broken_pairs(workspace, references, originals, inventory, manifest):
    broken = workspace / "unmatched-evidence"
    broken.mkdir()
    try:
        verify_pair(references, broken, inventory, manifest)
    except RuntimeError as error:
        require("missing=2" in str(error), "SQL-only restore did not fail for missing files.")
    else:
        raise RuntimeError("SQL-only restore unexpectedly passed.")
    shutil.copytree(originals, broken, dirs_exist_ok=True)
    (broken / references[0]).write_bytes(b"another synthetic snapshot")
    try:
        verify_pair(references, broken, inventory, manifest)
    except RuntimeError as error:
        require("changed=1" in str(error), "Cross-snapshot copy did not fail for changed bytes.")
    else:
        raise RuntimeError("Cross-snapshot copy unexpectedly passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, help=r"Local SQL Server, for example .\SQLEXPRESS.")
    parser.add_argument("--driver", default="ODBC Driver 17 for SQL Server",
                        choices=["ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server"])
    parser.add_argument("--backup-root", required=True, type=Path,
                        help="Local directory writable by both this user and SQL Server service. Synthetic backups only.")
    parser.add_argument("--expected-sha", help="Exact clean Git release SHA (40 hex characters).")
    parser.add_argument("--receipt", type=Path, help="New JSON file containing synthetic evidence summary.")
    args = parser.parse_args()
    if not re.fullmatch(r"(?:\.|localhost|127\.0\.0\.1)(?:\\[A-Za-z0-9_]+)?", args.server, re.IGNORECASE):
        parser.error("Only a local SQL Server instance with integrated authentication is allowed.")
    backup_root = args.backup_root.resolve(strict=True)
    if str(backup_root).startswith("\\\\") or not backup_root.is_dir():
        parser.error("Choose a local directory.")
    revision = checkout_state(ROOT, args.expected_sha)
    receipt_file = args.receipt if args.receipt is not None else None
    if receipt_file is not None:
        require(receipt_file.suffix.lower() == ".json", "Choose a .json receipt path.")
        require(receipt_file.parent.is_dir() and not receipt_file.exists(), "Receipt must be a new file in an existing directory.")
    started = monotonic()
    bundle_id = uuid4().hex
    name = "test_DT05_Drill_" + bundle_id[:16]
    source, restored = name + "_Source", name + "_Restored"
    sname, rname = identifier(source), identifier(restored)
    pyodbc.pooling = False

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
            seed_attachments()
            source_snapshot, source_refs = database_snapshot(connection)
            inventory = attachment_inventory(originals)
            private_checksum = json_digest(inventory)
            verify_pair(source_refs, originals, inventory, private_checksum)
            connection.close()
            captured_at = datetime.now(UTC)
            cursor.execute(
                f"BACKUP DATABASE {sname} TO DISK={sql_string(bak)} WITH COPY_ONLY, CHECKSUM, NAME={sql_string(bundle_id)}"
            )
            while cursor.nextset():
                pass
            cursor.execute(f"RESTORE VERIFYONLY FROM DISK={sql_string(bak)} WITH CHECKSUM")
            while cursor.nextset():
                pass
            backup_hash = digest(bak)
            headers = cursor.execute(f"RESTORE HEADERONLY FROM DISK={sql_string(bak)}").fetchall()
            require(len(headers) == 1 and headers[0].BackupName == bundle_id and headers[0].DatabaseName == source,
                    "Native SQL backup is not from this rehearsal bundle.")
            reject_broken_pairs(tmp, source_refs, originals, inventory, private_checksum)
            shutil.copytree(originals, copies)
            files = cursor.execute(f"RESTORE FILELISTONLY FROM DISK={sql_string(bak)}").fetchall()
            require(len(files) == 2 and {row.Type for row in files} == {"D", "L"}, "Unexpected SQL Server backup layout.")
            moves = ", ".join(
                f"MOVE {sql_string(row.LogicalName)} TO "
                + sql_string(PureWindowsPath(row.PhysicalName).with_name(restored + (".mdf" if row.Type == "D" else ".ldf")))
                for row in files
            )
            require(digest(bak) == backup_hash, "Backup checksum changed before restore.")
            restore_started = monotonic()
            cursor.execute(f"RESTORE DATABASE {rname} FROM DISK={sql_string(bak)} WITH CHECKSUM, {moves}")
            made.append(restored)
            while cursor.nextset():
                pass
            use_database(connection, restored)
            restored_snapshot, restored_refs = database_snapshot(connection)
            require(restored_snapshot == source_snapshot, "Restored database does not match backup snapshot.")
            file_count = verify_pair(restored_refs, copies, inventory, private_checksum)
            storage = EvidenceSubmission._meta.get_field("attachment").storage
            with patch.object(storage, "_location", str(copies)):
                for key in ("base_location", "location"):
                    storage.__dict__.pop(key, None)
                access_checks = verify_restored(copies)
            restore_seconds = round(monotonic() - restore_started, 2)
            print(
                f"PASS: matched SQL and private data ({file_count}/{len(DOCUMENTS)} files; {access_checks} access checks); "
                "SQL-only and mismatched file bundle refused.", flush=True,
            )
            print(f"PASS: native BACKUP/VERIFYONLY/RESTORE (SHA-256 {backup_hash}); {restore_seconds:.2f}s to verify restore.", flush=True)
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

    require(checkout_state(ROOT, args.expected_sha) == revision, "Checkout changed during the drill; evidence invalid.")
    receipt = {
        "status": "PASS",
        "scope": "synthetic-local-restore-only",
        "bundle_id": bundle_id,
        "captured_at_utc": captured_at.isoformat(),
        "source": revision,
        "sql_backup_sha256": backup_hash,
        "sql_snapshot_sha256": source_snapshot,
        "private_manifest_sha256": private_checksum,
        "matched_files": file_count,
        "access_checks": access_checks,
        "refused_incomplete_pairs": ["SQL-only", "different-file-bytes"],
        "restore_verification_seconds": restore_seconds,
        "drill_seconds": round(monotonic() - started, 2),
    }
    if receipt_file is not None:
        with receipt_file.open("x", encoding="utf-8") as handle:
            json.dump(receipt, handle, indent=2)
            handle.write("\n")
    print(json.dumps(receipt, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()