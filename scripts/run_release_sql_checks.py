"""Run TTCN checks on an isolated, auto-cleaned local SQL Server database."""
import argparse
import builtins
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True)
    parser.add_argument("--driver", default="ODBC Driver 17 for SQL Server",
                        choices=("ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server"))
    parser.add_argument("--verbosity", type=int, choices=(0, 1, 2), default=1)
    parser.add_argument("labels", nargs="*", default=["lichca"])
    args = parser.parse_args()
    if not re.fullmatch(r"(?:localhost|127\.0\.0\.1|\.)(?:\\[A-Za-z0-9_]+)?", args.server, re.IGNORECASE):
        parser.error("Use a local SQL Server instance with Windows authentication.")
    if any(not re.fullmatch(r"lichca(?:\.[A-Za-z_][A-Za-z0-9_]*)*", label) for label in args.labels):
        parser.error("Only test labels under lichca are accepted.")
    sys.path.insert(0, str(ROOT))
    import pyodbc

    pyodbc.pooling = False
    from mssql.creation import DatabaseCreation

    nonce = uuid4().hex
    name = "test_DT05_Release_" + nonce
    base = "DT05_Unused_" + nonce
    state = {"created": False, "destroyed": False}

    def catalog():
        connection = pyodbc.connect(
            f"DRIVER={{{args.driver}}};SERVER={args.server};DATABASE=master;Trusted_Connection=yes;"
            "Encrypt=yes;TrustServerCertificate=yes;", autocommit=True, timeout=6,
        )
        try:
            row = connection.cursor().execute(
                "SELECT DB_NAME(), HAS_PERMS_BY_NAME(NULL,NULL,'CREATE ANY DATABASE'), DB_ID(?), DB_ID(?)",
                name, base,
            ).fetchone()
            return tuple(row)
        finally:
            connection.close()

    empty = ("master", 1, None, None)
    require(catalog() == empty, "An isolated test name exists already, or SQL test permissions are missing.")
    original_create = DatabaseCreation._execute_create_test_db
    original_drop = DatabaseCreation._destroy_test_db

    def create_only_mine(self, cursor, parameters, keepdb=False):
        require(not state["created"] and not keepdb, "Unexpected repeat creation.")
        require(self.connection.settings_dict["HOST"] == args.server, "Wrong SQL Server.")
        require(parameters["dbname"] == self.connection.ops.quote_name(name), "Refusing unrelated database creation.")
        require(catalog() == empty, "Database name is not isolated.")
        result = original_create(self, cursor, parameters, keepdb=keepdb)
        state["created"] = True
        return result

    def drop_only_mine(self, test_database_name, verbosity):
        require(state["created"] and not state["destroyed"] and test_database_name == name,
                "Refusing unrelated database deletion.")
        require(self.connection.settings_dict["HOST"] == args.server and catalog()[2] is not None,
                "Refusing deletion outside the isolated SQL Server.")
        result = original_drop(self, test_database_name, verbosity)
        state["destroyed"] = True
        return result

    def refuse_prompt(*_args, **_kwargs):
        raise RuntimeError("Unexpected DB prompt; no overwrite allowed.")

    for key in list(os.environ):
        if key.upper().startswith(("DT05_", "DJANGO_")):
            del os.environ[key]
    with TemporaryDirectory(prefix="dt05-release-") as temporary:
        os.environ.update(
            DJANGO_SETTINGS_MODULE="config.settings", DJANGO_SECRET_KEY=uuid4().hex + nonce,
            DJANGO_DEBUG="false", DT05_ENV_FILE=str(Path(temporary) / "absent.env"),
            DT05_SQL_HOST=args.server, DT05_SQL_DATABASE=base, DT05_TEST_DATABASE=name,
            DT05_SQL_DRIVER=args.driver, DT05_SQL_ENCRYPT="yes", DT05_SQL_TRUST_CERTIFICATE="yes",
            DT05_PRIVATE_EVIDENCE_ROOT=str(Path(temporary) / "private"),
        )
        import django
        from django.db import connections
        from django.test.runner import DiscoverRunner

        django.setup()
        connection = connections["default"]
        config = connection.settings_dict
        require(config["HOST"] == args.server and config["NAME"] == base and config["TEST"]["NAME"] == name
                and not config["USER"] and not config["PASSWORD"], "Unexpected Django test configuration.")
        old_input = builtins.input
        DatabaseCreation._execute_create_test_db = create_only_mine
        DatabaseCreation._destroy_test_db = drop_only_mine
        builtins.input = refuse_prompt
        try:
            print(f"SQL test database isolated: {name}", flush=True)
            failed = DiscoverRunner(verbosity=args.verbosity, interactive=True, keepdb=False, parallel=1).run_tests(args.labels)
        finally:
            try:
                connections.close_all()
                if state["created"] and not state["destroyed"] and catalog()[2] is not None:
                    connection.creation._destroy_test_db(name, args.verbosity)
                require(catalog() == empty, "The synthetic SQL test database was not cleaned up.")
                print("SQL isolation postflight PASS (synthetic database absent).", flush=True)
            finally:
                DatabaseCreation._execute_create_test_db = original_create
                DatabaseCreation._destroy_test_db = original_drop
                builtins.input = old_input
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
