import csv
import json
import tempfile
import unittest
from pathlib import Path

from challenges.petfinder.tools.dataset_audit import audit_dataset, profile_csv


class PetFinderDatasetAuditTests(unittest.TestCase):
    def test_csv_profile_counts_rows_missing_and_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "starter.csv"
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=["pet_id", "age"])
                writer.writeheader()
                writer.writerow({"pet_id": "a", "age": "2"})
                writer.writerow({"pet_id": "b", "age": ""})
                writer.writerow({"pet_id": "b", "age": ""})

            report = profile_csv(path)
            self.assertEqual(report["rows"], 3)
            self.assertEqual(report["missing_by_column"]["age"], 2)
            self.assertEqual(report["duplicate_rows"], 1)
            self.assertEqual(report["headers"], ["pet_id", "age"])

    def test_audit_records_hash_and_does_not_emit_row_values(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "dataset"
            root.mkdir()
            (root / "records.csv").write_text(
                "pet_id,description\nsecret-id,private text\n",
                encoding="utf-8",
            )
            (root / "metadata.json").write_text('{"source":"official"}', encoding="utf-8")

            report = audit_dataset(root)
            self.assertEqual(report["file_count"], 2)
            self.assertEqual(len(report["files"][0]["sha256"]), 64)
            self.assertNotIn("secret-id", json.dumps(report))
            self.assertNotIn("private text", json.dumps(report))
            self.assertFalse(report["safety"]["network_access"])
            self.assertFalse(report["safety"]["source_files_modified"])

    def test_missing_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing"
            with self.assertRaises(NotADirectoryError):
                audit_dataset(missing)


if __name__ == "__main__":
    unittest.main()
