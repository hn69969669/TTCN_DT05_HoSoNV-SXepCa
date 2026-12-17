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
    profiles = {os.environ.get("DJANGO_SETTINGS_MODULE")}
    for index, flag in enumerate(arguments[2:], start=2):
        if flag.startswith("--settings="):
            profiles.add(flag.partition("=")[2])
        elif flag == "--settings":
            profiles.update(arguments[index + 1:index + 2])
    if "config.settings_production" in profiles:
        raise SystemExit("Production cannot use runserver. Use python -m scripts.start_production.")
    if "config.settings_demo" in profiles:
        raise SystemExit("The isolated demo cannot use runserver. Use manage.py serve_demo instead.")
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
