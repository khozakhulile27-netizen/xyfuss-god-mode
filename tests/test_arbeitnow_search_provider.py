import json
import time
import unittest
from unittest.mock import MagicMock, patch

from core.arbeitnow_search_provider import ArbeitnowSearchProvider


class ArbeitnowSearchProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = ArbeitnowSearchProvider()

    def search_with_jobs(self, query, jobs):
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps(
            {"data": jobs}
        ).encode("utf-8")
        response.__enter__.return_value = response
        response.__exit__.return_value = False

        with patch(
            "core.arbeitnow_search_provider.urlopen",
            return_value=response,
        ):
            return self.provider.search(query, max_results=20)

    def test_remote_query_excludes_explicitly_non_remote_jobs(self):
        jobs = [
            {
                "title": "Remote Python Data Cleaner",
                "url": "https://example.com/remote-python-data-cleaner",
                "description": "Python data cleaning and quality work.",
                "tags": ["Python", "Data Cleaning"],
                "remote": True,
            },
            {
                "title": "Python Data Cleaner",
                "url": "https://example.com/office-python-data-cleaner",
                "description": "Python data cleaning and quality work.",
                "tags": ["Python", "Data Cleaning"],
                "remote": False,
            },
        ]

        results = self.search_with_jobs(
            "remote Python data cleaning",
            jobs,
        )

        self.assertEqual(
            [item["url"] for item in results],
            ["https://example.com/remote-python-data-cleaner"],
        )

    def test_unrelated_remote_listing_is_not_returned(self):
        jobs = [
            {
                "title": "Spanish Voice Actor",
                "url": "https://example.com/spanish-voice-actor",
                "description": "Record Spanish voice samples for AI training.",
                "tags": ["Spanish", "Voice Acting"],
                "remote": True,
            },
        ]

        results = self.search_with_jobs(
            "remote Python data cleaning",
            jobs,
        )

        self.assertEqual(results, [])

    def test_data_analyst_query_rejects_unrelated_title(self):
        jobs = [
            {
                "title": "Fullstack Engineer, Investigator Tools",
                "url": "https://example.com/fullstack-engineer",
                "description": (
                    "Our platform unifies data across teams. "
                    "Business analyst tools support financial operations."
                ),
                "tags": ["Engineering"],
                "remote": False,
            },
        ]

        results = self.search_with_jobs("data analyst", jobs)

        self.assertEqual(results, [])

    def test_remote_data_analyst_query_rejects_data_architect_title(self):
        jobs = [
            {
                "title": "Senior Data Architect",
                "url": "https://example.com/data-architect",
                "description": "Experienced analyst for enterprise data systems.",
                "tags": ["Architecture"],
                "remote": True,
            },
        ]

        results = self.search_with_jobs("remote data analyst", jobs)

        self.assertEqual(results, [])

    def test_matching_remote_listing_preserves_source_metadata(self):
        jobs = [
            {
                "title": "Remote Python Data Cleaner",
                "url": "https://example.com/python-data-cleaner",
                "description": "Clean and validate datasets using Python.",
                "tags": ["Python", "Data Cleaning", "Data Quality"],
                "remote": True,
                "company_name": "Example Company",
                "location": "Remote",
            },
        ]

        results = self.search_with_jobs(
            "remote Python data cleaning",
            jobs,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["source"], "Arbeitnow")
        self.assertTrue(results[0]["metadata"]["remote"])
        self.assertEqual(
            results[0]["metadata"]["company"],
            "Example Company",
        )
        self.assertEqual(results[0]["company"], "Example Company")
        self.assertEqual(results[0]["location"], "Remote")
        self.assertTrue(results[0]["remote"])

    def test_empty_query_is_rejected_without_network_request(self):
        with patch(
            "core.arbeitnow_search_provider.urlopen"
        ) as mocked_urlopen:
            with self.assertRaises(ValueError):
                self.provider.search("   ")

        mocked_urlopen.assert_not_called()


    def test_remote_listing_without_country_rules_keeps_geographic_eligibility_unknown(self):
        jobs = [
            {
                "title": "Remote Python Data Cleaner",
                "url": "https://example.com/python-data-cleaner",
                "description": "Clean and validate datasets using Python.",
                "tags": ["Python", "Data Cleaning", "Data Quality"],
                "remote": True,
                "location": "Remote",
            }
        ]

        provider_results = self.search_with_jobs(
            "remote Python data cleaning",
            jobs,
        )

        self.assertEqual(len(provider_results), 1)
        self.assertTrue(provider_results[0]["metadata"]["remote"])
        self.assertEqual(
            provider_results[0]["metadata"]["geographic_eligibility"],
            "unknown",
        )



    def test_description_only_skill_match_is_retained_for_review(self):
        jobs = [
            {
                "title": "Junior Software Developer",
                "url": "https://example.com/junior-developer",
                "description": "Python is one of the technologies used by our team.",
                "tags": ["Software Development"],
                "remote": True,
                "company_name": "Example Company",
                "location": "Remote",
            }
        ]

        results = self.search_with_jobs("Python", jobs)

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["metadata"]["query_match_score"],
            1,
        )
        self.assertTrue(results[0]["metadata"]["review_needed"])


    def test_skill_query_does_not_match_inside_a_longer_word(self):
        jobs = [
            {
                "title": "Junior Software Developer",
                "url": "https://example.com/developer",
                "description": "Our team uses CPython for internal tooling.",
                "tags": ["Software Development"],
                "remote": True,
            },
        ]

        results = self.search_with_jobs("Python", jobs)

        self.assertEqual(results, [])


    def test_relevant_multiword_query_can_match_title_and_description(self):
        jobs = [
            {
                "title": "Junior Data Analyst",
                "url": "https://example.com/junior-data-analyst",
                "description": "Perform data cleaning and prepare datasets for reporting.",
                "tags": ["Data Analysis"],
                "remote": True,
            },
        ]

        results = self.search_with_jobs("junior data cleaning", jobs)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["metadata"]["query_match_score"], 5)
        self.assertTrue(results[0]["metadata"]["review_needed"])



    def test_multiword_skill_match_in_description_is_retained_for_review(self):
        jobs = [
            {
                "title": "Junior Software Developer",
                "url": "https://example.com/python-developer",
                "description": "Python is used for internal development.",
                "tags": ["Software Development"],
                "remote": True,
            },
        ]

        results = self.search_with_jobs("Python developer", jobs)

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["metadata"]["query_match_score"],
            3,
        )
        self.assertTrue(results[0]["metadata"]["review_needed"])

    def test_data_validation_rejects_unrelated_description_mentions(self):
        jobs = [
            {
                "title": "Data Scientist",
                "url": "https://example.com/data-scientist",
                "description": (
                    "This role focuses on measurement and signal processing "
                    "of data. A separate internal compliance team handles "
                    "validation procedures."
                ),
                "tags": ["Measurement", "Signal Processing"],
                "remote": False,
            },
        ]

        results = self.search_with_jobs("data validation", jobs)

        self.assertEqual(results, [])


    def test_network_failure_is_not_retried(self):
        with patch(
            "core.arbeitnow_search_provider.urlopen",
            side_effect=OSError("connection reset"),
        ) as mock_urlopen, patch(
            "core.arbeitnow_search_provider.time.sleep",
        ) as mock_sleep:
            with self.assertRaisesRegex(
                ValueError,
                "Arbeitnow feed request failed: OSError",
            ):
                self.provider.search("Python")

        self.assertEqual(mock_urlopen.call_count, 1)
        mock_sleep.assert_not_called()
        self.assertEqual(self.provider.status()["status"], "failed")

    def test_cached_feed_is_reused_for_multiple_queries(self):
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps({"data": []}).encode("utf-8")
        response.__enter__.return_value = response
        response.__exit__.return_value = False

        with patch(
            "core.arbeitnow_search_provider.urlopen",
            return_value=response,
        ) as mock_urlopen:
            first = self.provider.search("Python")
            second = self.provider.search("data analyst")

        self.assertEqual(first, [])
        self.assertEqual(second, [])
        self.assertEqual(mock_urlopen.call_count, 1)

    def test_failed_refresh_uses_stale_cache_without_repeated_requests(self):
        initial_jobs = [
            {
                "title": "Python Data Analyst",
                "url": "https://example.com/python-data-analyst",
                "description": "Python data analyst role for data quality.",
                "company_name": "Example",
                "location": "Remote",
                "tags": ["Python", "Data Analyst"],
                "remote": True,
            }
        ]
        # Seed the cache with a controlled response; never depend on the live feed.
        self.search_with_jobs("Python", initial_jobs)
        original_cache = self.provider._jobs_cache
        self.assertIsNotNone(original_cache)

        self.provider._jobs_cache_expires_at = 0.0

        with patch(
            "core.arbeitnow_search_provider.urlopen",
            side_effect=OSError("temporary connection failure"),
        ) as mock_urlopen:
            results = self.provider.search("data analyst")

        self.assertTrue(results)
        self.assertEqual(mock_urlopen.call_count, 1)
        self.assertIs(self.provider._jobs_cache, original_cache)
        self.assertEqual(self.provider.status()["status"], "stale_cache")

        with patch(
            "core.arbeitnow_search_provider.urlopen",
        ) as mock_urlopen:
            cached_results = self.provider.search("data analyst")

        self.assertEqual(cached_results, results)
        mock_urlopen.assert_not_called()
        self.assertEqual(self.provider.status()["status"], "stale_cache")

    def test_successful_refresh_clears_stale_cache_status(self):
        initial_jobs = [
            {
                "title": "Python Developer",
                "url": "https://example.com/initial-python-developer",
                "description": "Python development role.",
                "company_name": "Example",
                "location": "Remote",
                "tags": ["Python"],
                "remote": True,
            }
        ]
        # Seed the cache with a controlled response; never depend on the live feed.
        self.search_with_jobs("Python", initial_jobs)
        self.provider._jobs_cache_expires_at = 0.0

        with patch(
            "core.arbeitnow_search_provider.urlopen",
            side_effect=OSError("temporary connection failure"),
        ):
            self.provider.search("data analyst")

        self.assertEqual(self.provider.status()["status"], "stale_cache")

        fresh_jobs = [
            {
                "title": "Python Developer",
                "url": "https://example.com/python-developer",
                "description": "Python development role",
                "company_name": "Example",
                "location": "Remote",
                "tags": ["Python"],
                "remote": True,
            }
        ]
        response = MagicMock()
        response.status = 200
        response.headers = {}
        response.read.return_value = json.dumps(
            {"data": fresh_jobs}
        ).encode("utf-8")
        response.__enter__.return_value = response
        response.__exit__.return_value = False

        self.provider._jobs_cache_expires_at = 0.0
        with patch(
            "core.arbeitnow_search_provider.urlopen",
            return_value=response,
        ) as mock_urlopen:
            results = self.provider.search("Python")

        mock_urlopen.assert_called_once()
        self.assertEqual(self.provider._jobs_cache, fresh_jobs)
        self.assertEqual(self.provider.status()["status"], "success")
        self.assertTrue(results)

    def test_incomplete_http_response_is_rejected_and_not_cached(self):
        response = MagicMock()
        response.status = 200
        response.headers = {"Content-Length": "100"}
        response.read.return_value = b'{"data": []}'
        response.__enter__.return_value = response
        response.__exit__.return_value = False

        with patch(
            "core.arbeitnow_search_provider.urlopen",
            return_value=response,
        ):
            with self.assertRaisesRegex(ValueError, "response was incomplete"):
                self.provider.search("Python")

        self.assertIsNone(self.provider._jobs_cache)
        self.assertEqual(self.provider.status()["status"], "incomplete_response")

    def test_json_without_data_field_is_rejected_and_not_cached(self):
        response = MagicMock()
        response.status = 200
        response.headers = {}
        response.read.return_value = json.dumps({"unexpected": []}).encode("utf-8")
        response.__enter__.return_value = response
        response.__exit__.return_value = False

        with patch(
            "core.arbeitnow_search_provider.urlopen",
            return_value=response,
        ):
            with self.assertRaisesRegex(ValueError, "must contain a data field"):
                self.provider.search("Python")

        self.assertIsNone(self.provider._jobs_cache)
        self.assertEqual(self.provider.status()["status"], "invalid_response")

if __name__ == "__main__":
    unittest.main()
