import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.audit_log import AuditLog


class AuditLogStorageSafetyTests(unittest.TestCase):

    def test_invalid_json_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit_log.json"
            original = "{damaged audit history"

            path.write_text(original, encoding="utf-8")

            audit = AuditLog(file_path=str(path))

            with self.assertRaises((OSError, RuntimeError, ValueError)):
                audit.record("new_event")

            self.assertEqual(
                path.read_text(encoding="utf-8"),
                original,
            )

    def test_wrong_json_root_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit_log.json"
            original = json.dumps({"previous_history": "preserve me"})

            path.write_text(original, encoding="utf-8")

            audit = AuditLog(file_path=str(path))

            with self.assertRaises((OSError, RuntimeError, ValueError)):
                audit.record("new_event")

            self.assertEqual(
                path.read_text(encoding="utf-8"),
                original,
            )

    def test_valid_history_is_loaded_and_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit_log.json"
            original = [
                {
                    "time": "2026-01-01T12:00:00",
                    "category": "test",
                    "event": "previous_event",
                    "data": None,
                }
            ]

            path.write_text(
                json.dumps(original),
                encoding="utf-8",
            )

            audit = AuditLog(file_path=str(path))

            self.assertEqual(audit.logs, original)

            audit.record("new_event")

            saved = json.loads(
                path.read_text(encoding="utf-8")
            )

            self.assertEqual(len(saved), 2)
            self.assertEqual(saved[0]["event"], "previous_event")
            self.assertEqual(saved[1]["event"], "new_event")


    def test_failed_clear_preserves_in_memory_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit_log.json"
            original = [
                {
                    "time": "2026-01-01T12:00:00",
                    "category": "test",
                    "event": "previous_event",
                    "data": None,
                }
            ]

            path.write_text(
                json.dumps(original),
                encoding="utf-8",
            )

            audit = AuditLog(file_path=str(path))

            with patch.object(
                audit,
                "save",
                side_effect=OSError("Simulated save failure"),
            ):
                with self.assertRaises(OSError):
                    audit.clear()

            self.assertEqual(audit.logs, original)
            self.assertEqual(
                json.loads(path.read_text(encoding="utf-8")),
                original,
            )


if __name__ == "__main__":
    unittest.main()
