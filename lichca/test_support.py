"""Explicit historical custom-evidence fixture for pre-expansion regressions."""

from django.core.management import call_command as django_call_command


def call_command(command_name, *args, **kwargs):
    if command_name in {"seed_demo", "check_demo_data"}:
        kwargs.setdefault("include_custom_demo", True)
    return django_call_command(command_name, *args, **kwargs)
