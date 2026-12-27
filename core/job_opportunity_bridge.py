"""Explicit bridge from discovered WorkHunter candidates to job tracking.

This adapter only creates a local "discovered" application record after a
job seeker has registered and consented. It never submits applications,
contacts employers, or marks a vacancy verified.
"""
from urllib.parse import urlparse


class JobOpportunityBridge:
    VERSION = "1.0"

    def __init__(self, job_seeker_registry, work_hunter):
        if job_seeker_registry is None:
            raise ValueError("job_seeker_registry is required.")
        if work_hunter is None:
            raise ValueError("work_hunter is required.")
        self.job_seeker_registry = job_seeker_registry
        self.work_hunter = work_hunter

    def _find_candidate(self, candidate_id):
        candidates = getattr(self.work_hunter, "candidates", [])
        for candidate in candidates:
            if isinstance(candidate, dict) and candidate.get("candidate_id") == candidate_id:
                return candidate
        return None

    def track_discovered_opportunity(self, job_seeker_id, candidate_id):
        """Track one known discovery; no external action or verification claim."""
        candidate_id = str(candidate_id or "").strip()
        if not candidate_id:
            raise ValueError("candidate_id is required.")

        candidate = self._find_candidate(candidate_id)
        if candidate is None:
            raise ValueError("Discovered work candidate was not found.")

        title = str(candidate.get("title") or "").strip()
        url = str(candidate.get("url") or "").strip()
        metadata = candidate.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        employer = str(
            metadata.get("company")
            or candidate.get("employer")
            or candidate.get("source")
            or ""
        ).strip()

        if not title:
            raise ValueError("Discovered candidate title is missing.")
        if not employer:
            raise ValueError("Discovered candidate source/employer is missing.")

        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Discovered candidate must have a public HTTP(S) URL.")

        return self.job_seeker_registry.add_application(
            job_seeker_id=job_seeker_id,
            vacancy_id=candidate_id,
            employer=employer,
            role=title,
            vacancy_url=url,
        )

    def status(self):
        return {
            "version": self.VERSION,
            "status": "ready",
            "external_actions_enabled": False,
            "vacancy_verification_claimed": False,
            "no_matric_assessment_integrated": False,
        }
