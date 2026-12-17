"""Fail-closed settings for the separately managed production/staging service."""

import os
from pathlib import Path
import re

from django.core.exceptions import ImproperlyConfigured


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"Required production environment variable: {name}.")
    return value


def external_path(name):
    path = Path(required(name))
    if not path.is_absolute():
        raise ImproperlyConfigured(f"{name} must be an absolute path.")
    return path.resolve()


if os.environ.get("DJANGO_SETTINGS_MODULE") != __name__:
    raise ImproperlyConfigured("Select config.settings_production explicitly.")
if os.environ.get("DT05_ENV_FILE"):
    raise ImproperlyConfigured("Production uses service environment variables, not DT05_ENV_FILE.")
if os.environ.get("DJANGO_DEBUG", "false").strip().lower() not in {"false", "no", "0", "off"}:
    raise ImproperlyConfigured("DEBUG must be off in production.")

key = required("DJANGO_SECRET_KEY")
if len(key) < 50 or len(set(key)) < 8 or key.lower().startswith(("django-insecure-", "change-me", "replace-me")):
    raise ImproperlyConfigured("Configure a strong production Django key.")

hosts = required("DJANGO_ALLOWED_HOSTS").split(",")
hosts = [host.strip().lower() for host in hosts]
fqdn = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?")
if not all(fqdn.fullmatch(host) and not host.endswith(".localhost") for host in hosts):
    raise ImproperlyConfigured("Configure explicit application DNS names; wildcards, ports and local addresses are not allowed.")

required("DT05_SQL_HOST")
database = required("DT05_SQL_DATABASE")
if (not re.fullmatch(r"[A-Za-z0-9_]{1,128}", database) or database.lower() in {"master", "tempdb", "model", "msdb"}
        or database.lower().startswith(("test_", "dt05_dev", "dt05_demo"))):
    raise ImproperlyConfigured("Select a dedicated production/staging SQL database.")
if os.environ.get("DT05_SQL_ENCRYPT", "yes") != "yes" or os.environ.get("DT05_SQL_TRUST_CERTIFICATE", "no") != "no":
    raise ImproperlyConfigured("Production SQL requires encryption and certificate verification.")
if bool(os.environ.get("DT05_SQL_USER", "").strip()) != bool(os.environ.get("DT05_SQL_PASSWORD", "")):
    raise ImproperlyConfigured("Configure both SQL login fields or use an approved Windows service identity.")

from .settings import *  # noqa: E402,F403 - shared application settings, no local .env in this mode

DEBUG = False
DT05_ENABLE_READINESS = True
SECRET_KEY = key
ALLOWED_HOSTS = hosts
STATIC_ROOT = external_path("DT05_STATIC_ROOT")
PRIVATE_EVIDENCE_ROOT = external_path("DT05_PRIVATE_EVIDENCE_ROOT")
if not PRIVATE_EVIDENCE_ROOT.is_dir():
    raise ImproperlyConfigured("Provision the private evidence directory before starting production.")
if (
    STATIC_ROOT.is_relative_to(BASE_DIR) or PRIVATE_EVIDENCE_ROOT.is_relative_to(BASE_DIR)
    or BASE_DIR.is_relative_to(STATIC_ROOT) or BASE_DIR.is_relative_to(PRIVATE_EVIDENCE_ROOT)
    or STATIC_ROOT.is_relative_to(PRIVATE_EVIDENCE_ROOT)
    or PRIVATE_EVIDENCE_ROOT.is_relative_to(STATIC_ROOT)
):
    raise ImproperlyConfigured("Static and private storage must be separate directories outside the source tree.")

DATABASES["default"].update(NAME=database, TEST={"NAME": None})
DATABASES["default"]["OPTIONS"]["extra_params"] = "Encrypt=yes;TrustServerCertificate=no"

SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"
# Waitress translates the scheme from the trusted local proxy. Django itself trusts no forwarding header.
SECURE_PROXY_SSL_HEADER = None
