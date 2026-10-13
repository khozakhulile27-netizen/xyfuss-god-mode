import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import (
    Request,
    ProxyHandler,
    build_opener,
)

from core.global_collector import (
    _validate_public_url,
    _PinnedHTTPHandler,
    _PinnedHTTPSHandler,
    _SafeRedirectHandler,
)

from core.work_opportunity_search_provider import (
    WorkOpportunitySearchProvider,
)


class SearXNGSearchProvider(WorkOpportunitySearchProvider):
    """
    Concrete SearXNG search provider for public opportunity discovery.

    This component:
    - performs public web searches through SearXNG,
    - converts SearXNG results into Xyfuss's provider-neutral format,
    - does not apply for work,
    - does not contact opportunity owners,
    - does not spend money,
    - does not register opportunities,
    - does not execute jobs.
    """

    VERSION = 1

    def __init__(self, configuration):
        if configuration is None:
            raise ValueError("configuration is required.")

        self.configuration = configuration
        self.last_search = None

    def search(self, query, **kwargs):
        """
        Search SearXNG and return provider-neutral result dictionaries.
        """

        query = str(query or "").strip()

        if not query:
            raise ValueError("search query is required.")

        enabled = self.configuration.get(
            "searxng_enabled",
            False,
        )

        if not enabled:
            raise RuntimeError(
                "SearXNG search provider is disabled."
            )

        base_url = str(
            self.configuration.get(
                "searxng_base_url",
                "",
            )
        ).strip().rstrip("/")

        timeout = self.configuration.get(
            "searxng_timeout",
            15,
        )

        max_results = self.configuration.get(
            "searxng_max_results",
            20,
        )

        try:
            timeout = int(timeout)
        except (TypeError, ValueError):
            timeout = 15

        try:
            max_results = int(max_results)
        except (TypeError, ValueError):
            max_results = 20

        if not base_url:
            raise ValueError(
                "searxng_base_url is required."
            )

        if timeout < 1:
            raise ValueError(
                "searxng_timeout must be positive."
            )

        if max_results < 1:
            raise ValueError(
                "searxng_max_results must be positive."
            )

        limit = kwargs.get(
            "max_results",
            max_results,
        )

        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = max_results

        limit = max(1, min(limit, max_results))

        params = urlencode(
            {
                "q": query,
                "format": "json",
            }
        )

        url = f"{base_url}/search?{params}"

        request = Request(
            url,
            headers={
                "User-Agent": (
                    "Xyfuss-God-Mode/1.0 "
                    "public-research-client"
                ),
                "Accept": "application/json",
            },
            method="GET",
        )

        max_response_bytes = 200_000

        try:
            _validate_public_url(url)

            opener = build_opener(
                ProxyHandler({}),
                _PinnedHTTPHandler(),
                _PinnedHTTPSHandler(),
                _SafeRedirectHandler(),
            )

            with opener.open(
                request,
                timeout=timeout,
            ) as response:
                raw = response.read(max_response_bytes + 1)

            if len(raw) > max_response_bytes:
                raise RuntimeError(
                    "SearXNG response is too large."
                )

        except HTTPError as exc:
            raise RuntimeError(
                f"SearXNG HTTP error: {exc.code}"
            ) from exc

        except URLError as exc:
            raise RuntimeError(
                f"SearXNG connection error: {exc.reason}"
            ) from exc

        except TimeoutError as exc:
            raise RuntimeError(
                "SearXNG request timed out."
            ) from exc

        try:
            payload = json.loads(
                raw.decode("utf-8")
            )
        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as exc:
            raise RuntimeError(
                "SearXNG returned invalid JSON."
            ) from exc

        raw_results = payload.get(
            "results",
            [],
        )

        if not isinstance(raw_results, list):
            raise RuntimeError(
                "SearXNG results field is not a list."
            )

        results = []

        for item in raw_results[:limit]:
            if not isinstance(item, dict):
                continue

            result_url = str(
                item.get("url") or ""
            ).strip()

            title = str(
                item.get("title") or ""
            ).strip()

            if not result_url or not title:
                continue

            results.append(
                {
                    "url": result_url,
                    "title": title,
                    "description": str(item.get("content") or "").strip(),
                    "source": "searxng",
                    "source_type": "search_engine",
                    "metadata": {
                        "engine": item.get("engine"),
                        "engines": item.get("engines", []),
                        "content": item.get("content", ""),
                        "score": item.get("score"),
                        "search_query": query,
                    },
                }
            )

        self.last_search = {
            "query": query,
            "result_count": len(results),
        }

        return results

    def status(self):
        return {
            "version": self.VERSION,
            "status": "ready",
            "provider": "searxng",
            "enabled": self.configuration.get(
                "searxng_enabled",
                False,
            ),
            "base_url": self.configuration.get(
                "searxng_base_url",
                "",
            ),
            "has_last_search": (
                self.last_search is not None
            ),
        }
