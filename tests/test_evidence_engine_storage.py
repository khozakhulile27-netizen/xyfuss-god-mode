import json
import tempfile
import unittest
from pathlib import Path

from core.evidence_engine import (
    ConfidenceLevel,
    EvidenceEngine,
    EvidenceType,
    VerificationStatus,
)


class EvidenceEngineStorageSafetyTests(unittest.TestCase):

    def test_invalid_json_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.json"
            original = "{damaged evidence history"

            path.write_text(original, encoding="utf-8")

            engine = EvidenceEngine(file_path=str(path))

            with self.assertRaises(RuntimeError):
                engine.save()

            self.assertEqual(
                path.read_text(encoding="utf-8"),
                original,
            )

    def test_wrong_json_root_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.json"
            original = json.dumps(
                {"previous_history": "preserve me"}
            )

            path.write_text(original, encoding="utf-8")

            engine = EvidenceEngine(file_path=str(path))

            with self.assertRaises(RuntimeError):
                engine.save()

            self.assertEqual(
                path.read_text(encoding="utf-8"),
                original,
            )

    def test_valid_records_are_saved_with_enum_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.json"
            original = [
                {
                    "title": "Previous evidence",
                    "description": "Verified test record",
                    "evidence_type": "fact",
                    "confidence": "high",
                    "verification": "verified",
                    "source": "storage test",
                    "tags": ["test"],
                    "created": "2026-01-01T12:00:00",
                }
            ]

            path.write_text(
                json.dumps(original),
                encoding="utf-8",
            )

            engine = EvidenceEngine(file_path=str(path))
            engine.records[0]["evidence_type"] = EvidenceType.FACT
            engine.records[0]["confidence"] = ConfidenceLevel.HIGH
            engine.records[0]["verification"] = (
                VerificationStatus.VERIFIED
            )

            engine.save()

            saved = json.loads(
                path.read_text(encoding="utf-8")
            )

            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0]["title"], "Previous evidence")
            self.assertEqual(saved[0]["evidence_type"], "fact")
            self.assertEqual(saved[0]["confidence"], "high")
            self.assertEqual(saved[0]["verification"], "verified")


if __name__ == "__main__":
    unittest.main()
