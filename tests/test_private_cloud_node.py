import unittest

from core.private_cloud_node import PrivateCloudNodeManager


def sample_inventory():
    return {
        "host": {
            "operating_system": "TestOS",
            "architecture": "test64",
            "cpu_count": 4,
        },
        "memory_bytes": {"total": 8000, "available": 4000},
        "storage": {"free_bytes": 12000},
    }


class TestPrivateCloudNodeManager(unittest.TestCase):

    def setUp(self):
        self.manager = PrivateCloudNodeManager(sample_inventory)

    def test_registers_local_node_from_inventory(self):
        node = self.manager.register_local_node()
        self.assertEqual(node["name"], "xyfuss-local")
        self.assertEqual(node["scope"], "local")
        self.assertEqual(node["status"], "online")
        self.assertEqual(node["cpu_count"], 4)
        self.assertEqual(node["memory_available_bytes"], 4000)
        self.assertEqual(node["workload_execution"], "disabled")

    def test_registering_same_local_name_updates_same_node(self):
        first = self.manager.register_local_node("phone")
        second = self.manager.register_local_node("phone")
        self.assertEqual(first["node_id"], second["node_id"])
        self.assertEqual(len(self.manager.list_nodes()), 1)

    def test_rejects_blank_node_name(self):
        with self.assertRaises(ValueError):
            self.manager.register_local_node("  ")

    def test_rejects_invalid_inventory(self):
        manager = PrivateCloudNodeManager(lambda: {"unexpected": True})
        with self.assertRaises(ValueError):
            manager.register_local_node()

    def test_status_does_not_claim_remote_or_execution_support(self):
        self.manager.register_local_node()
        status = self.manager.status()
        self.assertEqual(status["registered_nodes"], 1)
        self.assertEqual(status["remote_enrollment"], "not_available")
        self.assertEqual(status["workload_execution"], "disabled")


if __name__ == "__main__":
    unittest.main()
