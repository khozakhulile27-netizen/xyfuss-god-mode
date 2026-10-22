"""Read-only public job-feed provider for Xyfuss."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ArbeitnowSearchProvider:
    """Fetch and filter public job listings; never contact employers."""

    VERSION = 1
    ENDPOINT = "https://www.arbeitnow.com/api/job-board-api"
    MAX_RESPONSE_BYTES = 8_000_000
    DEFAULT_LIMIT = 20

    def __init__(self, timeout=20, max_results=20):
        self.timeout = max(1, min(int(timeout), 30))
        self.max_results = max(1, min(int(max_results), 50))
        self.last_status = "not_run"

    def search(self, query, **kwargs):
        query = str(query or "").strip()
        if not query:
            raise ValueError("query is required")

        request = Request(
            self.ENDPOINT,
            headers={
                "Accept": "application/json",
                "User-Agent": "Xyfuss-God-Mode/1.0",
            },
            method="GET",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                if response.status != 200:
                    raise ValueError(
                        f"Arbeitnow returned HTTP {response.status}"
                    )
                raw = response.read(self.MAX_RESPONSE_BYTES + 1)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            self.last_status = "failed"
            raise ValueError(
                f"Arbeitnow feed request failed: {type(exc).__name__}"
            ) from exc

        if len(raw) > self.MAX_RESPONSE_BYTES:
            self.last_status = "response_too_large"
            raise ValueError("Arbeitnow response exceeded size limit")

        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.last_status = "invalid_response"
            raise ValueError("Arbeitnow returned invalid JSON") from exc

        jobs = payload.get("data", []) if isinstance(payload, dict) else []
        if not isinstance(jobs, list):
            self.last_status = "invalid_response"
            raise ValueError("Arbeitnow data field must be a list")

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

            score = 0
            for term in terms:
                if term in title_lower:
                    score += 2
                elif term in tags_text:
                    score += 1
                elif term in description.lower():
                    score += 1

            if terms and score < 2:
                continue

            if len(terms) >= 2:
                title_term_count = sum(
                    1 for term in terms
                    if term in title_lower
                )
                if title_term_count < 2:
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

        self.last_status = "success"
        return matches[:limit]

    def status(self):
        return {
            "version": self.VERSION,
            "provider": "arbeitnow",
            "status": self.last_status,
            "mode": "read_only_public_job_feed",
        }
