import json
import unittest
from unittest.mock import patch

from core.searxng_search_provider import SearXNGSearchProvider


class FakeConfiguration:
    def __init__(self, values=None):
        self.values = dict(values or {})
        self.values.setdefault(
            "searxng_base_url",
            "https://search.example.org",
        )
        self.values.setdefault("searxng_timeout", 5)
        self.values.setdefault("searxng_max_results", 5)

    def get(self, key, default=None):
        return self.values.get(key, default)


class FakeResponse:
    def __init__(self, body):
        self.body = body
        self.requested_read_size = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, size=-1):
        self.requested_read_size = size
        if size < 0:
            return self.body
        return self.body[:size]


class SearXNGSearchProviderSecurityTests(unittest.TestCase):
    def test_missing_enabled_setting_fails_closed(self):
        provider = SearXNGSearchProvider(FakeConfiguration())

        with patch(
            "core.searxng_search_provider.build_opener"
        ) as mock_urlopen:
            with self.assertRaisesRegex(
                RuntimeError,
                "SearXNG search provider is disabled",
            ):
                provider.search("Python data cleaning")

        mock_urlopen.assert_not_called()

    def test_disabled_provider_makes_no_request(self):
        provider = SearXNGSearchProvider(
            FakeConfiguration({"searxng_enabled": False})
        )

        with patch(
            "core.searxng_search_provider.build_opener"
        ) as mock_urlopen:
            with self.assertRaisesRegex(
                RuntimeError,
                "SearXNG search provider is disabled",
            ):
                provider.search("Python data cleaning")

        mock_urlopen.assert_not_called()

    def test_response_read_uses_a_positive_size_limit(self):
        body = json.dumps({"results": []}).encode("utf-8")
        response = FakeResponse(body)
        provider = SearXNGSearchProvider(
            FakeConfiguration({"searxng_enabled": True})
        )

        with patch(
            "core.searxng_search_provider._validate_public_url"
        ), patch(
            "core.searxng_search_provider.build_opener"
        ) as mock_urlopen:
            mock_urlopen.return_value.open.return_value = response
            provider.search("Python data cleaning")

        self.assertGreater(response.requested_read_size, 0)

    def test_secure_handlers_are_passed_to_opener(self):
        from urllib.request import ProxyHandler
        from core.global_collector import (
            _PinnedHTTPHandler,
            _PinnedHTTPSHandler,
            _SafeRedirectHandler,
        )

        body = json.dumps({"results": []}).encode("utf-8")
        response = FakeResponse(body)
        provider = SearXNGSearchProvider(
            FakeConfiguration({"searxng_enabled": True})
        )

        with patch(
            "core.searxng_search_provider._validate_public_url"
        ), patch(
            "core.searxng_search_provider.build_opener"
        ) as mock_build_opener:
            mock_build_opener.return_value.open.return_value = response

            provider.search("Python data cleaning")

        mock_build_opener.assert_called_once()
        handlers = mock_build_opener.call_args.args

        self.assertEqual(len(handlers), 4)
        self.assertIsInstance(handlers[0], ProxyHandler)
        self.assertEqual(handlers[0].proxies, {})
        self.assertIsInstance(handlers[1], _PinnedHTTPHandler)
        self.assertIsInstance(handlers[2], _PinnedHTTPSHandler)
        self.assertIsInstance(handlers[3], _SafeRedirectHandler)


    def test_oversized_response_is_rejected(self):
        provider = SearXNGSearchProvider(
            FakeConfiguration({"searxng_enabled": True})
        )

        with patch(
            "core.searxng_search_provider._validate_public_url"
        ), patch(
            "core.searxng_search_provider.build_opener"
        ) as mock_urlopen:
            def oversized_response(*args, **kwargs):
                class OversizedResponse(FakeResponse):
                    def read(self, size=-1):
                        self.requested_read_size = size
                        if size < 0:
                            return b"x" * 2_000_000
                        return b"x" * size

                return OversizedResponse(b"")

            mock_urlopen.return_value.open.side_effect = oversized_response

            with self.assertRaisesRegex(
                RuntimeError,
                "response.*too large|too large.*response",
            ):
                provider.search("Python data cleaning")


if __name__ == "__main__":
    unittest.main()
