import tempfile
import unittest
from pathlib import Path

from core.capability_registry import CapabilityRegistry
from core.client_discovery_service import ClientDiscoveryService
from core.work_service_registry import WorkServiceRegistry


class ClientDiscoveryServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.services = WorkServiceRegistry(str(root / "services.json"))
        self.capabilities = CapabilityRegistry(str(root / "capabilities.json"))
        self.services.register(
            name="data_quality",
            category="data",
            description="Profile, clean, validate and analyze datasets.",
            capability="data_intelligence",
            executor="private_internal_executor",
            deliverables=["validated dataset"],
            matching_skills=["data analysis"],
        )
        self.capabilities.register(
            name="education_support",
            category="education",
            description="Explain learning topics and study planning.",
            capabilities=["learning", "study support"],
        )
        self.discovery = ClientDiscoveryService(self.services, self.capabilities)

    def tearDown(self):
        self.temp.cleanup()

    def test_search_returns_relevant_public_fields_only(self):
        result = self.discovery.search("analyze datasets")
        self.assertEqual(1, result["result_count"])
        item = result["results"][0]
        self.assertEqual("Data Quality", item["name"])
        self.assertNotIn("executor", item)
        self.assertNotIn("matching_skills", item)
        self.assertNotIn("metadata", item)

    def test_category_filter_and_categories(self):
        result = self.discovery.search("learning study", category="education")
        self.assertEqual("education", result["results"][0]["category"])
        self.assertIn("data", result["catalogue_categories"])

    def test_invalid_or_empty_query_is_rejected(self):
        with self.assertRaises(ValueError):
            self.discovery.search(" ")
        with self.assertRaises(ValueError):
            self.discovery.search("x" * 241)

    def test_unavailable_catalogue_entries_are_not_discoverable(self):
        self.services.services["data_quality"]["status"] = "disabled"
        result = self.discovery.search("analyze datasets")
        self.assertEqual([], result["results"])


if __name__ == "__main__":
    unittest.main()
