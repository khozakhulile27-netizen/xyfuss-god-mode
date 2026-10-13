import json
import tempfile
import unittest
from pathlib import Path

from core.configuration import XyfussConfiguration


class ConfigurationSearchDefaultsTests(unittest.TestCase):
    def test_fresh_configuration_disables_unverified_searxng(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "configuration.json"
            config = XyfussConfiguration(file_path=str(config_path))

            self.assertFalse(config.get("searxng_enabled"))

    def test_explicit_saved_searxng_setting_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "configuration.json"
            config_path.write_text(
                json.dumps({
                    "version": XyfussConfiguration.CONFIG_VERSION,
                    "settings": {
                        "environment": "mobile",
                        "searxng_enabled": True,
                        "freelancer_enabled": False,
                    },
                }),
                encoding="utf-8",
            )

            config = XyfussConfiguration(file_path=str(config_path))

            self.assertTrue(config.loaded_from_file)
            self.assertTrue(config.get("searxng_enabled"))
