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

    def test_audit_hashes_text_but_skips_binary_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "dataset"
            root.mkdir()
            (root / "records.csv").write_text(
                "pet_id,description\nsecret-id,private text\n",
                encoding="utf-8",
            )
            (root / "metadata.json").write_text('{"source":"official"}', encoding="utf-8")
            (root / "pet.jpg").write_bytes(b"fake-image-bytes")

            report = audit_dataset(root)
            self.assertEqual(report["file_count"], 3)
            by_name = {item["relative_path"]: item for item in report["files"]}
            self.assertEqual(len(by_name["records.csv"]["sha256"]), 64)
            self.assertIsNone(by_name["pet.jpg"]["sha256"])
            self.assertEqual(
                by_name["pet.jpg"]["hash_status"], "skipped_binary_by_default"
            )
            self.assertNotIn("secret-id", json.dumps(report))
            self.assertNotIn("private text", json.dumps(report))
            self.assertFalse(report["safety"]["network_access"])
            self.assertFalse(report["safety"]["source_files_modified"])
            self.assertFalse(report["safety"]["binary_hashing_enabled"])

    def test_missing_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing"
            with self.assertRaises(NotADirectoryError):
                audit_dataset(missing)


if __name__ == "__main__":
    unittest.main()
