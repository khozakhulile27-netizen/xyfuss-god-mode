import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from core.freelancer_search_provider import FreelancerSearchProvider


class FakeConfiguration:
    def __init__(self, enabled=True):
        self.values = {
            "freelancer_enabled": enabled,
            "freelancer_base_url": "https://www.freelancer.com",
            "freelancer_timeout": 15,
            "freelancer_max_results": 20,
            "freelancer_token_environment_variable": "TEST_TOKEN",
        }

    def get(self, key, default=None):
        return self.values.get(key, default)


class FakeCredentials:
    def __init__(self, token="TEST-SECRET-NOT-FOR-LOGGING"):
        self.token = token

    def require(self):
        return self.token

    def status(self):
        return {
            "version": 1,
            "configured": True,
            "environment_variable": "TEST_TOKEN",
        }


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class FreelancerSearchProviderTests(unittest.TestCase):

    def make_provider(self):
        return FreelancerSearchProvider(
            FakeConfiguration(),
            credentials=FakeCredentials(),
        )

    def make_payload(self):
        return {
            "status": "success",
            "result": {
                "total_count": 1,
                "projects": [
                    {
                        "id": 12345,
                        "owner_id": 678,
                        "title": "Python Data Cleaning Project",
                        "status": "active",
                        "deleted": False,
                        "seo_url": "/projects/python-data-cleaning",
                        "description": (
                            "Clean and validate a CSV dataset."
                        ),
                        "preview_description": "Clean CSV data.",
                        "type": "fixed",
                        "bidperiod": 7,
                        "currency": {"code": "USD"},
                        "budget": {
                            "minimum": 100,
                            "maximum": 250,
                        },
                        "bid_stats": {
                            "bid_count": 3,
                            "bid_avg": 180,
                        },
                    }
                ],
            },
        }

    def test_disabled_provider_does_not_search(self):
        provider = FreelancerSearchProvider(
            FakeConfiguration(enabled=False),
            credentials=FakeCredentials(),
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Freelancer search provider is disabled.",
        ):
            provider.search("python")

    @patch("core.freelancer_search_provider.urlopen")
    def test_search_builds_authenticated_request_and_maps_project(
        self,
        mock_urlopen,
    ):
        mock_urlopen.return_value = FakeResponse(
            self.make_payload()
        )

        provider = self.make_provider()

        results = provider.search(
            "python data",
            max_results=5,
        )

        request = mock_urlopen.call_args.args[0]
        timeout = mock_urlopen.call_args.kwargs["timeout"]

        self.assertEqual(timeout, 15)
        self.assertIn(
            "/api/projects/0.1/projects/active/",
            request.full_url,
        )
        self.assertIn(
            "query=python+data",
            request.full_url,
        )
        self.assertIn(
            "limit=5",
            request.full_url,
        )
        self.assertEqual(
            request.get_header("Freelancer-oauth-v1"),
            "TEST-SECRET-NOT-FOR-LOGGING",
        )

        self.assertEqual(len(results), 1)

        opportunity = results[0]

        self.assertEqual(
            opportunity["candidate_id"],
            "freelancer_12345",
        )
        self.assertEqual(
            opportunity["url"],
            "https://www.freelancer.com/projects/python-data-cleaning",
        )
        self.assertEqual(
            opportunity["title"],
            "Python Data Cleaning Project",
        )
        self.assertEqual(
            opportunity["source"],
            "freelancer",
        )
        self.assertEqual(
            opportunity["source_type"],
            "freelancer_api",
        )
        self.assertEqual(
            opportunity["estimated_amount"],
            250.0,
        )
        self.assertEqual(
            opportunity["currency"],
            "USD",
        )

        self.assertNotIn(
            "TEST-SECRET-NOT-FOR-LOGGING",
            str(opportunity),
        )

    @patch("core.freelancer_search_provider.urlopen")
    def test_http_error_does_not_leak_token(
        self,
        mock_urlopen,
    ):
        def raise_http_error(request, timeout):
            raise HTTPError(
                request.full_url,
                401,
                "Unauthorized",
                {},
                None,
            )

        mock_urlopen.side_effect = raise_http_error

        provider = self.make_provider()

        with self.assertRaisesRegex(
            RuntimeError,
            "Freelancer HTTP error: 401",
        ) as context:
            provider.search("python")

        self.assertNotIn(
            "TEST-SECRET-NOT-FOR-LOGGING",
            str(context.exception),
        )

    @patch("core.freelancer_search_provider.urlopen")
    def test_connection_error_does_not_leak_token(
        self,
        mock_urlopen,
    ):
        mock_urlopen.side_effect = URLError(
            "connection failed"
        )

        provider = self.make_provider()

        with self.assertRaisesRegex(
            RuntimeError,
            "Freelancer connection error: connection failed",
        ) as context:
            provider.search("python")

        self.assertNotIn(
            "TEST-SECRET-NOT-FOR-LOGGING",
            str(context.exception),
        )

    def test_status_does_not_expose_token(self):
        provider = self.make_provider()

        status = provider.status()

        self.assertTrue(status["enabled"])
        self.assertTrue(status["credentials"]["configured"])
        self.assertEqual(
            status["credentials"]["environment_variable"],
            "TEST_TOKEN",
        )
        self.assertNotIn(
            "TEST-SECRET-NOT-FOR-LOGGING",
            str(status),
        )


if __name__ == "__main__":
    unittest.main()
