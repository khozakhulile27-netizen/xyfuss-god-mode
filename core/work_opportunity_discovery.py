import re
from datetime import datetime

from core.work_opportunity_lane_classifier import WorkOpportunityLaneClassifier
from core.work_requirement_investigator import WorkRequirementInvestigator


class WorkOpportunityDiscovery:
    """
    Controlled bridge between public opportunity URLs and WorkHunter.

    Responsibilities:
    - accept explicit public opportunity URLs
    - collect pages through GlobalCollector
    - extract bounded text
    - classify application/direct indicators
    - build WorkHunter candidates

    This layer does not apply for work, accept contracts,
    contact external parties, spend money, or register opportunities.
    """

    VERSION = 1

    APPLICATION_PATTERNS = (
        r"\bapply\b",
        r"\bapplication\b",
        r"\bsubmit (?:your )?application\b",
        r"\bjob application\b",
        r"\bapply now\b",
    )

    DIRECT_PATTERNS = (
        r"\bcontact us\b",
        r"\bcontact me\b",
        r"\brequest a quote\b",
        r"\bget a quote\b",
        r"\bhire\b",
        r"\bfreelance\b",
        r"\bcontract\b",
        r"\bproject\b",
        r"\bservice\b",
    )

    def __init__(
        self,
        collector,
        work_hunter,
        evidence_engine=None,
        lane_classifier=None,
        requirement_investigator=None,
    ):
        if collector is None:
            raise ValueError("collector is required.")
        if work_hunter is None:
            raise ValueError("work_hunter is required.")

        self.collector = collector
        self.work_hunter = work_hunter
        self.evidence_engine = evidence_engine
        self.lane_classifier = (
            lane_classifier
            if lane_classifier is not None
            else WorkOpportunityLaneClassifier()
        )
        self.requirement_investigator = (
            requirement_investigator
            if requirement_investigator is not None
            else WorkRequirementInvestigator()
        )
        self.discoveries = []
        self.last_discovery = None

    @staticmethod
    def _text(value, default=""):
        if value is None:
            return default
        return str(value).strip()

    @staticmethod
    def _match_patterns(text, patterns):
        lowered = str(text or "").lower()
        return any(
            re.search(pattern, lowered, flags=re.IGNORECASE)
            for pattern in patterns
        )

    @staticmethod
    def _canonical_skills_from_classification(classification):
        if not isinstance(classification, dict):
            return []

        evidence = classification.get("evidence", {})
        if not isinstance(evidence, dict):
            return []

        capability_matches = evidence.get("xyfuss_capability", [])
        if not isinstance(capability_matches, list):
            return []

        skill_map = {
            "data cleaning": "data_cleaning",
            "data cleansing": "data_cleaning",
            "dataset cleaning": "data_cleaning",
            "dataset cleansing": "data_cleaning",
            "data validation": "data_validation",
            "data verification": "data_validation",
            "dataset validation": "data_validation",
            "data reconciliation": "data_validation",
            "data quality": "data_quality",
            "data analysis": "data_analysis",
        }

        return sorted(
            {
                skill_map[match]
                for match in capability_matches
                if match in skill_map
            }
        )

    def classify_application_mode(self, text):
        """
        Classify only from observable page language.

        This does not prove that an opportunity actually requires
        or avoids an application.
        """
        application = self._match_patterns(
            text,
            self.APPLICATION_PATTERNS,
        )
        direct = self._match_patterns(
            text,
            self.DIRECT_PATTERNS,
        )

        if application and direct:
            mode = "mixed_or_unclear"
        elif application:
            mode = "application"
        elif direct:
            mode = "direct_or_no_application"
        else:
            mode = "unknown"

        return {
            "mode": mode,
            "application_indicator": application,
            "direct_indicator": direct,
        }

    def classify_availability(self, text):
        """
        Classify observable availability language from a public page.

        This is evidence-based heuristic classification only. It does
        not prove that an opportunity is currently open, legitimate,
        eligible, or still accepting work.
        """
        lowered = str(text or "").lower()

        closed_patterns = (
            r"\bclosed\b",
            r"\bno longer accepting\b",
            r"\bapplications? (?:are|is) closed\b",
            r"\bnot accepting applications\b",
        )

        expired_patterns = (
            r"\bexpired\b",
            r"\bdeadline (?:has )?passed\b",
            r"\bclosing date (?:has )?passed\b",
        )

        open_patterns = (
            r"\bopen\b",
            r"\bcurrently accepting\b",
            r"\baccepting applications\b",
            r"\bapplications? (?:are|is) open\b",
            r"\bnow accepting\b",
        )

        def matches(patterns):
            return any(
                re.search(pattern, lowered, flags=re.IGNORECASE)
                for pattern in patterns
            )

        closed = matches(closed_patterns)
        expired = matches(expired_patterns)
        open_status = matches(open_patterns)

        if expired:
            status = "expired"
        elif closed:
            status = "closed"
        elif open_status:
            status = "open"
        else:
            status = "unknown"

        return {
            "status": status,
            "open_indicator": open_status,
            "closed_indicator": closed,
            "expired_indicator": expired,
        }

    def discover_url(
        self,
        url,
        lane=None,
        title=None,
        source_name="public_web",
        source_type="web",
        category=None,
        skills=None,
        estimated_amount=0,
        currency="ZAR",
        metadata=None,
    ):
        """
        Collect one explicit public URL and turn it into a WorkHunter
        candidate.

        The URL must be supplied by the caller. This method does not
        perform search-engine discovery.
        """
        url = self._text(url)
        if not url:
            raise ValueError("URL is required.")

        title = self._text(title)
        if not title:
            raise ValueError("title is required.")

        lane = self._text(lane).lower() if lane is not None else None
        if lane is not None and lane not in self.work_hunter.VALID_LANES:
            raise ValueError(
                "lane must be commerce, coding, or xyfuss_capability"
            )

        observation = self.collector.collect_url(
            url=url,
            source_name=source_name,
            source_type=source_type,
        )

        if not observation.get("content_available"):
            result = {
                "status": "collection_failed",
                "url": url,
                "observation": observation,
                "created_at": datetime.now().isoformat(),
            }
            self.discoveries.append(result)
            self.last_discovery = result
            return result

        extracted = self.collector.extract_text(
            observation,
            observation.get("content", b""),
        )

        cleaned = self.collector.clean_extracted_text(extracted)

        text = cleaned.get("text", "")

        classification_input = {
            "title": title,
            "description": text[:3000],
            "category": category,
            "skills": skills if isinstance(skills, list) else [],
        }

        observed_classification = self.lane_classifier.classify(
            classification_input
        )

        if lane is None:
            lane_classification = observed_classification
            lane = lane_classification["lane"]
        else:
            lane_classification = {
                "lane": lane,
                "confidence": "provider_supplied",
                "evidence": ["Explicit lane supplied by caller."],
                "scores": {},
            }

        application_mode = self.classify_application_mode(text)
        availability = self.classify_availability(text)

        if self.evidence_engine is not None:
            self.evidence_engine.create_record(
                source=source_name,
                observation=(
                    f"Public opportunity page collected: {title}"
                ),
                classification="observation",
                confidence="LOW",
                supporting_evidence={
                    "url": url,
                    "source_type": source_type,
                    "retrieval": observation.get(
                        "retrieval",
                        {},
                    ),
                    "extracted_text": text[:3000],
                },
                verification="unverified",
            )

        evidence = [
            {
                "type": "public_source",
                "source": source_name,
                "url": url,
                "description": (
                    "Public page collected by GlobalCollector."
                ),
            }
        ]

        normalized_skills = (
            skills
            if isinstance(skills, list) and skills
            else self._canonical_skills_from_classification(
                observed_classification
            )
        )

        requirement_specification = self.requirement_investigator.investigate(
            request=text[:5000],
            source=source_name,
            url=url,
            metadata={
                "request_type": "public_job_page",
                "title": title,
                "lane": lane,
                "category": category or lane,
            },
        )

        candidate = {
            "lane": lane,
            "title": title,
            "source": source_name,
            "description": text[:3000],
            "url": url,
            "estimated_amount": estimated_amount,
            "currency": currency,
            "category": category or lane,
            "skills": normalized_skills,
            "evidence": evidence,
            "metadata": {
                "lane_classification": lane_classification,
            "requirement_specification": requirement_specification,
                "application_mode": application_mode["mode"],
                "application_indicator": application_mode[
                    "application_indicator"
                ],
                "direct_indicator": application_mode[
                    "direct_indicator"
                ],
                "availability_status": availability["status"],
                "availability_open_indicator": availability[
                    "open_indicator"
                ],
                "availability_closed_indicator": availability[
                    "closed_indicator"
                ],
                "availability_expired_indicator": availability[
                    "expired_indicator"
                ],
                "discovered_at": datetime.now().isoformat(),
                **(
                    metadata
                    if isinstance(metadata, dict)
                    else {}
                ),
            },
        }

        if lane == "unknown":
            result = {
                "status": "lane_unclassified",
                "candidate": candidate,
                "observation": {
                    "retrieval": observation.get("retrieval", {}),
                    "source": observation.get("source", {}),
                },
                "application_mode": application_mode,
                "availability": availability,
                "created_at": datetime.now().isoformat(),
            }

            self.discoveries.append(result)
            self.last_discovery = result
            return result

        work_candidate = self.work_hunter.hunt_candidate(candidate)

        result = {
            "status": "candidate_created",
            "candidate": work_candidate,
            "observation": {
                "retrieval": observation.get("retrieval", {}),
                "source": observation.get("source", {}),
            },
            "application_mode": application_mode,
            "availability": availability,
            "created_at": datetime.now().isoformat(),
        }

        self.discoveries.append(result)
        self.last_discovery = result

        return result

    def status(self):
        return {
            "version": self.VERSION,
            "discoveries": len(self.discoveries),
            "has_last_discovery": self.last_discovery is not None,
        }
