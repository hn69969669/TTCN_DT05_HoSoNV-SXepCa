from datetime import date
from io import StringIO
from unittest.mock import MagicMock, Mock, patch

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from scripts.server_startup import prepare_runserver

from .demo_auth import DemoBackend, has_demo_digest
from .demo_safety import DEMO_UNSET_PASSWORD, EXISTING_DEMO, loopback_demo, reject_marked_demo, require_demo_database
from .models import Branch, Employee, ManagerBranch


User = get_user_model()
PROFILE = "config.settings_demo"
HOSTS = ["127.0.0.1", "localhost"]
COMMAND = "lichca.management.commands.demo_passwords"


class DemoGuardTests(SimpleTestCase):
    def test_runserver_cannot_start_automatic_setup(self):
        with patch("scripts.server_startup.subprocess.run") as run:
            for flags in (["--settings=" + PROFILE], ["--settings", PROFILE]):
                with self.assertRaises(SystemExit):
                    prepare_runserver(["manage.py", "runserver", "0.0.0.0:8181", *flags])
            with patch.dict("os.environ", {"DJANGO_SETTINGS_MODULE": PROFILE}):
                with self.assertRaises(SystemExit):
                    prepare_runserver(["manage.py", "runserver"])
            run.assert_not_called()

    @override_settings(SETTINGS_MODULE=PROFILE, DEBUG=False, ALLOWED_HOSTS=HOSTS)
    @patch("lichca.demo_safety.socket.gethostname", return_value="TEST-PC")
    @patch("lichca.demo_safety.connection")
    def test_sql_identity_and_provenance_are_both_required(self, db, hostname):
        name = "DT05_Demo_Synthetic"
        config = {
            "ENGINE": "mssql", "HOST": r"localhost\SQL", "NAME": name,
            "OPTIONS": {"extra_params": "Encrypt=yes;TrustServerCertificate=yes"},
        }
        db.settings_dict = config
        result = db.cursor.return_value.__enter__.return_value.fetchone
        for mismatch in (None, (name, "OTHER", name), ("source", "TEST-PC", name),
                         (name, "TEST-PC", None), (name, "TEST-PC", "source")):
            result.return_value = mismatch
            with self.assertRaises(CommandError):
                require_demo_database()
        result.return_value = (name, "test-pc", name)
        require_demo_database()
        with patch.dict(config, NAME=EXISTING_DEMO):
            with self.assertRaises(CommandError):
                require_demo_database()
            result.return_value = (EXISTING_DEMO, "TEST-PC", EXISTING_DEMO)
            self.assertEqual(require_demo_database(), EXISTING_DEMO)
        db.cursor.reset_mock()
        for change in (
            {"HOST": "external.invalid"}, {"HOST": "localhost;Server=remote"},
            {"NAME": "DT05_Dev"}, {"ENGINE": "sqlite"}, {"USER": "svc"},
            {"OPTIONS": {"extra_params": "Encrypt=yes;TrustServerCertificate=yes;Server=remote"}},
        ):
            with patch.dict(config, change), self.assertRaises(CommandError):
                require_demo_database()
        for change in (
            {"DEBUG": True}, {"SETTINGS_MODULE": "config.settings_production"}, {"ALLOWED_HOSTS": ["*"]},
        ):
            with override_settings(**change), self.assertRaises(CommandError):
                require_demo_database()
        db.cursor.assert_not_called()

    @override_settings(SETTINGS_MODULE="config.settings")
    def test_only_explicitly_marked_reserved_databases_block_normal_profile(self):
        db = MagicMock()
        db.settings_dict = {"ENGINE": "mssql", "NAME": "DT05_Dev"}
        reject_marked_demo(None, db)
        db.cursor.assert_not_called()
        db.settings_dict["NAME"] = EXISTING_DEMO
        row = db.cursor.return_value.__enter__.return_value.fetchone
        row.return_value = None
        reject_marked_demo(None, db)
        db.close.assert_not_called()
        row.return_value = (1,)
        with self.assertRaises(ImproperlyConfigured):
            reject_marked_demo(None, db)
        db.close.assert_called_once()
        self.assertEqual(db.cursor.call_count, 2)

    @override_settings(SETTINGS_MODULE=PROFILE, DEBUG=False, ALLOWED_HOSTS=HOSTS)
    @patch("lichca.demo_safety.socket.gethostname", return_value="TEST-PC")
    def test_new_demo_connections_fail_closed_before_other_management_commands(self, hostname):
        db = MagicMock()
        db.settings_dict = {
            "ENGINE": "mssql", "HOST": r"localhost\SQL", "NAME": EXISTING_DEMO,
            "OPTIONS": {"extra_params": "Encrypt=yes;TrustServerCertificate=yes"},
        }
        row = db.cursor.return_value.__enter__.return_value.fetchone
        row.return_value = (EXISTING_DEMO, "TEST-PC", EXISTING_DEMO)
        reject_marked_demo(None, db)
        db.close.assert_not_called()
        row.return_value = None
        with self.assertRaises(CommandError):
            reject_marked_demo(None, db)
        db.close.assert_called_once()

    @override_settings(ALLOWED_HOSTS=HOSTS)
    @patch("lichca.demo_safety.require_demo_database")
    def test_loopback_host_peer_and_provenance_fail_closed(self, guard):
        handler = Mock(return_value=HttpResponse("OK"))
        view = loopback_demo(handler)
        factory = RequestFactory(HTTP_HOST="127.0.0.1:8082")
        for change in (
            {"REMOTE_ADDR": "192.0.2.2"}, {"HTTP_HOST": "external.invalid"},
            {"HTTP_FORWARDED": "for=local"}, {"HTTP_X_FORWARDED_FOR": "127.0.0.1"},
            {"HTTP_X_REAL_IP": "127.0.0.1"},
        ):
            self.assertEqual(view(factory.get("/", **change)).status_code, 403)
        guard.assert_not_called()
        guard.side_effect = CommandError("bad marker")
        self.assertEqual(view(factory.get("/")).status_code, 503)
        handler.assert_not_called()
        guard.side_effect = None
        self.assertEqual(view(factory.get("/")).status_code, 200)

    @patch("lichca.management.commands.serve_demo.run")
    @patch("lichca.management.commands.serve_demo.require_demo_database")
    @patch("lichca.management.commands.serve_demo.get_wsgi_application")
    def test_server_binds_only_loopback(self, wsgi, guard, run):
        call_command("serve_demo", port=8297)
        guard.assert_called_once()
        self.assertEqual(run.call_args.args[:2], ("127.0.0.1", 8297))

    def test_regular_profile_denies_both_commands_before_sql(self):
        for command in ("serve_demo", "demo_passwords"):
            with self.assertRaises(CommandError):
                call_command(command)


@override_settings(AUTHENTICATION_BACKENDS=["lichca.demo_auth.DemoBackend"])
class DemoPasswordTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.branch = Branch.objects.create(code="DEMO1", name="Mẫu", federal_state="BE")
        cls.worker = User.objects.create(username="renamed-worker", password=DEMO_UNSET_PASSWORD)
        Employee.objects.create(
            user=cls.worker, display_name="Nhân viên mẫu", code="DEMO001",
            home_branch=cls.branch, started_on=date(2026, 1, 1),
        )
        cls.admin = User.objects.create(username="renamed-admin", password=DEMO_UNSET_PASSWORD)
        ManagerBranch.objects.create(user=cls.admin, branch=cls.branch, role=ManagerBranch.Role.ADMIN)

    def run_command(self, apply=False, database=EXISTING_DEMO, **options):
        output = StringIO()
        with patch(COMMAND + ".require_demo_database", return_value=database), patch(COMMAND + ".lock_schedule"):
            call_command("demo_passwords", apply=apply, stdout=output, **options)
        return output.getvalue()

    @patch.object(PBKDF2PasswordHasher, "iterations", 2000)
    def test_opt_in_replacement_requires_current_snapshot_and_preserves_exclusions(self):
        User.objects.filter(pk=self.admin.pk).update(password="pbkdf2_sha256$bad")
        with self.assertRaises(CommandError):
            self.run_command(replace_existing=True)
        self.admin.set_password("test-old-credential")
        self.admin.save()
        technical = User.objects.create_superuser("technical-fixture", password="fixture-only-old-password")
        suppressed = User.objects.create_user("blocked-fixture", password=None)
        ManagerBranch.objects.create(user=suppressed, branch=self.branch)
        with self.assertRaises(CommandError):
            self.run_command(replace_existing=True, database="DT05_Demo_Synthetic")
        with self.assertRaises(CommandError):
            self.run_command(apply=True, replace_existing=True)
        preview = self.run_command(replace_existing=True)
        self.assertIn("new=1, unchanged=0, excluded=2, replaced=1", preview)
        self.assertNotIn(self.admin.password, preview)
        self.assertNotIn(self.admin.username, preview)
        stale = preview.strip().split("confirm=")[1]
        ManagerBranch.objects.filter(user=self.admin).update(role=ManagerBranch.Role.MANAGER)
        with self.assertRaises(CommandError):
            self.run_command(apply=True, replace_existing=True, confirm=stale)
        self.assertEqual(User.objects.get(pk=self.admin.pk).password, self.admin.password)
        current = self.run_command(replace_existing=True).strip().split("confirm=")[1]
        with patch(COMMAND + "._fingerprint", side_effect=[current, "role-change"]), self.assertRaises(CommandError):
            self.run_command(apply=True, replace_existing=True, confirm=current)
        self.assertEqual(User.objects.get(pk=self.admin.pk).password, self.admin.password)
        self.run_command(apply=True, replace_existing=True, confirm=current)
        self.assertEqual(User.objects.get(pk=technical.pk).password, technical.password)
        self.assertEqual(User.objects.get(pk=suppressed.pk).password, suppressed.password)
        with patch("lichca.demo_auth.require_demo_database"):
            self.assertTrue(self.client.login(username=self.admin.username, password=self.admin.username))
            self.assertFalse(self.client.login(username=self.admin.username, password="test-old-credential"))
        with self.assertRaises(CommandError):
            self.run_command(apply=True, replace_existing=True, confirm=current)

    def test_preview_idempotency_and_profile_isolation(self):
        preview = self.run_command()
        self.assertIn("PREVIEW: new=2", preview)
        self.assertNotIn(self.worker.username, preview)
        self.worker.refresh_from_db()
        self.assertEqual(self.worker.password, DEMO_UNSET_PASSWORD)
        self.assertIn("APPLIED: new=2", self.run_command(apply=True))
        self.worker.refresh_from_db()
        digest = self.worker.password
        self.assertTrue(has_demo_digest(self.worker))
        self.assertNotIn(self.worker.username, digest)
        with patch("lichca.demo_auth.require_demo_database"):
            self.assertTrue(self.client.login(username=self.worker.username, password=self.worker.username))
            self.assertFalse(self.client.login(username=self.worker.username, password="other"))
            self.assertTrue(self.client.login(username=self.admin.username, password=self.admin.username))
        with override_settings(AUTHENTICATION_BACKENDS=["django.contrib.auth.backends.ModelBackend"]):
            self.assertIsNone(authenticate(username=self.worker.username, password=self.worker.username))
        self.assertIn("new=0, unchanged=2", self.run_command(apply=True))
        self.worker.refresh_from_db()
        self.assertEqual(self.worker.password, digest)
        self.assertEqual(self.worker.username, "renamed-worker")

    def test_custom_password_or_disabled_login_is_not_reset(self):
        for value in ("!deliberately-disabled", "different-credential"):
            User.objects.filter(pk=self.admin.pk).update(password=value)
            for apply in (False, True):
                with self.assertRaises(CommandError):
                    self.run_command(apply=apply)
            self.admin.refresh_from_db()
            self.worker.refresh_from_db()
            self.assertEqual(self.worker.password, DEMO_UNSET_PASSWORD)
            self.assertEqual(self.admin.password, value)

    def test_inactive_privileged_and_unscoped_accounts_excluded(self):
        others = [User.objects.create(username=f"account-{idx}", password=DEMO_UNSET_PASSWORD, **flags)
                  for idx, flags in enumerate(({"is_staff": True}, {"is_superuser": True},
                                               {"is_active": False}, {}, {}, {}))]
        for user in others[:-1]:
            ManagerBranch.objects.create(user=user, branch=self.branch)
        others[3].groups.add(Group.objects.create(name="unrelated"))
        others[4].user_permissions.add(Permission.objects.first())
        self.assertIn("new=2, unchanged=0, excluded=6", self.run_command(apply=True))
        self.assertEqual(User.objects.filter(password=DEMO_UNSET_PASSWORD).count(), 6)
        self.assertFalse(User.objects.get(pk=others[2].pk).is_active)

    def test_privilege_change_invalidates_demo_session_and_password(self):
        self.run_command(apply=True)
        backend = DemoBackend()
        self.assertIsNotNone(backend.get_user(self.admin.pk))
        User.objects.filter(pk=self.admin.pk).update(is_staff=True, is_superuser=True)
        self.assertIsNone(backend.get_user(self.admin.pk))
        with patch("lichca.demo_auth.require_demo_database"):
            self.assertFalse(self.client.login(username=self.admin.username, password=self.admin.username))

    def test_renaming_user_invalidates_session_and_refuses_silent_reset(self):
        self.run_command(apply=True)
        with patch("lichca.demo_auth.require_demo_database"):
            self.assertTrue(self.client.login(username=self.admin.username, password=self.admin.username))
            User.objects.filter(pk=self.admin.pk).update(username="changed-admin")
            self.assertIsNone(DemoBackend().get_user(self.admin.pk))
            self.assertFalse(self.client.login(username="changed-admin", password=self.admin.username))
        with self.assertRaises(CommandError):
            self.run_command(apply=True)

    def test_normal_technical_hash_remains_independent(self):
        secret = "fixture-only-test-credentials-42"
        setup = User.objects.create_superuser("setup-operator", password=secret)
        self.run_command(apply=True)
        with patch("lichca.demo_auth.require_demo_database"):
            self.assertTrue(self.client.login(username=setup.username, password=secret))
            self.assertFalse(self.client.login(username=setup.username, password=setup.username))
        self.assertEqual(User.objects.get(pk=setup.pk).password, setup.password)
