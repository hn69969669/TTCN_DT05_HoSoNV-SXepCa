"""Production configuration and readiness tests with no SQL Server connection."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.db import OperationalError
from django.test import RequestFactory, SimpleTestCase

from config import readiness
from scripts import manage_production, start_production
from scripts.server_startup import prepare_runserver


ROOT = Path(__file__).resolve().parent.parent
CONFIG = "config.settings_production"


class ReadinessTests(SimpleTestCase):
    def test_reports_current_schema_and_never_runs_migrations(self):
        with patch.object(readiness, "connections", {"default": MagicMock()}) as connections, \
             patch.object(readiness, "MigrationExecutor") as executor:
            cursor = connections["default"].cursor.return_value.__enter__.return_value
            cursor.fetchone.return_value = (1,)
            loader = executor.return_value.loader
            loader.applied_migrations = {}
            loader.disk_migrations = {}
            executor.return_value.migration_plan.return_value = []
            self.assertTrue(readiness.database_ready())
            cursor.execute.assert_called_once_with("SELECT 1")
            executor.return_value.migrate.assert_not_called()
            loader.check_consistent_history.assert_called_once_with(connections["default"])
            executor.return_value.migration_plan.return_value = ["pending"]
            self.assertFalse(readiness.database_ready())
            executor.return_value.migration_plan.return_value = []
            loader.applied_migrations = {("lichca", "9999_future"): None}
            self.assertFalse(readiness.database_ready())

    def test_readiness_never_leaks_database_error(self):
        request = RequestFactory().get("/-/ready/", secure=True)
        with patch.object(readiness, "database_ready", side_effect=OperationalError("SQL simulated credential-like data")):
            with self.assertLogs("config.readiness", "WARNING") as logs:
                result = readiness.readiness(request)
            self.assertEqual(result.status_code, 503)
            self.assertJSONEqual(result.content, {"status": "not_ready"})
            self.assertNotIn("credential-like", " ".join(logs.output))
            self.assertIn("no-store", result["Cache-Control"])
        with patch.object(readiness, "database_ready", return_value=True):
            result = readiness.readiness(request)
            self.assertEqual(result.status_code, 200)
            self.assertJSONEqual(result.content, {"status": "ready"})

    def test_readiness_uses_generic_failure_for_pending_schema(self):
        request = RequestFactory().get("/-/ready/", secure=True)
        with patch.object(readiness, "database_ready", return_value=False):
            result = readiness.readiness(request)
        self.assertEqual(result.status_code, 503)
        self.assertJSONEqual(result.content, {"status": "not_ready"})

    def test_production_runserver_is_refused_before_setup(self):
        with patch.dict(os.environ, {"DJANGO_SETTINGS_MODULE": CONFIG}), \
             patch("scripts.server_startup.subprocess.run") as run:
            with self.assertRaises(SystemExit):
                prepare_runserver(["manage.py", "runserver"])
            run.assert_not_called()
        with patch.dict(os.environ, {"DJANGO_SETTINGS_MODULE": "config.settings"}), \
             patch("scripts.server_startup.subprocess.run") as run:
            for override in ([f"--settings={CONFIG}"], ["--settings", CONFIG]):
                with self.assertRaises(SystemExit):
                    prepare_runserver(["manage.py", "runserver", *override])
            run.assert_not_called()

    def test_production_serve_uses_only_loopback_and_no_write_command(self):
        serve = MagicMock()
        with patch.dict(os.environ, {"DJANGO_SETTINGS_MODULE": CONFIG}), \
             patch.dict(sys.modules, {"waitress": SimpleNamespace(serve=serve)}), \
             patch("django.core.wsgi.get_wsgi_application") as application, \
             patch("django.core.management.execute_from_command_line") as management:
            start_production.main(["--port", "8030"])
        serve.assert_called_once_with(
            application.return_value, host="127.0.0.1", port=8030, expose_tracebacks=False,
            trusted_proxy="127.0.0.1", trusted_proxy_count=1,
            trusted_proxy_headers={"x-forwarded-proto"}, clear_untrusted_proxy_headers=True,
        )
        management.assert_not_called()

    def test_migrate_is_a_plan_unless_apply_is_explicit(self):
        with patch.dict(os.environ, {"DJANGO_SETTINGS_MODULE": CONFIG}), \
             patch("django.core.management.execute_from_command_line") as command:
            for options, expected in [
                ([], ["--noinput", "--plan"]),
                (["--check"], ["--noinput", "--check"]),
                (["--apply"], ["--noinput"]),
            ]:
                manage_production.main(["migrate", *options])
                command.assert_called_with(["manage_production", "migrate", *expected])


class ProductionSettingsTests(SimpleTestCase):
    def settings_probe(self, arguments, **overrides):
        with TemporaryDirectory(prefix="dt05-settings-") as root:
            root = Path(root)
            private = root / "private"
            private.mkdir()
            environment = {
                key: value for key, value in os.environ.items()
                if not key.startswith(("DJANGO_", "DT05_"))
            }
            environment.update({
                "DJANGO_SETTINGS_MODULE": CONFIG, "DJANGO_SECRET_KEY": "testers-only-abcdefghijklmnopqrstuvwxyz0123456789ABCDEF",
                "DJANGO_ALLOWED_HOSTS": "schedule.example.org", "DT05_SQL_HOST": "sql.example.org",
                "DT05_SQL_DATABASE": "DT05_Staging", "DT05_STATIC_ROOT": str(root / "static"),
                "DT05_PRIVATE_EVIDENCE_ROOT": str(private),
            })
            for key, value in overrides.items():
                if value is None:
                    del environment[key]
                else:
                    environment[key] = value
            return subprocess.run([sys.executable, "-B", *arguments], env=environment, cwd=ROOT,
                                  text=True, capture_output=True, check=False, timeout=20)

    def test_production_flags_and_readiness_route(self):
        probe = (
            "import django; django.setup(); "
            "from django.conf import settings; from django.urls import resolve; "
            "assert not settings.DEBUG and settings.SECURE_SSL_REDIRECT and settings.SESSION_COOKIE_SECURE; "
            "assert settings.CSRF_COOKIE_SECURE and settings.SESSION_COOKIE_HTTPONLY and not settings.SECURE_PROXY_SSL_HEADER; "
            "assert settings.DATABASES['default']['OPTIONS']['extra_params'] == 'Encrypt=yes;TrustServerCertificate=no'; "
            "assert resolve('/-/ready/').url_name == 'production-readiness'; "
            "print('OK')"
        )
        result = self.settings_probe(["-c", probe])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "OK")

    def test_production_rejects_demo_or_incomplete_configuration(self):
        probe = ["-c", "from django.conf import settings; print(settings.DEBUG)"]
        invalid = [
            {"DJANGO_SECRET_KEY": None}, {"DJANGO_DEBUG": "true"}, {"DJANGO_ALLOWED_HOSTS": "*"},
            {"DT05_SQL_DATABASE": "DT05_Demo"}, {"DT05_SQL_TRUST_CERTIFICATE": "yes"},
            {"DT05_ENV_FILE": ".env"}, {"DT05_STATIC_ROOT": "relative/static"},
        ]
        for config in invalid:
            with self.subTest(config=list(config)):
                result = self.settings_probe(probe, **config)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ImproperlyConfigured", result.stderr)
                self.assertEqual(result.stdout, "")
