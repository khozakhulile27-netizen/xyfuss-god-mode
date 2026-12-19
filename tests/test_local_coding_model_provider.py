import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.local_coding_model_provider import LocalXyfussCodingModelProvider


class LocalXyfussCodingModelProviderTests(unittest.TestCase):
    def test_provider_is_not_configured_without_local_checkpoint(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(LocalXyfussCodingModelProvider.from_environment())

    def test_provider_uses_configured_local_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"XYFUSS_CODING_MODEL_PATH": directory}, clear=True):
                provider = LocalXyfussCodingModelProvider.from_environment()
            self.assertIsNotNone(provider)
            self.assertEqual(provider.model_path, Path(directory).resolve())
            self.assertFalse(provider.status()["loaded"])
            self.assertFalse(provider.status()["network_downloads"])

    def test_missing_checkpoint_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "not-a-model"
            with self.assertRaises(ValueError):
                LocalXyfussCodingModelProvider(missing)


if __name__ == "__main__":
    unittest.main()
