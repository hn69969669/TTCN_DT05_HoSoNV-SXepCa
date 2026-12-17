"""Regression checks for misleading or damaged cross-machine evidence."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import kiem_tra_may as evidence


class EvidenceTests(unittest.TestCase):
    def test_zero_or_skipped_tests_do_not_prove_a_successful_suite(self):
        for output in ("Ran 0 tests in 0s\nOK\n", "Ran 192 tests in 1s\nOK (skipped=192)\n"):
            self.assertFalse(evidence.assess("django_tests", 0, output))
        self.assertTrue(evidence.assess("django_tests", 0, "Ran 192 tests in 185s\nOK\n"))

    def test_exit_failure_or_partial_import_cannot_be_marked_passed(self):
        output = "PASS check\n" * 7 + "Removed disposable database test_DT05_example.\n"
        self.assertTrue(evidence.assess("sql_import", 0, output))
        self.assertFalse(evidence.assess("sql_import", 1, output))
        self.assertFalse(evidence.assess("sql_import", 0, "PASS check\n"))

    def test_retired_sql_guard_requires_explicit_result(self):
        marker = "PASS: historical SQL installer refuses execution without touching a database."
        self.assertTrue(evidence.assess("retired_sql_guard", 0, marker))
        self.assertFalse(evidence.assess("retired_sql_guard", 1, marker))
        self.assertFalse(evidence.assess("retired_sql_guard", 0, "PASS unrelated"))
        self.assertFalse(evidence.assess("retired_sql_guard", 0, "not " + marker))

    def test_pending_or_missing_merge_migration_blocks_readiness(self):
        self.assertFalse(evidence.assess("migrations", 0, "[X] 0001_initial\n"))
        self.assertFalse(evidence.assess("migrations", 0, "[X] 0006_merge_assignment_codes\n[ ] 0007_future\n"))
        self.assertTrue(evidence.assess("migrations", 0, "[X] 0006_merge_assignment_codes\n"))

    def test_secrets_are_removed_and_line_endings_compare_across_checkouts(self):
        self.assertEqual(evidence.redact("key=private-key; pwd=private-pwd", ["private-key", "private-pwd"]),
                         "key=[REDACTED]; pwd=[REDACTED]")
        self.assertEqual(evidence.digest(b"a\r\nb\r\n"), evidence.digest(b"a\nb\n"))

    def make_manifest(self, root):
        folder = root / "hiep" / "bang_chung" / "example"
        folder.mkdir(parents=True)
        output = "[X] 0006_merge_assignment_codes\n"
        (folder / "check.txt").write_text(output, encoding="utf-8")
        report = {"schema_version": 1, "machine": "hiep", "source_commit": "a" * 40,
                  "level": "moi-truong", "runtime_changes": "", "source_files": {},
                  "source_fingerprint": "fingerprint", "source_unchanged_during_run": True,
                  "all_requested_checks_passed": True,
                  "checks": [{"id": name, "status": "DAT", "returncode": 0,
                              "log": "check.txt", "sha256": evidence.digest(output.encode())}
                             for name in evidence.BASE_CHECKS]}
        manifest = folder / "ket_qua.json"
        manifest.write_text(json.dumps(report), encoding="utf-8")
        return folder, manifest, report

    def test_modified_log_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder, manifest, _ = self.make_manifest(root)
            (folder / "check.txt").write_text("changed", encoding="utf-8")
            with patch.object(evidence, "SHARED", root), patch.object(evidence, "git", return_value="commit"):
                with self.assertRaisesRegex(ValueError, "log mismatch"):
                    evidence.verify(manifest)

    def test_evidence_cannot_read_logs_outside_its_run_folder(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, manifest, report = self.make_manifest(root)
            report["checks"][0]["log"] = "../other-machine.txt"
            manifest.write_text(json.dumps(report), encoding="utf-8")
            with patch.object(evidence, "SHARED", root), patch.object(evidence, "git", return_value="commit"):
                with self.assertRaisesRegex(ValueError, "log mismatch"):
                    evidence.verify(manifest)

    def test_different_runtime_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, manifest, _ = self.make_manifest(root)
            with patch.object(evidence, "SHARED", root), patch.object(evidence, "git", return_value="commit"), \
                    patch.object(evidence, "source_snapshot", return_value=({}, "changed")):
                with self.assertRaisesRegex(ValueError, "Runtime source differs"):
                    evidence.verify(manifest)


if __name__ == "__main__":
    unittest.main()
