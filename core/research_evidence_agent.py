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

    @staticmethod
    def _extract_claims(text):
        """Extract a small set of comparable factual claims; never infer missing values."""
        import re
        text = str(text or "")
        claims = {}

        patterns = {
            "work_mode": (
                r"\b(remote|hybrid|on[- ]site|onsite)\b",
                lambda value: "on-site" if value == "onsite" else value.replace(" ", "-"),
            ),
            "fee_requirement": (
                r"\b(no application fee|no fee required|no fees? required|"
                r"registration fee|application fee|training fee|upfront fee|"
                r"pay to apply|payment required)\b",
                lambda value: value,
            ),
            "deadline": (
                r"\b(?:deadline|apply by|closing date)\s*[:：-]?\s*"
                r"([A-Za-z]{3,9}\s+\d{1,2},?\s+20\d{2}|"
                r"\d{1,2}[/-]\d{1,2}[/-]20\d{2})",
                lambda value: " ".join(value.lower().replace(",", "").split()),
            ),
            "salary": (
                r"(?:salary|pay|compensation|\u00a3|\u20ac|\$|R)\s*"
                r"([R$\u00a3\u20ac]?\s?\d[\d,]*(?:\.\d{1,2})?"
                r"(?:\s?[-–to]+\s?[R$\u00a3\u20ac]?\s?\d[\d,]*(?:\.\d{1,2})?)?)",
                lambda value: " ".join(value.lower().replace(",", "").split()),
            ),
        }
        for key, (pattern, normalize) in patterns.items():
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                raw = match.group(1) if match.lastindex else match.group(0)
                claims[key] = normalize(raw.strip().lower())
        return claims

    @staticmethod
    def _host(url):
        try:
            return (urlparse(str(url)).hostname or "").lower().rstrip(".")
        except ValueError:
            return ""

    @classmethod
    def _compare_sources(cls, sources):
        """Compare only explicit extracted claims and preserve source-level provenance."""
        observations = []
        for source in sources:
            claims = source.get("claims", {})
            if not isinstance(claims, dict):
                continue
            for key, value in claims.items():
                if value:
                    observations.append({
                        "claim": key,
                        "value": str(value),
                        "source_url": source.get("url", ""),
                        "host": cls._host(source.get("url", "")),
                    })

        grouped = {}
        for item in observations:
            grouped.setdefault(item["claim"], []).append(item)

        verified_claims = []
        contradictions = []
        unverified_claims = []
        for claim, items in grouped.items():
            by_value = {}
            for item in items:
                by_value.setdefault(item["value"], []).append(item)

            distinct_values = list(by_value)
            distinct_hosts = {
                item["host"] for item in items if item["host"]
            }
            if len(distinct_values) > 1:
                contradictions.append({
                    "claim": claim,
                    "status": "contradicted",
                    "reason": "Sources report different values for the same claim.",
                    "observations": [
                        {
                            "value": value,
                            "sources": [
                                item["source_url"] for item in value_items
                            ],
                        }
                        for value, value_items in by_value.items()
                    ],
                })
            elif len(distinct_hosts) >= 2:
                value = distinct_values[0]
                verified_claims.append({
                    "claim": claim,
                    "value": value,
                    "status": "corroborated",
                    "independent_source_count": len(distinct_hosts),
                    "sources": sorted({
                        item["source_url"] for item in items
                    }),
                })
            else:
                unverified_claims.append({
                    "claim": claim,
                    "status": "unverified",
                    "reason": "No independent source corroborated this claim.",
                    "observations": [
                        {
                            "value": item["value"],
                            "source_url": item["source_url"],
                        }
                        for item in items
                    ],
                })

        return {
            "verified_claims": verified_claims,
            "unverified_claims": unverified_claims,
            "contradictions": contradictions,
        }

    def _inspect(self, item, provider_name):
        url = item["url"]
        observation = self.collector.collect_url(
            url,
            source_name=str(item.get("source") or provider_name),
            source_type=str(item.get("source_type") or "public_web"),
        )
        evidence = {
            "provider": provider_name,
            "searched_at": self._timestamp(),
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
        evidence["claims"] = self._extract_claims(" ".join((
            evidence["title"],
            evidence["search_description"],
            evidence["page_excerpt"],
        )))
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

        search_started_at = self._timestamp()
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

        comparison = self._compare_sources(results)
        contradictions = comparison["contradictions"]
        corroborated_claims = {
            item["claim"] for item in comparison["verified_claims"]
        }
        risk_flags = []
        for evidence in results:
            source_claims = evidence.get("claims", {})
            source_contradictions = [
                item for item in contradictions
                if any(
                    observation.get("source_url") == evidence.get("url")
                    for observation in item.get("observations", [])
                )
            ]
            if source_contradictions or evidence.get("risk_indicators"):
                evidence["assessment"] = "suspicious"
                evidence["assessment_reasons"] = []
                if source_contradictions:
                    evidence["assessment_reasons"].append(
                        "Conflicting source claims require manual review."
                    )
                if evidence.get("risk_indicators"):
                    evidence["assessment_reasons"].append(
                        "Potential warning-sign language was found; this is not proof of fraud."
                    )
            elif any(key in corroborated_claims for key in source_claims):
                evidence["assessment"] = "partially_verified"
                evidence["assessment_reasons"] = [
                    "At least one extracted claim is corroborated by a different source host; the opportunity as a whole is not verified."
                ]
            else:
                evidence["assessment"] = "unverified"
                evidence["assessment_reasons"] = [
                    "No independent corroboration was found for the extracted claims."
                ]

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
                    "assessment": item.get("assessment", "unverified"),
                    "assessment_reasons": item.get("assessment_reasons", []),
                    "claims": item.get("claims", {}),
                    "searched_at": item.get("searched_at"),
                    "retrieved_at": item.get("retrieved_at"),
                }
                for item in results
            ],
            "limitations": limitations,
            "risk_flags": risk_flags,
            "contradictions": contradictions,
            "evidence_assessment": {
                "verified_claims": comparison["verified_claims"],
                "unverified_claims": comparison["unverified_claims"],
                "contradictions": contradictions,
                "suspicious_source_count": sum(
                    1 for item in results if item.get("assessment") == "suspicious"
                ),
                "unverified_source_count": sum(
                    1 for item in results if item.get("assessment") == "unverified"
                ),
                "partially_verified_source_count": sum(
                    1 for item in results if item.get("assessment") == "partially_verified"
                ),
                "overall_opportunity_status": (
                    "suspicious" if contradictions or risk_flags
                    else "partially_verified" if comparison["verified_claims"]
                    else "unverified"
                ),
                "interpretation": (
                    "Corroboration applies only to explicitly extracted claims. "
                    "It does not verify the employer, vacancy, payment process, "
                    "or overall opportunity."
                ),
            },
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
            "search_started_at": search_started_at,
            "collected_at": self._timestamp(),
        }
        self.last_report = response
        return response
