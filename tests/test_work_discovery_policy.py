import unittest

from core.work_discovery_policy import WorkDiscoveryPolicy


class FakeWorkServiceRegistry:
    def __init__(self, services):
        self.services = services

    def list(self):
        return list(self.services)


class TestWorkDiscoveryPolicy(unittest.TestCase):

    def test_selects_queries_from_available_production_services(self):
        registry = FakeWorkServiceRegistry(
            [
                {
                    "name": "coding_work",
                    "status": "available",
                },
                {
                    "name": "data_quality",
                    "status": "available",
                },
            ]
        )

        policy = WorkDiscoveryPolicy(registry)

        result = policy.select_query()

        self.assertEqual(result["status"], "selected")
        self.assertIn("Python", result["query"])
        self.assertEqual(result["query_index"], 0)
        self.assertGreater(result["query_count"], 0)

    def test_includes_ai_coding_evaluation_queries_for_coding_service(self):
        registry = FakeWorkServiceRegistry(
            [
                {
                    "name": "coding_work",
                    "status": "available",
                },
            ]
        )

        policy = WorkDiscoveryPolicy(registry)
        queries = policy.available_queries()

        self.assertEqual(len(queries), 5)
        self.assertTrue(any("AI coding task creation" in query for query in queries))
        self.assertTrue(any("grading rubric" in query for query in queries))
        self.assertEqual(
            policy.status()["production_services"],
            ["coding_work"],
        )

    def test_includes_queries_for_available_web_data_extraction_service(self):
        registry = FakeWorkServiceRegistry(
            [
                {
                    "name": "web_data_extraction",
                    "status": "available",
                },
            ]
        )

        policy = WorkDiscoveryPolicy(registry)
        queries = policy.available_queries()

        self.assertEqual(len(queries), 5)
        self.assertTrue(any("web data extraction" in query for query in queries))
        self.assertTrue(any("structured data scraping" in query for query in queries))
        self.assertEqual(
            policy.status()["production_services"],
            ["web_data_extraction"],
        )

    def test_ignores_synthetic_test_services(self):
        registry = FakeWorkServiceRegistry(
            [
                {
                    "name": "test_automatic_work",
                    "status": "available",
                },
                {
                    "name": "policy_test_service",
                    "status": "available",
                },
            ]
        )

        policy = WorkDiscoveryPolicy(registry)

        self.assertEqual(policy.available_queries(), [])

        result = policy.select_query()

        self.assertEqual(result["status"], "hold")
        self.assertIsNone(result["query"])

    def test_ignores_unavailable_production_services(self):
        registry = FakeWorkServiceRegistry(
            [
                {
                    "name": "coding_work",
                    "status": "disabled",
                },
            ]
        )

        policy = WorkDiscoveryPolicy(registry)

        self.assertEqual(policy.available_queries(), [])

    def test_query_selection_is_deterministic(self):
        registry = FakeWorkServiceRegistry(
            [
                {
                    "name": "coding_work",
                    "status": "available",
                },
            ]
        )

        policy = WorkDiscoveryPolicy(registry)

        first = policy.select_query(index=1)
        second = policy.select_query(index=1)

        self.assertEqual(first["query"], second["query"])
        self.assertEqual(first["query_index"], second["query_index"])
        self.assertEqual(first["query_count"], second["query_count"])

    def test_status_reports_only_supported_production_services(self):
        registry = FakeWorkServiceRegistry(
            [
                {
                    "name": "coding_work",
                    "status": "available",
                },
                {
                    "name": "test_automatic_work",
                    "status": "available",
                },
            ]
        )

        policy = WorkDiscoveryPolicy(registry)

        status = policy.status()

        self.assertEqual(
            status["production_services"],
            ["coding_work"],
        )
        self.assertGreater(status["available_queries"], 0)


if __name__ == "__main__":
    unittest.main()
