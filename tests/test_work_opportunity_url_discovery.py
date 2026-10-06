import unittest

from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery


class TestWorkOpportunityURLDiscovery(unittest.TestCase):

    def test_search_result_description_provenance_is_preserved(self):
        discovery = WorkOpportunityURLDiscovery()

        result = discovery.normalize_result(
            {
                "url": "https://example.com/python-data-job",
                "title": "Python Data Quality Contract",
                "description": "Search engine snippet for this opportunity.",
                "source": "searxng",
                "source_type": "search_engine",
            }
        )

        self.assertEqual(
            result["description"],
            "Search engine snippet for this opportunity.",
        )
        self.assertEqual(
            result["metadata"]["description_provenance"],
            "search_result",
        )


if __name__ == "__main__":
    unittest.main()
