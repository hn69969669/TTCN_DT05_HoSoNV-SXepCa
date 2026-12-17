"""Prepare DT05 SQL data once before a development server starts listening."""

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def prepare_runserver(argv=None):
    arguments = sys.argv if argv is None else argv
    if len(arguments) < 2 or arguments[1] != "runserver":
        return
    if any(flag in arguments[2:] for flag in ("--help", "-h", "--version")):
        return
    production_settings = "config.settings_production"
    if os.environ.get("DJANGO_SETTINGS_MODULE") == production_settings or any(
        flag == f"--settings={production_settings}" or (
            flag == "--settings" and arguments[index + 1:index + 2] == [production_settings]
        )
        for index, flag in enumerate(arguments[2:], start=2)
    ):
        raise SystemExit("Production cannot use runserver. Use python -m scripts.start_production.")
    # Django's autoreloader launches a child process and relaunches it on edits.
    # Only the initial parent should migrate/seed, before any HTTP requests.
    if os.environ.get("RUN_MAIN") == "true":
        return

    print("Checking SQL Server and migrations; initializing demo only for an empty database...", flush=True)
    result = subprocess.run(
        [sys.executable, "-u", str(ROOT / "scripts" / "setup_database.py"),
         "--seed-if-empty"],
        cwd=ROOT,
        check=False,
    )
    if result.returncode:
        print("Web startup stopped: database preparation failed. Fix the SQL/data error above and retry.", file=sys.stderr)
        raise SystemExit(result.returncode)
    print("Database ready. Starting Django development server...", flush=True)
