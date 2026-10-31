import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from core.lifestory_photo_import_service import LifeStoryPhotoImportService


class TestLifeStoryPhotoImportService(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.shared = self.root / "shared"
        self.dcim = self.shared / "DCIM"
        self.pictures = self.shared / "Pictures"
        self.dcim.mkdir(parents=True)
        self.pictures.mkdir()

        self.project = self.root / "lifestory"
        (self.project / "core").mkdir(parents=True)
        (self.project / "core" / "asset_manager.py").write_text(
            "# test placeholder", encoding="utf-8"
        )

        self.photo = self.dcim / "selected.jpg"
        self.photo.write_bytes(b"test-photo")

        self.manifest = self.root / "selection.json"
        self.service = LifeStoryPhotoImportService(
            project_path=self.project,
            shared_storage=self.shared,
        )

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, paths):
        self.manifest.write_text(json.dumps({
            "version": 1,
            "mode": "SELECTION_ONLY",
            "originals_modified": False,
            "images": [{"path": str(path)} for path in paths],
        }), encoding="utf-8")

    def test_confirmation_is_required(self):
        with patch("core.lifestory_photo_import_service.subprocess.run") as run:
            result = self.service.import_selected_photos(
                self.manifest, confirmed=False
            )
        self.assertFalse(result["ok"])
        run.assert_not_called()

    def test_valid_selection_is_passed_to_lifestory(self):
        self.write_manifest([self.photo])
        completed = Mock(
            returncode=0,
            stdout=json.dumps({"ok": True, "result": {
                "mode": "COPY_ONLY",
                "imported": ["assets/images/selected.jpg"],
                "skipped": [],
            }}),
            stderr="",
        )

        with patch(
            "core.lifestory_photo_import_service.subprocess.run",
            return_value=completed,
        ) as run:
            result = self.service.import_selected_photos(
                self.manifest, confirmed=True
            )

        self.assertTrue(result["ok"])
        self.assertFalse(result["originals_modified"])
        self.assertEqual(
            result["integration"], "xyfuss_lifestory_photo_import"
        )
        request = json.loads(run.call_args.kwargs["input"])
        self.assertEqual(request["paths"], [str(self.photo.resolve())])
        self.assertEqual(self.photo.read_bytes(), b"test-photo")

    def test_photo_outside_allowed_folders_is_rejected(self):
        outside = self.root / "outside.jpg"
        outside.write_bytes(b"outside")
        self.write_manifest([outside])

        with patch("core.lifestory_photo_import_service.subprocess.run") as run:
            result = self.service.import_selected_photos(
                self.manifest, confirmed=True
            )

        self.assertFalse(result["ok"])
        run.assert_not_called()

    def test_unsupported_file_is_rejected(self):
        unsupported = self.dcim / "notes.txt"
        unsupported.write_text("not a photo", encoding="utf-8")
        self.write_manifest([unsupported])

        with patch("core.lifestory_photo_import_service.subprocess.run") as run:
            result = self.service.import_selected_photos(
                self.manifest, confirmed=True
            )

        self.assertFalse(result["ok"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
