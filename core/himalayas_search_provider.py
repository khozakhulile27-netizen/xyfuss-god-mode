"""Read-only remote-job search provider for the Himalayas public API."""

import json
import time
from copy import deepcopy
from html import unescape
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen


from core.work_opportunity_search_provider import WorkOpportunitySearchProvider


class HimalayasSearchProvider(WorkOpportunitySearchProvider):
    """Search public remote jobs with South African and worldwide filters."""

    VERSION = 1
    PROVIDER_NAME = "himalayas"
    ENDPOINT = "https://himalayas.app/jobs/api/search"
    SOURCE_URL = "https://himalayas.app"
    MAX_RESPONSE_BYTES = 8_000_000
    CACHE_TTL_SECONDS = 3600

    def __init__(self, configuration=None, timeout=20):
        self.configuration = configuration
        self.timeout = max(1, min(int(timeout), 30))
        self.last_status = "not_run"
        self.last_search = None
        self._cache = {}

    def _setting(self, key, default=None):
        if self.configuration is None:
            return default
        return self.configuration.get(key, default)

    @staticmethod
    def _plain_text(value):
        text = unescape(str(value or ""))
        import re
        text = re.sub(r"<[^>]*>", " ", text)
        return " ".join(text.split())

    @staticmethod
    def _valid_application_url(value):
        url = str(value or "").strip()
        try:
            parsed = urlparse(url)
        except ValueError:
            return ""
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            return ""
        return url

    @staticmethod
    def _country_eligibility(restrictions, country):
        if not isinstance(restrictions, list):
            return "unknown"
        if not restrictions:
            return "eligible"

        allowed = {
            str(item.get("alpha2") or "").strip().upper()
            for item in restrictions
            if isinstance(item, dict)
            and str(item.get("alpha2") or "").strip()
        }
        if not country or not allowed:
            return "unknown"
        return "eligible" if country in allowed else "ineligible"

    @staticmethod
    def _compensation(job):
        minimum = job.get("minSalary")
        maximum = job.get("maxSalary")
        currency = str(job.get("currency") or "").strip().upper()
        basis = str(job.get("salaryPeriod") or "annual").strip().lower()

        try:
            minimum = float(minimum) if minimum is not None else None
            maximum = float(maximum) if maximum is not None else None
        except (TypeError, ValueError, OverflowError):
            minimum = None
            maximum = None

        if minimum is None and maximum is None:
            return {
                "status": "unknown",
                "amount_min": None,
                "amount_max": None,
                "currency": currency or None,
                "basis": basis,
                "source": "Himalayas",
                "observed_text": None,
            }

        if minimum is None:
            minimum = maximum
        if maximum is None:
            maximum = minimum

        return {
            "status": "known" if currency else "unknown_currency",
            "amount_min": minimum,
            "amount_max": maximum,
            "currency": currency or None,
            "basis": basis,
            "source": "Himalayas",
            "observed_text": None,
        }

    def _request_jobs(self, params):
        url = f"{self.ENDPOINT}?{urlencode(params)}"
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "Xyfuss-God-Mode/1.0",
            },
            method="GET",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                status = getattr(response, "status", 200)
                if status != 200:
                    raise RuntimeError(
                        f"Himalayas returned HTTP {status}"
                    )
                raw = response.read(self.MAX_RESPONSE_BYTES + 1)
        except HTTPError as exc:
            raise RuntimeError(
                f"Himalayas HTTP error: {exc.code}"
            ) from exc
        except URLError as exc:
            raise RuntimeError(
                f"Himalayas connection error: {type(exc).__name__}"
            ) from exc
        except TimeoutError as exc:
            raise RuntimeError(
                "Himalayas request timed out."
            ) from exc
        except OSError as exc:
            raise RuntimeError(
                f"Himalayas request failed: {type(exc).__name__}"
            ) from exc

        if len(raw) > self.MAX_RESPONSE_BYTES:
            raise RuntimeError("Himalayas response exceeded size limit.")

        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Himalayas returned invalid JSON.") from exc

        if not isinstance(payload, dict):
            raise RuntimeError("Himalayas returned an invalid response.")

        jobs = payload.get("jobs")
        if not isinstance(jobs, list):
            raise RuntimeError("Himalayas response is missing its jobs list.")

        return payload

    def _map_job(self, job, country, feed_updated_at):
        if not isinstance(job, dict):
            return None

        title = str(job.get("title") or "").strip()
        company = str(job.get("companyName") or "").strip()
        url = self._valid_application_url(job.get("applicationLink"))
        guid = str(job.get("guid") or "").strip()

        if not title or not url or not guid:
            return None

        expiry = job.get("expiryDate")
        try:
            if expiry is not None and int(expiry) < int(time.time() * 1000):
                return None
        except (TypeError, ValueError, OverflowError):
            pass

        restrictions = job.get("locationRestrictions")
        timezone_restrictions = job.get("timezoneRestrictions")
        if not isinstance(timezone_restrictions, list):
            timezone_restrictions = []

        compensation = self._compensation(job)
        amount = compensation.get("amount_max")
        categories = job.get("categories")
        parent_categories = job.get("parentCategories")
        categories = categories if isinstance(categories, list) else []
        parent_categories = (
            parent_categories if isinstance(parent_categories, list) else []
        )

        location_names = [
            str(item.get("name") or "").strip()
            for item in (restrictions if isinstance(restrictions, list) else [])
            if isinstance(item, dict) and str(item.get("name") or "").strip()
        ]

        metadata = {
            "provider": self.PROVIDER_NAME,
            "source_attribution": "Himalayas (himalayas.app)",
            "source_url": self.SOURCE_URL,
            "company": company,
            "company_slug": job.get("companySlug"),
            "employment_type": job.get("employmentType"),
            "seniority": job.get("seniority", []),
            "location_restrictions": location_names,
            "timezone_restrictions": timezone_restrictions,
            "geographic_eligibility": self._country_eligibility(
                restrictions,
                country,
            ),
            "categories": categories,
            "parent_categories": parent_categories,
            "published_at_ms": job.get("pubDate"),
            "expires_at_ms": expiry,
            "feed_updated_at_ms": feed_updated_at,
            "application_url": url,
            "compensation": compensation,
        }

        description = self._plain_text(
            job.get("excerpt") or job.get("description") or ""
        )

        return {
            "candidate_id": f"himalayas_{guid}",
            "url": url,
            "title": title,
            "description": description,
            "source": "Himalayas (himalayas.app)",
            "source_type": "provider_opportunity",
            "category": (
                str(parent_categories[0])
                if parent_categories
                else "remote employment"
            ),
            "skills": categories,
            "estimated_amount": amount,
            "currency": compensation.get("currency") or "",
            "metadata": metadata,
        }

    def search(self, query, **kwargs):
        query = str(query or "").strip()
        if not query:
            raise ValueError("search query is required.")

        if not self._setting("himalayas_enabled", True):
            raise RuntimeError("Himalayas search provider is disabled.")

        country = str(
            kwargs.get(
                "country",
                self._setting("himalayas_country", "ZA"),
            ) or ""
        ).strip().upper()

        try:
            limit = int(
                kwargs.get(
                    "max_results",
                    self._setting("himalayas_max_results", 20),
                )
            )
        except (TypeError, ValueError, OverflowError):
            limit = 20
        limit = max(1, min(limit, 20))

        cache_key = (query.lower(), country, limit)
        cached = self._cache.get(cache_key)
        now = time.monotonic()
        if cached and now < cached[0]:
            self.last_status = "cached"
            self.last_search = {
                "query": query,
                "result_count": len(cached[1]),
                "country": country,
                "cache": True,
            }
            return deepcopy(cached[1])

        payloads = []
        failures = []

        search_modes = []
        if country:
            search_modes.append({"country": country})
        search_modes.append({"worldwide": "true"})

        for mode in search_modes:
            params = {
                "q": query,
                "sort": "recent",
                "page": 1,
                **mode,
            }
            try:
                payloads.append(self._request_jobs(params))
            except Exception as exc:
                failures.append(str(exc))

        if not payloads:
            self.last_status = "failed"
            raise RuntimeError(
                "Himalayas search failed: " + "; ".join(failures)
            )

        results = []
        seen_ids = set()
        feed_updated_at = None

        for payload in payloads:
            feed_updated_at = payload.get("updatedAt", feed_updated_at)
            for job in payload.get("jobs", []):
                mapped = self._map_job(job, country, feed_updated_at)
                if mapped is None:
                    continue

                candidate_id = mapped["candidate_id"]
                if candidate_id in seen_ids:
                    continue

                seen_ids.add(candidate_id)
                results.append(mapped)

        results = results[:limit]
        self.last_status = "partial" if failures else "success"
        self.last_search = {
            "query": query,
            "result_count": len(results),
            "country": country,
            "feed_updated_at_ms": feed_updated_at,
            "failure_count": len(failures),
        }
        self._cache[cache_key] = (
            time.monotonic() + self.CACHE_TTL_SECONDS,
            deepcopy(results),
        )
        return results

    def status(self):
        return {
            "version": self.VERSION,
            "provider": self.PROVIDER_NAME,
            "status": self.last_status,
            "enabled": self._setting("himalayas_enabled", True),
            "country": self._setting("himalayas_country", "ZA"),
            "has_last_search": self.last_search is not None,
        }
