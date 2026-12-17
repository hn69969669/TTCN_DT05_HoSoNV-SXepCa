"""Disposable SQL demo: explicit local profile, no developer .env or shared sessions."""
import os
import secrets
import sys

from django.core.exceptions import ImproperlyConfigured

from lichca.demo_safety import is_local_demo

if os.environ.get("DJANGO_SETTINGS_MODULE") != __name__ or sys.argv[1:2] == ["runserver"]:
    raise ImproperlyConfigured("Use config.settings_demo explicitly; serve only via serve_demo.")
if not is_local_demo(os.getenv("DT05_SQL_HOST", ""), os.getenv("DT05_SQL_DATABASE", "")):
    raise ImproperlyConfigured("Provide a loopback SQL Server instance and a marked local DT05 demo database.")
if any(os.getenv(key) for key in ("DT05_SQL_USER", "DT05_SQL_PASSWORD", "DT05_ENV_FILE")):
    raise ImproperlyConfigured("Demo requires local Windows authentication without a shared .env.")
if os.getenv("DJANGO_DEBUG", "false").lower() not in ("false", "0", "no", "off"):
    raise ImproperlyConfigured("DEBUG must be off for the isolated demo.")
if os.getenv("DT05_SQL_DRIVER", "ODBC Driver 17 for SQL Server") not in (
    "ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server",
):
    raise ImproperlyConfigured("Use ODBC Driver 17 or 18 for the local demo.")

os.environ.setdefault("DJANGO_SECRET_KEY", secrets.token_urlsafe(48))
from .settings import *  # noqa: E402,F403

SECRET_KEY = secrets.token_urlsafe(48)
SECRET_KEY_FALLBACKS = []
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
AUTHENTICATION_BACKENDS = ["lichca.demo_auth.DemoBackend"]
MIDDLEWARE = ["lichca.demo_safety.loopback_demo"] + MIDDLEWARE
SESSION_COOKIE_NAME = "dt05_demo_session"
CSRF_COOKIE_NAME = "dt05_demo_csrf"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
DATABASES["default"]["OPTIONS"]["extra_params"] = "Encrypt=yes;TrustServerCertificate=yes"
DATABASES["default"]["TEST"] = {"NAME": None}
PRIVATE_EVIDENCE_ROOT = BASE_DIR / ".local" / "demo-evidence" / DATABASES["default"]["NAME"]
