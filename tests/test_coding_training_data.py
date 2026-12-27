import json
import tempfile
import unittest
from pathlib import Path

from core.coding_training_data import CodingTrainingDataset


class CodingTrainingDatasetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "verified.jsonl"
        self.dataset = CodingTrainingDataset(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_records_only_verified_learnable_patch(self):
        result = self.dataset.record_verified_patch(
            problem="Fix greeting",
            target_file="app.py",
            old_text="return 'hello'",
            new_text="return 'hello world'",
            verification={
                "success": True,
                "problem_resolved": True,
                "learnable": True,
            },
            evidence_summary="Compilation and project tests passed.",
        )
        self.assertTrue(result["recorded"])
        self.assertEqual(self.dataset.count(), 1)
        record = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(record["target_patch"], "return 'hello world'")
        self.assertTrue(record["verification"]["problem_resolved"])

    def test_rejects_unverified_example(self):
        result = self.dataset.record_verified_patch(
            problem="Fix greeting", target_file="app.py",
            old_text="x", new_text="y",
            verification={"success": True, "problem_resolved": False, "learnable": False},
        )
        self.assertFalse(result["recorded"])
        self.assertEqual(self.dataset.count(), 0)

    def test_rejects_possible_secret(self):
        result = self.dataset.record_verified_patch(
            problem="Set API_KEY=abcdefghijk123",
            target_file="app.py", old_text="x", new_text="y",
            verification={"success": True, "problem_resolved": True, "learnable": True},
        )
        self.assertFalse(result["recorded"])
        self.assertEqual(self.dataset.count(), 0)

    def test_rejects_oversized_patch(self):
        result = self.dataset.record_verified_patch(
            problem="Fix", target_file="app.py", old_text="x",
            new_text="y" * 12001,
            verification={"success": True, "problem_resolved": True, "learnable": True},
        )
        self.assertFalse(result["recorded"])
        self.assertEqual(self.dataset.count(), 0)


if __name__ == "__main__":
    unittest.main()
