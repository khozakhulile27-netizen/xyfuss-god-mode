"""General-purpose worldwide information research agent for XYFUSS.

The agent searches the configured public search provider, collects source pages
through the shared safe collector, and preserves source URLs and timestamps.
It does not claim exhaustive internet coverage or take external actions.
"""

from datetime import datetime, timezone
from urllib.parse import urlparse


class WorldInformationAgent:
    agent_id = "world_information"
    DEFAULT_MAX_RESULTS = 8
    MAX_PAGE_CHARACTERS = 6000

    def __init__(self, search_provider, collector, max_results=DEFAULT_MAX_RESULTS):
        if search_provider is None:
            raise ValueError("search_provider is required.")
        if collector is None:
            raise ValueError("collector is required.")
        self.search_provider = search_provider
        self.collector = collector
        self.max_results = max(1, min(int(max_results), 20))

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
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            return ""
        if parsed.username is not None or parsed.password is not None:
            return ""
        return url

    @staticmethod
    def _clean(value, limit=3000):
        return " ".join(str(value or "").split())[:limit]

    def handle(self, message):
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary.")
        question = self._clean(
            payload.get("client_request") or payload.get("research_question"),
            1000,
        )
        if not question:
            raise ValueError("client_request is required.")

        started_at = self._timestamp()
        try:
            results = self.search_provider.search(
                question,
                max_results=self.max_results,
            )
            if not isinstance(results, list):
                raise TypeError("Search provider must return a list.")
        except Exception as exc:
            return {
                "task_id": message["task_id"],
                "agent_id": self.agent_id,
                "status": "blocked",
                "summary": "Worldwide information research could not run because the configured search provider is unavailable.",
                "findings": [],
                "limitations": [
                    f"Search provider unavailable: {type(exc).__name__}.",
                    "No worldwide web search was completed; no findings are claimed.",
                    "Enable and configure the approved SearXNG provider to perform public web research.",
                ],
                "risk_flags": [],
                "recommended_next_step": "Configure the approved public search provider and retry the research request.",
                "requires_human_approval": False,
                "created_at": self._timestamp(),
            }

        sources = []
        failures = []
        seen = set()
        for item in results[:self.max_results]:
            if not isinstance(item, dict):
                continue
            url = self._safe_url(item.get("url"))
            title = self._clean(item.get("title"), 500)
            if not url or not title or url.rstrip("/").lower() in seen:
                continue
            seen.add(url.rstrip("/").lower())
            source = {
                "title": title,
                "url": url,
                "description": self._clean(item.get("description")),
                "searched_at": started_at,
                "retrieved_at": None,
                "retrieval_status": "not_attempted",
                "page_excerpt": "",
            }
            try:
                observation = self.collector.collect_url(
                    url,
                    source_name="world_information",
                    source_type="public_web",
                )
                source["retrieved_at"] = observation.get("collected_at")
                source["retrieval_status"] = observation.get("retrieval", {}).get("status", "unknown")
                if observation.get("content_available"):
                    extracted = self.collector.extract_text(
                        observation,
                        observation.get("content", b""),
                        max_characters=self.MAX_PAGE_CHARACTERS,
                    )
                    cleaned = self.collector.clean_extracted_text(
                        extracted,
                        max_characters=self.MAX_PAGE_CHARACTERS,
                    )
                    page_text = cleaned.get("text", "") if isinstance(cleaned, dict) else ""
                    source["page_excerpt"] = self._clean(page_text, 2500)
            except Exception as exc:
                failures.append({"url": url, "stage": "collection", "error": type(exc).__name__})
                source["retrieval_status"] = "failed"
            sources.append(source)

        findings = [
            {
                "topic": question,
                "source_title": item["title"],
                "summary": item["page_excerpt"] or item["description"],
                "source_url": item["url"],
                "evidence_status": "observed" if item["page_excerpt"] else "search_result_only",
            }
            for item in sources
        ]
        limitations = [
            "Search coverage is limited to the configured SearXNG instance and returned results; this is not an exhaustive search of the entire internet.",
            "Search snippets and collected page text are observations, not proof that a claim is true.",
            "Claims requiring specialist expertise should be referred to the relevant XYFUSS specialist and checked against authoritative sources.",
        ]
        if not sources:
            limitations.append("The search provider returned no usable source results.")
        if failures:
            limitations.append(f"{len(failures)} source page(s) could not be collected.")
        return {
            "task_id": message["task_id"],
            "agent_id": self.agent_id,
            "status": "completed" if sources else "partial",
            "summary": f"Collected {len(sources)} public source(s) for the general information request.",
            "findings": findings,
            "limitations": limitations,
            "risk_flags": [],
            "recommended_next_step": "Review the cited sources and request a specialist assessment for domain-specific or high-stakes questions.",
            "requires_human_approval": False,
            "created_at": self._timestamp(),
            "research_metadata": {
                "query": question,
                "search_started_at": started_at,
                "completed_at": self._timestamp(),
                "source_count": len(sources),
                "collection_failures": failures,
            },
            "evidence_assessment": {"sources": sources, "status": "observational"},
        }
