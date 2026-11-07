import tempfile
import unittest
from pathlib import Path

from core.private_cloud import XyfussPrivateCloud


class TestXyfussPrivateCloud(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cloud = XyfussPrivateCloud(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_status_identifies_local_only_provider(self):
        status = self.cloud.status()
        self.assertEqual(status["name"], "XyfussPrivateCloud")
        self.assertEqual(status["mode"], "local_only")
        self.assertEqual(status["provider"], "self-hosted-local")
        self.assertEqual(status["network"], "not-configured")
        self.assertIn("local_host_inventory", status["capabilities"])

    def test_host_inventory_reports_local_resources(self):
        inventory = self.cloud.inspect_host()
        self.assertEqual(inventory["provider"], "self-hosted-local")
        self.assertGreaterEqual(inventory["storage"]["total_bytes"], 0)
        self.assertGreaterEqual(inventory["storage"]["free_bytes"], 0)
        self.assertGreaterEqual(inventory["host"]["cpu_count"], 1)
        self.assertFalse(
            inventory["network"]["external_connections_attempted"]
        )

    def test_health_check_is_read_only_and_structured(self):
        result = self.cloud.health_check()
        self.assertIn(result["overall"], {"healthy", "warning"})
        self.assertEqual(result["mode"], "local_only")
        names = {item["name"] for item in result["checks"]}
        self.assertIn("control_plane", names)
        self.assertIn("storage_visibility", names)
        self.assertIn("network", names)

    def test_missing_remote_features_are_not_claimed_as_available(self):
        status = self.cloud.status()
        self.assertIn("remote_node_provisioning", status["not_yet_available"])
        self.assertIn("distributed_compute", status["not_yet_available"])


if __name__ == "__main__":
    unittest.main()
