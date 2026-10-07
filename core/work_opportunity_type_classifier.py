import re


class WorkOpportunityTypeClassifier:
    """
    Classify the kind of work being offered from observable opportunity evidence.

    This component only classifies observed evidence. It does not search,
    collect, qualify, accept, contact, execute, or register work.
    """

    VERSION = 1

    FREELANCE_PROJECT = "freelance_project"
    EMPLOYMENT = "employment"
    CONTRACT = "contract"
    GIG_MICROTASK = "gig_microtask"
    BOUNTY = "bounty"
    COMPETITION = "competition"
    OTHER_LEGITIMATE_WORK = "other_legitimate_work"
    UNKNOWN = "unknown"

    VALID_TYPES = {
        FREELANCE_PROJECT,
        EMPLOYMENT,
        CONTRACT,
        GIG_MICROTASK,
        BOUNTY,
        COMPETITION,
        OTHER_LEGITIMATE_WORK,
        UNKNOWN,
    }

    EMPLOYMENT_TERMS = {
        "full-time",
        "full time",
        "part-time",
        "part time",
        "permanent",
        "employee",
        "employment",
        "employer",
        "hiring",
        "vacancy",
        "vacancies",
        "job opening",
        "job openings",
        "career opportunity",
        "career opportunities",
        "join our team",
        "salary",
        "benefits",
        "annual leave",
        "job title",
        "work location",
        "position",
    }

    FREELANCE_TERMS = {
        "freelance project",
        "freelance",
        "freelancer",
        "freelancing",
        "client project",
        "project-based",
        "project based",
        "fixed-price project",
        "fixed price project",
        "submit a proposal",
        "proposals",
    }

    CONTRACT_TERMS = {
        "contractor",
        "contractual",
        "contract position",
        "contract role",
        "contract work",
        "independent contractor",
        "contract-to-hire",
        "contract to hire",
    }

    GIG_TERMS = {
        "gig",
        "microtask",
        "microtasks",
        "small task",
        "small tasks",
        "task-based",
        "task based",
        "per task",
        "per task payment",
        "piecework",
        "quick task",
        "quick tasks",
    }

    BOUNTY_TERMS = {
        "bounty",
        "bug bounty",
        "reward for finding",
        "reward for a bug",
        "reward for fixing",
        "cash reward",
        "security bounty",
    }

    OTHER_WORK_TERMS = {
        "paid work",
        "paid position",
        "paid opportunity",
        "work opportunity",
        "work available",
        "data entry work",
        "data-entry work",
        "temporary work",
        "casual work",
        "apply now",
        "how to apply",
        "contact to apply",
    }

    COMPETITION_TERMS = {
        "competition",
        "contest",
        "challenge",
        "hackathon",
        "coding challenge",
        "data science competition",
        "prize pool",
        "prize",
        "winner",
        "judging",
        "judged",
        "submission deadline",
    }

    @staticmethod
    def _text(value):
        if value is None:
            return ""
        return str(value).strip().lower()

    @classmethod
    def _combined_text(cls, opportunity):
        if not isinstance(opportunity, dict):
            return ""

        parts = [
            opportunity.get("title"),
            opportunity.get("description"),
            opportunity.get("category"),
            opportunity.get("content"),
        ]

        metadata = opportunity.get("metadata", {})
        if isinstance(metadata, dict):
            parts.extend(
                [
                    metadata.get("content"),
                    metadata.get("provider_description"),
                ]
            )

            requirement_specification = metadata.get(
                "requirement_specification"
            )
            if isinstance(requirement_specification, dict):
                parts.extend(
                    [
                        requirement_specification.get("original_request"),
                        requirement_specification.get("workload"),
                    ]
                )

        skills = opportunity.get("skills", [])
        if isinstance(skills, list):
            parts.extend(skills)

        return " ".join(
            cls._text(part)
            for part in parts
            if cls._text(part)
        )

    @staticmethod
    def _matches(text, terms):
        return sorted(
            term
            for term in terms
            if term in text
        )

    @classmethod
    def classify(cls, opportunity):
        """
        Classify an opportunity using observable evidence.

        Employment has explicit precedence over generic project language.
        More specific opportunity types also take precedence over the generic
        other-legitimate-work fallback.

        Ambiguous or weak evidence returns UNKNOWN.
        """
        text = cls._combined_text(opportunity)

        if not text:
            return {
                "opportunity_type": cls.UNKNOWN,
                "confidence": "low",
                "evidence": {},
                "scores": {},
            }

        matches = {
            cls.EMPLOYMENT: cls._matches(
                text,
                cls.EMPLOYMENT_TERMS,
            ),
            cls.FREELANCE_PROJECT: cls._matches(
                text,
                cls.FREELANCE_TERMS,
            ),
            cls.CONTRACT: cls._matches(
                text,
                cls.CONTRACT_TERMS,
            ),
            cls.GIG_MICROTASK: cls._matches(
                text,
                cls.GIG_TERMS,
            ),
            cls.BOUNTY: cls._matches(
                text,
                cls.BOUNTY_TERMS,
            ),
            cls.COMPETITION: cls._matches(
                text,
                cls.COMPETITION_TERMS,
            ),
        }

        scores = {
            opportunity_type: len(values)
            for opportunity_type, values in matches.items()
        }

        # Strong contract evidence must override generic employment
        # vocabulary such as "position" or "work location".
        strong_contract_matches = [
            match
            for match in matches[cls.CONTRACT]
            if match not in {"contract position", "contract role"}
        ]

        strong_employment_matches = [
            match
            for match in matches[cls.EMPLOYMENT]
            if match not in {"position", "job title", "work location"}
        ]

        if strong_contract_matches:
            opportunity_type = cls.CONTRACT
            confidence = (
                "high"
                if len(strong_contract_matches) >= 2
                else "medium"
            )
        elif strong_employment_matches:
            opportunity_type = cls.EMPLOYMENT
            confidence = (
                "high"
                if len(strong_employment_matches) >= 2
                else "medium"
            )
        else:
            ordered = sorted(
                scores.items(),
                key=lambda item: item[1],
                reverse=True,
            )

            best_type, best_score = ordered[0]
            second_score = ordered[1][1]

            if best_score == 0:
                other_matches = cls._matches(
                    text,
                    cls.OTHER_WORK_TERMS,
                )

                if other_matches:
                    opportunity_type = cls.OTHER_LEGITIMATE_WORK
                    confidence = (
                        "medium"
                        if len(other_matches) >= 2
                        else "low"
                    )
                    matches[cls.OTHER_LEGITIMATE_WORK] = (
                        other_matches
                    )
                    scores[cls.OTHER_LEGITIMATE_WORK] = (
                        len(other_matches)
                    )
                else:
                    opportunity_type = cls.UNKNOWN
                    confidence = "low"
            elif best_score == second_score:
                opportunity_type = cls.UNKNOWN
                confidence = "low"
            elif best_score == 1:
                opportunity_type = best_type
                confidence = "low"
            else:
                opportunity_type = best_type
                confidence = "medium"

        return {
            "opportunity_type": opportunity_type,
            "confidence": confidence,
            "evidence": matches,
            "scores": scores,
        }

    def status(self):
        return {
            "version": self.VERSION,
            "status": "ready",
            "opportunity_types": sorted(self.VALID_TYPES),
        }
