import tempfile
import unittest
from pathlib import Path

from core.gallery_discovery import GalleryDiscovery


class TestGalleryDiscovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_discovers_supported_images(self):
        camera = self.root / "DCIM" / "Camera"
        camera.mkdir(parents=True)
        (camera / "photo.jpg").write_bytes(b"image")
        (camera / "photo.PNG").write_bytes(b"image")
        (camera / "notes.txt").write_text("not an image")

        result = GalleryDiscovery(self.root).discover()

        self.assertTrue(result["available"])
        self.assertEqual(len(result["images"]), 2)
        self.assertEqual(result["mode"], "READ_ONLY")

    def test_skips_hidden_directories_and_files(self):
        hidden = self.root / "Pictures" / ".hidden"
        hidden.mkdir(parents=True)
        (hidden / "secret.jpg").write_bytes(b"image")
        (self.root / "Pictures" / ".hidden.jpg").write_bytes(b"image")

        result = GalleryDiscovery(self.root).discover()

        self.assertEqual(result["images"], [])

    def test_respects_result_limit(self):
        camera = self.root / "DCIM"
        camera.mkdir()
        for name in ("one.jpg", "two.jpg", "three.jpg"):
            (camera / name).write_bytes(b"image")

        result = GalleryDiscovery(self.root, max_results=2).discover()

        self.assertEqual(len(result["images"]), 2)
        self.assertTrue(result["truncated"])

    def test_missing_storage_is_unavailable(self):
        missing = self.root / "missing"

        result = GalleryDiscovery(missing).discover()

        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "UNAVAILABLE")

    def test_discovery_does_not_modify_images(self):
        camera = self.root / "DCIM"
        camera.mkdir()
        photo = camera / "original.jpg"
        photo.write_bytes(b"unchanged")
        before = photo.read_bytes()

        GalleryDiscovery(self.root).discover()

        self.assertEqual(photo.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
