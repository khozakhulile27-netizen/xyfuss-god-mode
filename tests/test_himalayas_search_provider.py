import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

from core.himalayas_search_provider import HimalayasSearchProvider


class FakeConfiguration:
    def __init__(self, enabled=True, country="ZA"):
        self.values = {
            "himalayas_enabled": enabled,
            "himalayas_country": country,
            "himalayas_max_results": 20,
        }

    def get(self, key, default=None):
        return self.values.get(key, default)


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, size=-1):
        raw = json.dumps(self.payload).encode("utf-8")
        return raw if size < 0 else raw[:size]


class HimalayasSearchProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = HimalayasSearchProvider(
            FakeConfiguration(),
        )

    @staticmethod
    def make_job(
        guid,
        restrictions=None,
        application_link=None,
        expiry=None,
    ):
        return {
            "guid": guid,
            "title": "Python Data Quality Specialist",
            "companyName": "Example Company",
            "companySlug": "example-company",
            "applicationLink": (
                application_link
                or f"https://example.com/apply/{guid}"
            ),
            "excerpt": "<p>Clean and validate remote datasets.</p>",
            "employmentType": "Contractor",
            "seniority": ["Entry-level", "Mid-level"],
            "minSalary": 1000,
            "maxSalary": 1500,
            "salaryPeriod": "monthly",
            "currency": "USD",
            "locationRestrictions": restrictions or [],
            "timezoneRestrictions": ["UTC+2"],
            "categories": ["Python", "Data Analysis"],
            "parentCategories": ["Engineering"],
            "pubDate": 1794000000000,
            "expiryDate": expiry or 1894000000000,
        }

    @staticmethod
    def payload(jobs):
        return {
            "updatedAt": 1794000000000,
            "totalCount": len(jobs),
            "jobs": jobs,
        }

    @patch("core.himalayas_search_provider.urlopen")
    def test_search_combines_south_africa_and_worldwide_jobs(self, mock_urlopen):
        za_job = self.make_job(
            "za-job",
            [{"alpha2": "ZA", "name": "South Africa", "slug": "south-africa"}],
        )
        us_job = self.make_job(
            "us-job",
            [{"alpha2": "US", "name": "United States", "slug": "united-states"}],
        )
        worldwide_job = self.make_job("worldwide-job")

        mock_urlopen.side_effect = [
            FakeResponse(self.payload([za_job, us_job])),
            FakeResponse(self.payload([worldwide_job, za_job])),
        ]

        results = self.provider.search(
            "Python data quality",
            max_results=10,
        )

        self.assertEqual(len(results), 3)
        self.assertEqual(
            {item["candidate_id"] for item in results},
            {
                "himalayas_za-job",
                "himalayas_us-job",
                "himalayas_worldwide-job",
            },
        )

        by_id = {item["candidate_id"]: item for item in results}
        self.assertEqual(
            by_id["himalayas_za-job"]["metadata"]["geographic_eligibility"],
            "eligible",
        )
        self.assertEqual(
            by_id["himalayas_us-job"]["metadata"]["geographic_eligibility"],
            "ineligible",
        )
        self.assertEqual(
            by_id["himalayas_worldwide-job"]["metadata"]["geographic_eligibility"],
            "eligible",
        )

        self.assertEqual(
            by_id["himalayas_za-job"]["metadata"]["compensation"]["basis"],
            "monthly",
        )
        self.assertEqual(
            by_id["himalayas_za-job"]["metadata"]["compensation"]["amount_min"],
            1000.0,
        )
        self.assertEqual(
            by_id["himalayas_za-job"]["source"],
            "Himalayas (himalayas.app)",
        )
        self.assertEqual(
            by_id["himalayas_za-job"]["url"],
            "https://example.com/apply/za-job",
        )
        self.assertEqual(
            by_id["himalayas_za-job"]["description"],
            "Clean and validate remote datasets.",
        )
        self.assertEqual(self.provider.last_status, "success")
        self.assertEqual(mock_urlopen.call_count, 2)

        first_params = parse_qs(urlparse(
            mock_urlopen.call_args_list[0].args[0].full_url
        ).query)
        second_params = parse_qs(urlparse(
            mock_urlopen.call_args_list[1].args[0].full_url
        ).query)
        self.assertEqual(first_params["country"], ["ZA"])
        self.assertEqual(second_params["worldwide"], ["true"])

    @patch("core.himalayas_search_provider.urlopen")
    def test_expired_and_invalid_application_links_are_rejected(self, mock_urlopen):
        expired = self.make_job(
            "expired",
            expiry=1,
        )
        invalid_link = self.make_job(
            "invalid-link",
            application_link="javascript:alert(1)",
        )
        valid = self.make_job("valid")
        mock_urlopen.side_effect = [
            FakeResponse(self.payload([expired, invalid_link, valid])),
            FakeResponse(self.payload([])),
        ]

        results = self.provider.search("python")

        self.assertEqual(
            [item["candidate_id"] for item in results],
            ["himalayas_valid"],
        )

    @patch("core.himalayas_search_provider.urlopen")
    def test_partial_feed_failure_keeps_successful_results(self, mock_urlopen):
        job = self.make_job("available")
        mock_urlopen.side_effect = [
            FakeResponse(self.payload([job])),
            HTTPError(
                "https://himalayas.app/jobs/api/search",
                429,
                "Rate limited",
                {},
                None,
            ),
        ]

        results = self.provider.search("python")

        self.assertEqual(len(results), 1)
        self.assertEqual(self.provider.last_status, "partial")
        self.assertEqual(self.provider.last_search["failure_count"], 1)

    @patch("core.himalayas_search_provider.urlopen")
    def test_all_feed_requests_failing_raises_clear_error(self, mock_urlopen):
        mock_urlopen.side_effect = URLError("offline")

        with self.assertRaisesRegex(
            RuntimeError,
            "Himalayas search failed",
        ):
            self.provider.search("python")

        self.assertEqual(self.provider.last_status, "failed")

    @patch("core.himalayas_search_provider.urlopen")
    def test_search_results_are_cached_for_repeated_queries(self, mock_urlopen):
        job = self.make_job("cached")
        mock_urlopen.side_effect = [
            FakeResponse(self.payload([job])),
            FakeResponse(self.payload([])),
        ]

        first = self.provider.search("python")
        second = self.provider.search("python")

        self.assertEqual(first, second)
        self.assertEqual(mock_urlopen.call_count, 2)
        self.assertEqual(self.provider.last_status, "cached")

    def test_disabled_provider_does_not_make_requests(self):
        provider = HimalayasSearchProvider(
            FakeConfiguration(enabled=False)
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Himalayas search provider is disabled",
        ):
            provider.search("python")

    def test_malformed_location_restrictions_remain_unknown(self):
        self.assertEqual(
            self.provider._country_eligibility([{"name": "Unknown"}], "ZA"),
            "unknown",
        )

    def test_empty_query_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "search query is required"):
            self.provider.search("  ")

    def test_status_reports_country_and_does_not_require_credentials(self):
        status = self.provider.status()

        self.assertEqual(status["provider"], "himalayas")
        self.assertTrue(status["enabled"])
        self.assertEqual(status["country"], "ZA")
        self.assertNotIn("credentials", status)


if __name__ == "__main__":
    unittest.main()
