"""Read-only, provenance-preserving research specialist for XYFUSS."""

from datetime import datetime, timezone
from urllib.parse import urlparse


class ResearchEvidenceAgent:
    """Search registered providers, inspect public pages, and preserve evidence.

    Search snippets and fetched page text are observations, not proof of truth,
    legitimacy, identity, payment, or safety. This agent never takes external
    actions and never makes a definitive fraud determination.
    """

    agent_id = "research_evidence"
    DEFAULT_MAX_RESULTS_PER_PROVIDER = 5
    MAX_PAGE_CHARACTERS = 8000
    RISK_TERMS = (
        "upfront fee", "registration fee", "training fee",
        "pay to apply", "payment required", "send money",
        "gift card", "crypto deposit", "guaranteed income",
        "guaranteed returns", "wire transfer",
    )

    def __init__(
        self,
        search_providers,
        collector,
        evidence_engine=None,
        url_discovery=None,
        max_results_per_provider=DEFAULT_MAX_RESULTS_PER_PROVIDER,
    ):
        if not isinstance(search_providers, dict) or not search_providers:
            raise ValueError("search_providers must be a non-empty dictionary.")
        if collector is None:
            raise ValueError("collector is required.")
        self.search_providers = dict(search_providers)
        self.collector = collector
        self.evidence_engine = evidence_engine
        self.url_discovery = url_discovery
        self.max_results_per_provider = max(
            1, min(int(max_results_per_provider), 20)
        )
        self.last_report = None

    @staticmethod
    def _timestamp():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    @staticmethod
    def _safe_url(value):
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
    def _clean_text(value, limit=4000):
        if value is None:
            return ""
        return " ".join(str(value).split())[:limit]

    def _normalize_result(self, result):
        if not isinstance(result, dict):
            return None
        url = self._safe_url(result.get("url"))
        title = self._clean_text(result.get("title"), 500)
        if not url or not title:
            return None
        if self.url_discovery is not None:
            try:
                normalized = self.url_discovery.normalize_result(result)
                if isinstance(normalized, dict):
                    return normalized
            except (TypeError, ValueError):
                return None
        item = dict(result)
        item["url"] = url
        item["title"] = title
        return item

    def _inspect(self, item, provider_name):
        url = item["url"]
        observation = self.collector.collect_url(
            url,
            source_name=str(item.get("source") or provider_name),
            source_type=str(item.get("source_type") or "public_web"),
        )
        evidence = {
            "provider": provider_name,
            "title": item["title"],
            "url": url,
            "search_description": self._clean_text(item.get("description")),
            "retrieved_at": observation.get("collected_at"),
            "retrieval_status": observation.get("retrieval", {}).get("status"),
            "page_excerpt": "",
            "content_truncated": observation.get("retrieval", {}).get(
                "content_truncated", False
            ),
        }
        if observation.get("content_available"):
            extracted = self.collector.extract_text(
                observation,
                observation.get("content", b""),
                max_characters=self.MAX_PAGE_CHARACTERS,
            )
            try:
                cleaned = self.collector.clean_extracted_text(
                    extracted,
                    max_characters=self.MAX_PAGE_CHARACTERS,
                )
                page_text = cleaned.get("text", "") if isinstance(cleaned, dict) else ""
            except (TypeError, ValueError, AttributeError):
                page_text = extracted.get("text", "")
            evidence["page_excerpt"] = self._clean_text(page_text, 3000)
        evidence["evidence_status"] = "observed" if evidence["page_excerpt"] else "not_retrieved"
        evidence["source_metadata"] = dict(item.get("metadata", {})) if isinstance(
            item.get("metadata"), dict
        ) else {}

        combined = " ".join((
            evidence["title"],
            evidence["search_description"],
            evidence["page_excerpt"],
        )).lower()
        risk_indicators = [
            term for term in self.RISK_TERMS if term in combined
        ]
        if risk_indicators:
            evidence["risk_indicators"] = risk_indicators

        if self.evidence_engine is not None:
            self.evidence_engine.create_record(
                source=url,
                observation=(
                    f"Research observation: {evidence['title']}. "
                    f"Retrieval status: {evidence['retrieval_status'] or 'unknown'}."
                ),
                classification="observation",
                confidence="LOW",
                verification="unverified",
                supporting_evidence=evidence,
            )
        return evidence

    def handle(self, message):
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary.")
        question = self._clean_text(
            payload.get("research_question") or payload.get("client_request"),
            1000,
        )
        if not question:
            raise ValueError("research_question is required.")

        results = []
        failures = []
        seen_urls = set()
        for provider_name, provider in self.search_providers.items():
            try:
                batch = provider.search(
                    question,
                    max_results=self.max_results_per_provider,
                )
                if not isinstance(batch, list):
                    raise TypeError("Search provider must return a list.")
            except Exception as exc:
                failures.append({
                    "provider": str(provider_name),
                    "stage": "search",
                    "error": type(exc).__name__,
                })
                continue

            for raw in batch[: self.max_results_per_provider]:
                item = self._normalize_result(raw)
                if item is None:
                    continue
                url = item["url"]
                canonical = url.rstrip("/").lower()
                if canonical in seen_urls:
                    continue
                seen_urls.add(canonical)
                try:
                    results.append(self._inspect(item, provider_name))
                except Exception as exc:
                    failures.append({
                        "provider": str(provider_name),
                        "url": url,
                        "stage": "collection_or_evidence",
                        "error": type(exc).__name__,
                    })

        risk_flags = []
        for evidence in results:
            for indicator in evidence.get("risk_indicators", []):
                risk_flags.append({
                    "type": "potential_risk_indicator",
                    "indicator": indicator,
                    "source_url": evidence["url"],
                    "severity": "review",
                    "meaning": "Requires independent review; not proof of fraud.",
                })

        limitations = [
            "Search results and page text are source observations, not independently proven facts.",
            "No definitive legitimacy, identity, payment, or fraud determination was made.",
            "Only the configured providers were searched; this is not exhaustive worldwide coverage.",
            "No application, contact, purchase, payment, or other external action was performed.",
        ]
        if not results:
            limitations.append("No usable source results were collected.")
        if failures:
            limitations.append(
                f"{len(failures)} provider or collection operation(s) failed; see failure details."
            )
        if self.evidence_engine is None:
            limitations.append("Evidence was returned in this report but was not persisted.")
        if any(item.get("evidence_status") != "observed" for item in results):
            limitations.append("Some source pages could not be retrieved; those findings rely on provider metadata only.")

        status = "completed"
        if failures or not results:
            status = "partial" if results else "needs_input"
        summary = (
            f"Collected {len(results)} unique source observation(s) from "
            f"{len(self.search_providers)} configured provider(s)."
        )
        if not results:
            summary = "No usable research sources were collected."

        response = {
            "task_id": message["task_id"],
            "agent_id": self.agent_id,
            "status": status,
            "summary": summary,
            "findings": [
                {
                    "title": item["title"],
                    "source_url": item["url"],
                    "provider": item["provider"],
                    "evidence_status": item["evidence_status"],
                    "page_excerpt": item["page_excerpt"],
                    "risk_indicators": item.get("risk_indicators", []),
                }
                for item in results
            ],
            "limitations": limitations,
            "risk_flags": risk_flags,
            "recommended_next_step": (
                "Review the cited source observations and independently confirm important claims with authoritative sources."
                if results
                else "Check provider availability or refine the research question, then retry."
            ),
            "requires_human_approval": False,
            "created_at": self._timestamp(),
        }
        response["research_metadata"] = {
            "query": question,
            "providers": list(self.search_providers.keys()),
            "sources": results,
            "failures": failures,
            "collected_at": self._timestamp(),
        }
        self.last_report = response
        return response
