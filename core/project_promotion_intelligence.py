"""Read-only project-to-prospect matching and outreach draft preparation.

This module deliberately does not discover URLs, collect personal contact data,
send messages, publish content, or mutate opportunity/customer records. It
scores candidate descriptions supplied by an existing Xyfuss discovery layer
and prepares human-reviewable drafts only.
"""

import re
from urllib.parse import urlparse


class ProjectPromotionIntelligence:
    """Score supplied public prospect records against a project profile."""

    VERSION = 1
    MIN_REVIEW_SCORE = 25
    STRONG_MATCH_SCORE = 50

    STOP_WORDS = {
        "about", "after", "also", "and", "are", "for", "from", "have",
        "into", "more", "our", "project", "that", "the", "their", "them",
        "this", "those", "with", "your", "you", "will", "would",
    }

    def __init__(self, project_profile):
        if not isinstance(project_profile, dict):
            raise ValueError("project_profile must be a dictionary.")

        self.project_profile = dict(project_profile)

    @staticmethod
    def _text(value):
        if value is None:
            return ""
        return str(value).strip()

    @classmethod
    def _terms(cls, values):
        if isinstance(values, str):
            values = [values]
        if not isinstance(values, (list, tuple, set)):
            return set()

        terms = set()
        for value in values:
            for term in re.findall(r"[a-z0-9][a-z0-9_+#.-]{1,}", str(value).lower()):
                if term not in cls.STOP_WORDS:
                    terms.add(term)
        return terms

    @staticmethod
    def _public_http_url(value):
        try:
            parsed = urlparse(str(value or "").strip())
            return (
                parsed.scheme.lower() in {"http", "https"}
                and bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
            )
        except (TypeError, ValueError):
            return False

    def _project_terms(self):
        profile = self.project_profile
        values = [
            profile.get("name", ""),
            profile.get("description", ""),
            profile.get("keywords", []),
            profile.get("capabilities", []),
            profile.get("target_audience", []),
        ]
        return self._terms(values)

    def evaluate_candidate(self, candidate):
        """Return a deterministic fit assessment without changing saved state."""
        if not isinstance(candidate, dict):
            raise ValueError("candidate must be a dictionary.")

        title = self._text(candidate.get("title"))
        description = self._text(candidate.get("description"))
        source = self._text(candidate.get("source"))
        url = self._text(candidate.get("url"))

        if not title:
            return {"status": "hold", "score": 0, "reasons": ["missing_title"],
                    "matched_terms": [], "candidate_url": url}
        if not source:
            return {"status": "hold", "score": 0, "reasons": ["missing_source"],
                    "matched_terms": [], "candidate_url": url}
        if not self._public_http_url(url):
            return {"status": "hold", "score": 0, "reasons": ["invalid_public_http_url"],
                    "matched_terms": [], "candidate_url": url}

        candidate_terms = self._terms([
            title,
            description,
            candidate.get("skills", []),
            candidate.get("audience", []),
        ])
        project_terms = self._project_terms()
        matched_terms = sorted(project_terms.intersection(candidate_terms))

        if not project_terms:
            return {"status": "hold", "score": 0, "reasons": ["project_profile_has_no_matching_terms"],
                    "matched_terms": [], "candidate_url": url}

        score = min(100, round((len(matched_terms) / min(5, len(project_terms))) * 100))
        if score >= self.STRONG_MATCH_SCORE:
            status = "strong_match"
        elif score >= self.MIN_REVIEW_SCORE:
            status = "review"
        else:
            status = "low_match"

        reasons = ["keyword_overlap"] if matched_terms else ["no_keyword_overlap"]
        return {
            "status": status,
            "score": score,
            "matched_terms": matched_terms,
            "reasons": reasons,
            "candidate_title": title,
            "candidate_source": source,
            "candidate_url": url,
            "project_name": self._text(self.project_profile.get("name")),
            "review_required": True,
            "external_contact_performed": False,
        }

    def prepare_outreach_draft(self, candidate, assessment=None):
        """Prepare a draft for human review; never sends or schedules it."""
        assessment = assessment or self.evaluate_candidate(candidate)
        if assessment.get("status") not in {"review", "strong_match"}:
            return {
                "status": "not_prepared",
                "reason": "candidate_does_not_meet_review_threshold",
                "draft": "",
                "requires_human_approval": True,
                "sent": False,
            }

        project_name = self._text(self.project_profile.get("name")) or "our project"
        title = self._text(candidate.get("title")) or "your work"
        matched = assessment.get("matched_terms", [])
        relevance = ", ".join(matched[:5]) if matched else "the work described"

        draft = (
            f"Hello, I came across {title} and noticed a possible connection "
            f"with {project_name}, particularly around {relevance}. "
            "Would you be open to a brief conversation to see whether the "
            "project could be useful to your work?\n\n"
            "If this is not relevant, please feel free to ignore this message."
        )
        return {
            "status": "draft",
            "draft": draft,
            "matched_terms": list(matched),
            "requires_human_approval": True,
            "sent": False,
            "scheduled": False,
        }


    def discover_candidates(self, provider, url_discovery, queries):
        """Search public pages and score prospects without entering the work pipeline."""
        if provider is None or url_discovery is None:
            raise ValueError("provider and url_discovery are required.")
        if isinstance(queries, str):
            queries = [queries]
        queries = [self._text(query) for query in (queries or [])]
        queries = [query for query in queries if query]
        if not queries:
            raise ValueError("at least one search query is required.")

        assessments = []
        failures = []
        seen_urls = set()
        for query in queries:
            try:
                batch = url_discovery.search(provider, query)
            except Exception as exc:
                failures.append({"query": query, "stage": "search", "error": str(exc)})
                continue
            for candidate in batch.get("accepted", []):
                if not isinstance(candidate, dict):
                    continue
                url = self._text(candidate.get("url"))
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                assessment = self.evaluate_candidate(candidate)
                assessments.append({
                    "candidate": candidate,
                    "assessment": assessment,
                    "outreach": self.prepare_outreach_draft(candidate, assessment),
                })

        assessments.sort(
            key=lambda item: item["assessment"].get("score", 0),
            reverse=True,
        )
        return {
            "status": "partial" if failures and assessments else ("failed" if failures else "completed"),
            "queries": queries,
            "candidate_count": len(assessments),
            "review_count": sum(item["assessment"].get("status") in {"review", "strong_match"} for item in assessments),
            "draft_count": sum(item["outreach"].get("status") == "draft" for item in assessments),
            "assessments": assessments,
            "failures": failures,
            "external_contact_performed": False,
            "records_mutated": False,
            "publishing_performed": False,
        }
