"""Explicit production maintenance commands, never invoked by the WSGI service."""

import argparse
import os

from .start_production import SETTINGS


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    migration = subcommands.add_parser("migrate")
    mode = migration.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--apply", action="store_true")
    subcommands.add_parser("check")
    subcommands.add_parser("collectstatic")
    subcommands.add_parser("createsuperuser")
    args = parser.parse_args(argv)
    if os.environ.get("DJANGO_SETTINGS_MODULE", SETTINGS) != SETTINGS:
        parser.error("Unset DJANGO_SETTINGS_MODULE or select config.settings_production.")
    os.environ["DJANGO_SETTINGS_MODULE"] = SETTINGS

    options = {
        "migrate": ["--noinput", "--check" if getattr(args, "check", False) else "--plan"],
        "check": ["--deploy", "--fail-level", "ERROR"],
        "collectstatic": ["--noinput"],
        "createsuperuser": [],
    }[args.command]
    if args.command == "migrate" and args.apply:
        options = ["--noinput"]
    from django.core.management import execute_from_command_line

    execute_from_command_line(["manage_production", args.command, *options])


if __name__ == "__main__":
    main()
