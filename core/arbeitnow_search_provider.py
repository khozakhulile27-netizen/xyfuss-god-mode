"""Read-only public job-feed provider for Xyfuss."""

import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ArbeitnowSearchProvider:
    """Fetch and filter public job listings; never contact employers."""

    VERSION = 1
    ENDPOINT = "https://www.arbeitnow.com/api/job-board-api"
    MAX_RESPONSE_BYTES = 8_000_000
    DEFAULT_LIMIT = 20
    CACHE_TTL_SECONDS = 300
    ROLE_TERMS = {
        "analyst", "developer", "architect", "engineer",
        "scientist", "designer", "manager", "specialist",
        "administrator", "technician", "consultant",
        "accountant", "writer", "editor", "tester",
        "researcher", "coordinator", "intern",
    }

    def __init__(self, timeout=20, max_results=20):
        self.timeout = max(1, min(int(timeout), 30))
        self.max_results = max(1, min(int(max_results), 50))
        self.last_status = "not_run"
        self._jobs_cache = None
        self._jobs_cache_expires_at = 0.0
        self._jobs_cache_is_stale = False

    def _use_stale_cache(self):
        """Return the last validated snapshot after a refresh failure."""
        if self._jobs_cache is None:
            return None

        self._jobs_cache_is_stale = True
        self._jobs_cache_expires_at = (
            time.monotonic() + self.CACHE_TTL_SECONDS
        )
        self.last_status = "stale_cache"
        return self._jobs_cache

    def _load_jobs(self):
        """Reuse a validated public-feed snapshot for a bounded period."""
        now = time.monotonic()
        if (
            self._jobs_cache is not None
            and now < self._jobs_cache_expires_at
        ):
            return self._jobs_cache

        request = Request(
            self.ENDPOINT,
            headers={
                "Accept": "application/json",
                "User-Agent": "Xyfuss-God-Mode/1.0",
            },
            method="GET",
        )

        raw = None
        expected_length = None
        try:
            with urlopen(request, timeout=self.timeout) as response:
                if response.status != 200:
                    stale_jobs = self._use_stale_cache()
                    if stale_jobs is not None:
                        return stale_jobs
                    self.last_status = "failed"
                    raise ValueError(
                        f"Arbeitnow returned HTTP {response.status}"
                    )
                length_header = response.headers.get("Content-Length")
                if (
                    length_header is not None
                    and str(length_header).strip().isdigit()
                ):
                    expected_length = int(length_header)
                raw = response.read(self.MAX_RESPONSE_BYTES + 1)
        except HTTPError as exc:
            stale_jobs = self._use_stale_cache()
            if stale_jobs is not None:
                return stale_jobs
            self.last_status = "failed"
            raise ValueError(
                f"Arbeitnow feed request failed: {type(exc).__name__}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            stale_jobs = self._use_stale_cache()
            if stale_jobs is not None:
                return stale_jobs
            self.last_status = "failed"
            raise ValueError(
                f"Arbeitnow feed request failed: {type(exc).__name__}"
            ) from exc

        if raw is None:
            self.last_status = "failed"
            raise ValueError("Arbeitnow feed request returned no response")

        if len(raw) > self.MAX_RESPONSE_BYTES:
            self.last_status = "response_too_large"
            raise ValueError("Arbeitnow response exceeded size limit")

        if expected_length is not None and len(raw) != expected_length:
            self.last_status = "incomplete_response"
            raise ValueError("Arbeitnow response was incomplete")

        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.last_status = "invalid_response"
            raise ValueError("Arbeitnow returned invalid JSON") from exc

        if not isinstance(payload, dict) or "data" not in payload:
            self.last_status = "invalid_response"
            raise ValueError("Arbeitnow response must contain a data field")

        jobs = payload["data"]
        if not isinstance(jobs, list):
            self.last_status = "invalid_response"
            raise ValueError("Arbeitnow data field must be a list")

        # Cache only after the complete response has been read and validated.
        self._jobs_cache = jobs
        self._jobs_cache_expires_at = (
            time.monotonic() + self.CACHE_TTL_SECONDS
        )
        self._jobs_cache_is_stale = False
        return jobs

    def search(self, query, **kwargs):
        query = str(query or "").strip()
        if not query:
            raise ValueError("query is required")

        jobs = self._load_jobs()

        stopwords = {
            "remote", "freelance", "freelancer", "job", "jobs",
            "work", "online", "south", "africa", "and", "for",
            "the", "with",
        }
        terms = {
            word.lower().strip(".,:;!?()[]{}")
            for word in query.split()
            if (
                len(word.strip(".,:;!?()[]{}")) >= 3
                and word.lower().strip(".,:;!?()[]{}") not in stopwords
            )
        }
        remote_requested = any(
            word.lower().strip(".,:;!?()[]{}") == "remote"
            for word in query.split()
        )
        matches = []

        for job in jobs:
            if not isinstance(job, dict):
                continue

            title = str(job.get("title") or "").strip()
            url = str(job.get("url") or "").strip()
            description = str(job.get("description") or "")
            if not title or not url:
                continue

            if remote_requested and job.get("remote") is not True:
                continue

            title_lower = title.lower()
            tags_text = " ".join(map(str, job.get("tags") or [])).lower()

            description_lower = description.lower()

            def contains_term(value, term):
                return re.search(
                    rf"\b{re.escape(term)}\b",
                    value,
                ) is not None

            score = 0
            for term in terms:
                if contains_term(title_lower, term):
                    score += 2
                elif contains_term(tags_text, term):
                    score += 1
                elif contains_term(description_lower, term):
                    score += 1

            if terms and score < 2:
                # Keep weak single-term matches for investigation, not approval.
                if len(terms) != 1 or score < 1:
                    continue

            if len(terms) >= 2:
                title_tag_terms = {
                    term for term in terms
                    if (
                        contains_term(title_lower, term)
                        or contains_term(tags_text, term)
                    )
                }
                all_matched_terms = {
                    term for term in terms
                    if (
                        contains_term(title_lower, term)
                        or contains_term(tags_text, term)
                        or contains_term(description_lower, term)
                    )
                }

                query_role_terms = terms & self.ROLE_TERMS
                anchored_role_terms = title_tag_terms & query_role_terms

                # When no requested role anchors the listing, require
                # description-only terms to relate to another query
                # term in the same sentence.
                if not anchored_role_terms:
                    description_sentences = re.split(
                        r"[.!?;\n]+",
                        description_lower,
                    )
                    for term in terms - title_tag_terms:
                        if not contains_term(description_lower, term):
                            continue

                        related_in_description = any(
                            contains_term(sentence, term)
                            and any(
                                other != term
                                and contains_term(sentence, other)
                                for other in terms
                            )
                            for sentence in description_sentences
                        )
                        if not related_in_description:
                            all_matched_terms.discard(term)

                # Require a title/tag anchor and at least two distinct
                # matched terms. If the query specifies a job role,
                # that role must appear in the title or tags.
                if not title_tag_terms or len(all_matched_terms) < 2:
                    continue
                if query_role_terms and not anchored_role_terms:
                    continue


            tags = job.get("tags")
            matches.append({
                "title": title,
                "url": url,
                "description": description,
                "source": "Arbeitnow",
                "source_type": "provider_opportunity",
                "category": "employment",
                "skills": tags if isinstance(tags, list) else [],
                "company": job.get("company_name"),
                "location": job.get("location"),
                "remote": job.get("remote"),
                "metadata": {
                    "company": job.get("company_name"),
                    "location": job.get("location"),
                    "remote": job.get("remote"),
                    "geographic_eligibility": "unknown",
                    "job_type": job.get("job_type"),
                    "tags": tags if isinstance(tags, list) else [],
                    "query_match_score": score,
                    "review_needed": (
                        score < 2
                        or (
                            len(terms) >= 2
                            and sum(
                                1 for term in terms
                                if (
                                    contains_term(title_lower, term)
                                    or contains_term(tags_text, term)
                                )
                            ) < len(terms)
                        )
                    ),
                    "feed": "arbeitnow",
                },
            })

        matches.sort(
            key=lambda item: item["metadata"]["query_match_score"],
            reverse=True,
        )
        limit = kwargs.get("max_results", self.max_results)
        try:
            limit = max(1, min(int(limit), 50))
        except (TypeError, ValueError, OverflowError):
            limit = self.max_results

        self.last_status = (
            "stale_cache" if self._jobs_cache_is_stale else "success"
        )
        return matches[:limit]

    def status(self):
        return {
            "version": self.VERSION,
            "provider": "arbeitnow",
            "status": self.last_status,
            "mode": "read_only_public_job_feed",
        }
