"""No-credential SQLite settings for smoke checks, never for deployment."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.exceptions import ImproperlyConfigured


if os.environ.get("DJANGO_SETTINGS_MODULE") != __name__:
    raise ImproperlyConfigured("Select config.settings_ci explicitly.")

# Use an absent file in an isolated directory, never a developer's local .env.
_sandbox = TemporaryDirectory(prefix="dt05-ci-")
_sandbox_path = Path(_sandbox.name)
os.environ.update(
    DJANGO_SECRET_KEY="test-only-dt05-local-ci-not-for-production",
    DT05_ENV_FILE=str(_sandbox_path / "unused.env"),
    DT05_SQL_HOST="not-used-by-ci.invalid",
)

from .settings import *  # noqa: E402,F403 - load shared app, URL and middleware configuration

DEBUG = False
SECRET_KEY = "test-only-dt05-local-ci-not-for-production"
SECRET_KEY_FALLBACKS = []
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
DT05_ENABLE_READINESS = False
PRIVATE_EVIDENCE_ROOT = _sandbox_path / "private-evidence"
