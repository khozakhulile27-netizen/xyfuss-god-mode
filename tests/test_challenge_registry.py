import tempfile
import unittest
from pathlib import Path

from core.challenge_registry import ChallengeRegistry


class ChallengeRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.registry = ChallengeRegistry(
            Path(self.temp_dir.name) / "challenges.sqlite3"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_and_retrieve_challenge(self):
        created = self.registry.create(
            "Open Agentic Web Hackathon",
            source_url="https://example.org/challenge",
            status="joined",
        )
        loaded = self.registry.get(created["challenge_id"])
        self.assertEqual(loaded["title"], "Open Agentic Web Hackathon")
        self.assertEqual(loaded["status"], "joined")
        self.assertEqual(loaded["requirements"], [])

    def test_challenge_survives_registry_restart(self):
        created = self.registry.create("Novartis Code Competition")
        second_registry = ChallengeRegistry(self.registry.database_path)
        self.assertEqual(
            second_registry.get(created["challenge_id"])["title"],
            "Novartis Code Competition",
        )

    def test_update_status_and_review_material(self):
        created = self.registry.create("Example Challenge")
        updated = self.registry.update(
            created["challenge_id"],
            status="ready_for_owner_review",
            requirements=["Submit a working demo"],
            deliverables=["demo URL", "technical report"],
            evidence=["test report"],
        )
        self.assertEqual(updated["status"], "ready_for_owner_review")
        self.assertEqual(updated["requirements"], ["Submit a working demo"])
        self.assertEqual(updated["deliverables"], ["demo URL", "technical report"])
        self.assertEqual(updated["evidence"], ["test report"])

    def test_invalid_status_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.create("Bad status", status="auto_submitted")

    def test_unknown_fields_are_rejected(self):
        created = self.registry.create("Example Challenge")
        with self.assertRaises(ValueError):
            self.registry.update(created["challenge_id"], owner_approved=True)

    def test_missing_challenge_is_reported(self):
        with self.assertRaises(KeyError):
            self.registry.get("ch_missing")


if __name__ == "__main__":
    unittest.main()
