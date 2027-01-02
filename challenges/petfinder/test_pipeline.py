import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from challenges.petfinder.pipeline import (
    ingest_competition_zip,
    manifest_for_directory,
    profile_csv,
    train_pawpularity_csv,
    train_official_csv,
    write_manifest,
)


class PetFinderPipelineTests(unittest.TestCase):
    def test_manifest_rejects_an_empty_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                manifest_for_directory(Path(directory))

    def test_profiles_csv_without_making_up_an_official_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "official-looking.csv"
            csv_path.write_text(
                "campaign_id,amount,missing_note\n"
                "C1,100,available\n"
                "C2,250,\n",
                encoding="utf-8",
            )

            profile = profile_csv(csv_path)
            self.assertEqual(profile["rows"], 2)
            self.assertEqual(profile["columns"], 3)
            self.assertIn("missing_fraction", profile)

    def test_writes_manifest_from_real_supplied_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "table.csv").write_text("id,outcome\n1,yes\n", encoding="utf-8")
            output = root / "dataset_manifest.json"
            report = write_manifest(root, output, provenance="test-synthetic")
            self.assertTrue(output.is_file())
            self.assertEqual(report["provenance"], "test-synthetic")
            self.assertEqual(len(report["files"]), 1)
            loaded = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(loaded["source"], "test-synthetic")
            self.assertTrue(loaded["synthetic_data_used"])

    def test_training_pipeline_returns_baseline_and_model_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "test_only.csv"
            csv_path.write_text(
                "campaign_id,goal,urgent,outcome\n"
                "C1,100,yes,1\nC2,200,no,0\nC3,300,yes,1\n"
                "C4,400,no,0\nC5,500,yes,1\nC6,600,no,0\n"
                "C7,700,yes,1\nC8,800,no,0\n",
                encoding="utf-8",
            )
            report = train_official_csv(
                csv_path,
                "outcome",
                provenance="test-synthetic",
            )
            self.assertIn("baseline", report)
            self.assertIn("random_forest", report)
            self.assertIn("accuracy", report["random_forest"])

    def test_ingests_zip_and_leaves_official_evaluation_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "competition.zip"
            with ZipFile(archive, "w") as zipped:
                zipped.writestr(
                    "starter/train.csv",
                    "record_id,description\n1,example\n2,\n",
                )
                zipped.writestr("starter/data_dictionary.txt", "columns described here")
            output = root / "extracted"

            report = ingest_competition_zip(archive, output)

            self.assertTrue((output / "starter" / "train.csv").is_file())
            self.assertTrue((output / "dataset_manifest.json").is_file())
            self.assertEqual(len(report["csv_profiles"]), 1)
            self.assertTrue(report["data_dictionary_found_by_name"])
            self.assertEqual(report["synthetic_data_used"], None)
            self.assertEqual(
                report["official_model_evaluation"],
                "pending-official-data-and-data-dictionary-review",
            )

    def test_ingestion_rejects_path_traversal_and_preserves_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "malicious.zip"
            with ZipFile(archive, "w") as zipped:
                zipped.writestr("../outside.csv", "id\n1\n")
            output = root / "extracted"

            with self.assertRaisesRegex(ValueError, "Unsafe ZIP member path"):
                ingest_competition_zip(archive, output)

            self.assertFalse(output.exists())
            self.assertFalse((root.parent / "outside.csv").exists())

    def test_ingestion_supports_large_archives_without_extracting_image_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "large-shape.zip"
            with ZipFile(archive, "w") as zipped:
                zipped.writestr(
                    "petfinder-pawpularity-score/train.csv",
                    "Id,Feature,Pawpularity\n"
                    "a,0,12\nb,1,25\nc,0,30\nd,1,40\ne,0,50\nf,1,60\n",
                )
                zipped.writestr("petfinder-pawpularity/train/abc.jpg", b"fixture image")
            output = root / "extracted"
            report = ingest_competition_zip(archive, output)
            self.assertTrue(
                (output / "petfinder-pawpularity-score" / "train.csv").is_file()
            )
            self.assertFalse(
                (output / "petfinder-pawpularity" / "train" / "abc.jpg").exists()
            )
            self.assertEqual(report["skipped_files"]["count"], 1)

    def test_pawpularity_pipeline_compares_baseline_and_reports_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "train.csv"
            csv_path.write_text(
                "Id,Focus,Group,Pawpularity\n"
                "p1,0,1,10\np2,1,0,20\np3,0,0,30\np4,1,1,40\n"
                "p5,0,1,50\np6,1,0,60\np7,0,0,70\np8,1,1,80\n"
                "p9,0,1,90\np10,1,0,100\n",
                encoding="utf-8",
            )
            report = train_pawpularity_csv(
                csv_path,
                random_state=11,
                provenance="test-synthetic",
            )
            self.assertEqual(report["dataset"], "PetFinder Pawpularity Score")
            self.assertFalse(report["official_ai_fur_good_data"])
            self.assertEqual(report["excluded_identifier_columns"], ["Id"])
            self.assertIn("rmse", report["baseline_mean_train_target"])
            self.assertIn("mae", report["random_forest"])
            self.assertTrue(report["error_analysis"]["largest_absolute_errors"])
            self.assertEqual(report["evaluation_status"], "test-fixture-only")

    def test_pawpularity_pipeline_rejects_missing_target(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "wrong.csv"
            csv_path.write_text("Id,Score\np1,10\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Pawpularity"):
                train_pawpularity_csv(csv_path, provenance="test-synthetic")

    def test_ingestion_requires_a_csv_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "docs-only.zip"
            with ZipFile(archive, "w") as zipped:
                zipped.writestr("README.txt", "Instructions")

            with self.assertRaisesRegex(ValueError, "at least one CSV"):
                ingest_competition_zip(archive, root / "extracted")
