import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from core.change_proposal_manager import ChangeProposalError, ChangeProposalManager


class ChangeProposalManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()
        (self.root / "core").mkdir()
        (self.root / "core" / "sample.py").write_text("VALUE = 1\n", encoding="utf-8")
        self.storage = Path(self.temp.name) / "proposals"
        self.manager = ChangeProposalManager(
            self.root, storage_dir=self.storage,
            current_commit_reader=lambda: "base-123",
        )

    def tearDown(self):
        self.temp.cleanup()

    def prepare(self):
        return self.manager.prepare(
            [{"path": "core/sample.py", "new_content": "VALUE = 2\n"}],
            base_commit="base-123",
            reason="Correct the sample value.",
            evidence=["Repository inspection identified the incorrect value."],
            risks=["Existing callers may depend on the old value."],
            tests=["Run focused unit tests."],
            rollback="Restore the original file from the proposal backup.",
        )

    def _record_path(self, proposal):
        return self.storage / (proposal["proposal_id"] + ".json")

    def test_prepare_stores_diff_without_changing_source(self):
        proposal = self.prepare()
        self.assertEqual("prepared", proposal["status"])
        self.assertIn("-VALUE = 1", proposal["changes"][0]["diff"])
        self.assertEqual("VALUE = 1\n", (self.root / "core/sample.py").read_text())

    def test_apply_requires_explicit_approval(self):
        proposal = self.prepare()
        with self.assertRaises(ChangeProposalError):
            self.manager.apply(proposal["proposal_id"], proposal["proposal_hash"], "base-123", "owner")
        self.assertEqual("VALUE = 1\n", (self.root / "core/sample.py").read_text())

    def test_approval_is_bound_to_hash_and_owner_and_applies(self):
        proposal = self.prepare()
        with self.assertRaises(ChangeProposalError):
            self.manager.approve(proposal["proposal_id"], "wrong-hash", "owner")
        approved = self.manager.approve(proposal["proposal_id"], proposal["proposal_hash"], "owner")
        with self.assertRaises(ChangeProposalError):
            self.manager.apply(proposal["proposal_id"], approved["proposal_hash"], "base-123", "another-owner")
        applied = self.manager.apply(proposal["proposal_id"], approved["proposal_hash"], "base-123", "owner")
        self.assertEqual("applied_locally", applied["status"])
        self.assertEqual("VALUE = 2\n", (self.root / "core/sample.py").read_text())

    def test_stale_commit_and_stale_file_are_rejected(self):
        proposal = self.prepare()
        approved = self.manager.approve(proposal["proposal_id"], proposal["proposal_hash"], "owner")
        with self.assertRaises(ChangeProposalError):
            self.manager.apply(proposal["proposal_id"], approved["proposal_hash"], "new-base", "owner")
        (self.root / "core/sample.py").write_text("VALUE = 9\n")
        with self.assertRaises(ChangeProposalError):
            self.manager.apply(proposal["proposal_id"], approved["proposal_hash"], "base-123", "owner")

    def test_tampered_proposal_is_rejected_before_approval(self):
        proposal = self.prepare()
        path = self._record_path(proposal)
        record = json.loads(path.read_text(encoding="utf-8"))
        record["changes"][0]["new_content"] = "VALUE = 999\n"
        path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ChangeProposalError, "approved hash"):
            self.manager.approve(proposal["proposal_id"], proposal["proposal_hash"], "owner")
        self.assertEqual("VALUE = 1\n", (self.root / "core/sample.py").read_text())

    def test_tampered_proposal_is_rejected_after_approval_before_apply(self):
        proposal = self.prepare()
        approved = self.manager.approve(proposal["proposal_id"], proposal["proposal_hash"], "owner")
        path = self._record_path(proposal)
        record = json.loads(path.read_text(encoding="utf-8"))
        record["changes"][0]["new_content"] = "VALUE = 999\n"
        path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ChangeProposalError, "approved hash"):
            self.manager.apply(proposal["proposal_id"], approved["proposal_hash"], "base-123", "owner")
        self.assertEqual("VALUE = 1\n", (self.root / "core/sample.py").read_text())

    def test_rewritten_hash_cannot_hide_a_mismatched_diff(self):
        proposal = self.prepare()
        path = self._record_path(proposal)
        record = json.loads(path.read_text(encoding="utf-8"))
        record["changes"][0]["new_content"] = "VALUE = 999\n"
        record["changes"][0]["after_sha256"] = self.manager._sha(record["changes"][0]["new_content"])
        record["content_hash"] = self.manager._proposal_content_digest(record)
        record["proposal_hash"] = self.manager._proposal_digest(record)
        path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ChangeProposalError, "diff does not match"):
            self.manager.approve(proposal["proposal_id"], record["proposal_hash"], "owner")
        self.assertEqual("VALUE = 1\n", (self.root / "core/sample.py").read_text())

    def test_apply_requires_a_nonempty_authenticated_owner_identity(self):
        proposal = self.prepare()
        approved = self.manager.approve(proposal["proposal_id"], proposal["proposal_hash"], "owner")
        with self.assertRaisesRegex(ChangeProposalError, "Authenticated owner identity"):
            self.manager.apply(proposal["proposal_id"], approved["proposal_hash"], "base-123", None)
        self.assertEqual("VALUE = 1\n", (self.root / "core/sample.py").read_text())

    def test_tampered_approval_lifecycle_is_rejected(self):
        proposal = self.prepare()
        path = self._record_path(proposal)
        record = json.loads(path.read_text(encoding="utf-8"))
        record["status"] = "approved"
        record["approved_by"] = "owner"
        record["approval_hash"] = self.manager._sha(proposal["proposal_hash"] + "|owner")
        path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ChangeProposalError, "approved hash"):
            self.manager.apply(proposal["proposal_id"], proposal["proposal_hash"], "base-123", "owner")
        self.assertEqual("VALUE = 1\n", (self.root / "core/sample.py").read_text())

    def test_storage_symlink_is_rejected(self):
        target = Path(self.temp.name) / "outside"
        target.mkdir()
        link = Path(self.temp.name) / "proposal-link"
        try:
            link.symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable on this platform.")
        with self.assertRaisesRegex(ChangeProposalError, "symbolic links"):
            ChangeProposalManager(self.root, storage_dir=link)

    def test_proposal_and_backup_storage_are_private_on_posix(self):
        if os.name != "posix":
            self.skipTest("POSIX file permissions are not available")
        proposal = self.prepare()
        proposal_path = self._record_path(proposal)
        self.assertEqual(stat.S_IMODE(self.storage.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(proposal_path.stat().st_mode), 0o600)

        approved = self.manager.approve(
            proposal["proposal_id"], proposal["proposal_hash"], "owner"
        )
        self.manager.apply(
            proposal["proposal_id"], approved["proposal_hash"], "base-123", "owner"
        )
        backup_dir = self.storage / "backups" / proposal["proposal_id"]
        backup_files = list(backup_dir.glob("*.bak"))
        self.assertEqual(len(backup_files), 1)
        self.assertEqual(stat.S_IMODE((self.storage / "backups").stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(backup_dir.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(backup_files[0].stat().st_mode), 0o600)

    def test_apply_preserves_original_source_permissions(self):
        if os.name != "posix":
            self.skipTest("POSIX file permissions are not available")
        target = self.root / "core" / "sample.py"
        target.chmod(0o750)
        proposal = self.prepare()
        approved = self.manager.approve(
            proposal["proposal_id"], proposal["proposal_hash"], "owner"
        )
        self.manager.apply(
            proposal["proposal_id"], approved["proposal_hash"], "base-123", "owner"
        )
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o750)

    def test_path_traversal_and_secret_content_are_rejected(self):
        with self.assertRaises(ChangeProposalError):
            self.manager.prepare([{"path": "../outside.py", "new_content": "x"}], "base", "reason")
        with self.assertRaises(ChangeProposalError):
            self.manager.prepare([{"path": "core/sample.py", "new_content": "-----BEGIN PRIVATE KEY-----"}], "base", "reason")


if __name__ == "__main__":
    unittest.main()
