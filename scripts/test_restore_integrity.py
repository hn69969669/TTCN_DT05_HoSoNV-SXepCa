"""Negative controls for matching SQL attachment references to a private backup."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.restore_integrity import attachment_inventory, json_digest, verify_pair


class RestoreIntegrityTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix="dt05-restore-integrity-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.refs = ["submissions/a.pdf", "submissions/b.pdf"]
        (self.root / "submissions").mkdir()
        for number, item in enumerate(self.refs):
            (self.root / item).write_bytes(f"synthetic {number}".encode("ascii"))
        self.inventory = attachment_inventory(self.root)
        self.checksum = json_digest(self.inventory)

    def verify(self, refs=None, checksum=None, inventory=None):
        return verify_pair(
            self.refs if refs is None else refs, self.root,
            self.inventory if inventory is None else inventory,
            self.checksum if checksum is None else checksum,
        )

    def test_exact_pair_passes(self):
        self.assertEqual(self.verify(), 2)
        self.assertEqual(self.verify(refs=list(reversed(self.refs))), 2)

    def test_only_sql_backup_fails(self):
        for path in self.refs:
            (self.root / path).unlink()
        with self.assertRaisesRegex(RuntimeError, "missing=2 extra=0"):
            self.verify()

    def test_orphan_on_disk_fails(self):
        (self.root / "submissions/old.pdf").write_bytes(b"synthetic orphan")
        with self.assertRaisesRegex(RuntimeError, "missing=0 extra=1"):
            self.verify()

    def test_same_length_replacement_fails(self):
        (self.root / self.refs[0]).write_bytes(b"synthetic X")
        with self.assertRaisesRegex(RuntimeError, "changed=1"):
            self.verify()

    def test_sql_and_file_manifests_must_refer_to_same_names(self):
        with self.assertRaisesRegex(RuntimeError, "different files"):
            self.verify(refs=["submissions/a.pdf", "submissions/wrong.pdf"])

    def test_case_duplicates_and_noncanonical_paths_fail(self):
        with self.assertRaisesRegex(RuntimeError, "duplicate paths"):
            self.verify(refs=["submissions/a.pdf", "submissions/A.pdf"])
        for name in ("../secret.pdf", r"C:\file.pdf", "/rooted", "submissions//a.pdf", "submissions/../a.pdf"):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "Unsafe"):
                self.verify(refs=[name])

    def test_changed_manifest_digest_fails(self):
        with self.assertRaisesRegex(RuntimeError, "manifest checksum differs"):
            self.verify(checksum="0" * 64)