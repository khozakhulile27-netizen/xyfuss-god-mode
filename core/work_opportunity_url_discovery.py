import hashlib
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from core.work_opportunity_lane_classifier import (
    WorkOpportunityLaneClassifier,
)


class WorkOpportunityURLDiscovery:
    """
    Validates and normalizes opportunity URLs before they enter
    WorkOpportunityDiscovery.

    This layer does not:
    - search the internet,
    - fetch pages,
    - apply for work,
    - accept contracts,
    - contact external parties,
    - spend money,
    - register opportunities.

    It is intentionally provider-neutral so a legitimate search/source
    provider can be connected later without changing the downstream
    WorkOpportunityDiscovery -> WorkHunter pipeline.
    """

    VERSION = 1

    def __init__(self, lane_classifier=None):
        self.lane_classifier = (
            lane_classifier
            if lane_classifier is not None
            else WorkOpportunityLaneClassifier()
        )
        self.results = []
        self.last_result = None

    @staticmethod
    def _text(value, default=""):
        if value is None:
            return default
        return str(value).strip()

    @staticmethod
    def canonicalize_url(url):
        parsed = urlparse(str(url or "").strip())

        ignored_query_parameters = {
            "apply",
        }

        query_pairs = [
            (key, value)
            for key, value in parse_qsl(
                parsed.query,
                keep_blank_values=True,
            )
            if key.lower() not in ignored_query_parameters
        ]

        return urlunparse(
            (
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path or "/",
                parsed.params,
                urlencode(query_pairs, doseq=True),
                "",
            )
        )

    @staticmethod
    def validate_url(url):
        url = str(url or "").strip()

        if not url:
            return {
                "valid": False,
                "errors": ["url is required"],
            }

        try:
            parsed = urlparse(url)
        except ValueError:
            return {
                "valid": False,
                "errors": ["url could not be parsed"],
            }

        errors = []

        if parsed.scheme.lower() not in {"http", "https"}:
            errors.append("url must use http or https")

        if not parsed.netloc:
            errors.append("url must contain a host")

        return {
            "valid": not errors,
            "errors": errors,
            "scheme": parsed.scheme.lower(),
            "host": parsed.netloc.lower(),
        }

    @staticmethod
    def _compensation_metadata(result, existing_metadata):
        """Describe compensation without treating legacy defaults as evidence."""
        existing = existing_metadata.get("compensation")
        if isinstance(existing, dict):
            return dict(existing)

        if "estimated_amount" not in result:
            return {
                "status": "unknown",
                "amount_min": None,
                "amount_max": None,
                "currency": None,
                "basis": None,
                "source": "search_provider",
                "observed_text": None,
            }

        try:
            amount = float(result["estimated_amount"])
        except (TypeError, ValueError, OverflowError):
            amount = None

        if amount is None or amount < 0:
            return {
                "status": "unknown",
                "amount_min": None,
                "amount_max": None,
                "currency": None,
                "basis": None,
                "source": "search_provider",
                "observed_text": None,
            }

        supplied_currency = str(result.get("currency") or "").strip().upper()
        if not supplied_currency:
            return {
                "status": "unknown_currency",
                "amount_min": amount,
                "amount_max": amount,
                "currency": None,
                "basis": None,
                "source": "search_provider",
                "observed_text": None,
            }

        supported_currency_codes = {
            "USD", "ZAR", "EUR", "GBP", "AUD", "CAD", "NZD",
        }
        if supplied_currency in supported_currency_codes:
            return {
                "status": "known",
                "amount_min": amount,
                "amount_max": amount,
                "currency": supplied_currency,
                "basis": None,
                "source": "search_provider",
                "observed_text": None,
            }

        return {
            "status": "ambiguous_currency",
            "amount_min": amount,
            "amount_max": amount,
            "currency": None,
            "currency_symbol": supplied_currency or None,
            "basis": None,
            "source": "search_provider",
            "observed_text": None,
        }

    def normalize_result(self, result):
        if not isinstance(result, dict):
            raise ValueError("search result must be a dictionary")

        url = self.canonicalize_url(
            self._text(result.get("url"))
        )
        title = self._text(result.get("title"))

        validation = self.validate_url(url)

        if not title:
            validation["valid"] = False
            validation["errors"].append("title is required")

        if not validation["valid"]:
            raise ValueError("; ".join(validation["errors"]))

        provider_lane = self._text(
            result.get("lane")
        ).lower()

        metadata = (
            dict(result.get("metadata"))
            if isinstance(result.get("metadata"), dict)
            else {}
        )

        if provider_lane:
            lane = provider_lane
            lane_classification = {
                "lane": provider_lane,
                "confidence": "provider_supplied",
                "evidence": {
                    "provider": True,
                },
            }
        else:
            lane_classification = self.lane_classifier.classify(
                result
            )
            lane = lane_classification["lane"]

        metadata["lane_classification"] = lane_classification

        source_type = self._text(
            result.get("source_type")
        ).lower()

        if source_type == "search_engine":
            metadata["description_provenance"] = "search_result"
        elif source_type:
            metadata["description_provenance"] = "provider_opportunity"
        else:
            metadata["description_provenance"] = "unknown"

        metadata["compensation"] = self._compensation_metadata(
            result,
            metadata,
        )

        normalized = {
            "candidate_id": self._text(
                result.get("candidate_id")
            ),
            "url": url,
            "title": title,
            "description": self._text(
                result.get("description")
            ),
            "source": self._text(
                result.get("source"),
                "public_web",
            ),
            "source_type": self._text(
                result.get("source_type"),
                "web",
            ),
            "lane": lane,
            "category": self._text(result.get("category")),
            "skills": (
                result.get("skills")
                if isinstance(result.get("skills"), list)
                else []
            ),
            "estimated_amount": result.get(
                "estimated_amount",
                0,
            ),
            "currency": self._text(
                result.get("currency"),
                "ZAR",
            ).upper(),
            "metadata": metadata,
            "discovered_at": datetime.now().isoformat(),
        }

        return normalized

    def ingest_results(self, results):
        if not isinstance(results, list):
            raise ValueError("results must be a list")

        accepted = []
        rejected = []
        seen_ids = set()

        for result in results:
            try:
                normalized = self.normalize_result(result)
            except (TypeError, ValueError) as exc:
                rejected.append({
                    "result": result,
                    "reason": str(exc),
                })
                continue

            dedup_key = (
                normalized["candidate_id"]
                or normalized["url"].strip().lower()
            )

            if dedup_key in seen_ids:
                rejected.append({
                    "result": result,
                    "reason": "duplicate opportunity URL",
                })
                continue

            seen_ids.add(dedup_key)
            accepted.append(normalized)

        output = {
            "status": "processed",
            "accepted": accepted,
            "rejected": rejected,
            "accepted_count": len(accepted),
            "rejected_count": len(rejected),
            "processed_at": datetime.now().isoformat(),
        }

        self.results.append(output)
        self.last_result = output

        return output

    def search(self, provider, query, **kwargs):
        """
        Search through a provider and normalize its results.

        The provider owns external search.
        This component owns URL validation and deduplication.
        """
        if provider is None:
            raise ValueError("search provider is required.")

        search_method = getattr(provider, "search", None)
        if not callable(search_method):
            raise ValueError(
                "search provider must implement search()."
            )

        results = search_method(query, **kwargs)

        return self.ingest_results(results)

    def status(self):
        return {
            "version": self.VERSION,
            "result_batches": len(self.results),
            "has_last_result": self.last_result is not None,
            "mode": "provider_neutral_url_validation",
        }
