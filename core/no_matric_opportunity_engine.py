"""Fair, evidence-based matching for people without formal matric qualifications.

This component evaluates an already-discovered opportunity. It does not
search, apply, contact employers, make hiring decisions, or execute work.
"""


class NoMatricOpportunityEngine:
    """Explain whether a person can explore an opportunity and why."""

    VERSION = "1.0"

    EDUCATION_TERMS = (
        "matric",
        "grade 12",
        "national senior certificate",
        "nsc",
        "bachelor",
        "degree",
        "diploma",
        "nqf level",
        "certificate",
    )
    MANDATORY_MARKERS = (
        "required",
        "must have",
        "must hold",
        "essential",
        "compulsory",
        "minimum requirement",
        "minimum of",
    )
    NON_MANDATORY_MARKERS = (
        "preferred",
        "advantageous",
        "nice to have",
        "not required",
        "not essential",
        "optional",
    )

    @staticmethod
    def _text(value):
        return str(value or "").strip().lower()

    @classmethod
    def _is_mandatory(cls, requirement):
        if isinstance(requirement, dict):
            modality = cls._text(requirement.get("modality"))
            if modality in {"mandatory", "required", "compulsory"}:
                return True
            if modality in {"optional", "suggested", "preferred"}:
                return False
            statement = cls._text(
                requirement.get("statement")
                or requirement.get("text")
                or requirement.get("description")
            )
        else:
            statement = cls._text(requirement)

        if any(marker in statement for marker in cls.NON_MANDATORY_MARKERS):
            return False
        return any(marker in statement for marker in cls.MANDATORY_MARKERS)

    @classmethod
    def _education_requirements(cls, opportunity):
        metadata = opportunity.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        investigation = (
            opportunity.get("requirement_investigation")
            or metadata.get("requirement_investigation")
            or {}
        )
        if not isinstance(investigation, dict):
            investigation = {}

        requirements = []
        for source in (
            opportunity.get("requirements"),
            opportunity.get("mandatory_requirements"),
            investigation.get("mandatory"),
        ):
            if isinstance(source, list):
                requirements.extend(source)

        found = []
        for item in requirements:
            if not cls._is_mandatory(item):
                continue
            if isinstance(item, dict):
                dimension = cls._text(item.get("dimension"))
                statement = cls._text(
                    item.get("statement")
                    or item.get("text")
                    or item.get("description")
                )
                if dimension and dimension not in {
                    "education",
                    "education_level",
                    "qualification",
                    "qualifications",
                    "candidate_requirements",
                }:
                    continue
            else:
                statement = cls._text(item)

            if any(term in statement for term in cls.EDUCATION_TERMS):
                found.append(statement)

        # Some providers expose only a plain description. Treat it as a
        # mandatory gate only when both the education term and a mandatory
        # marker are explicitly present in the same text.
        description = cls._text(opportunity.get("description"))
        title = cls._text(opportunity.get("title"))
        combined = " ".join((title, description))
        if (
            any(term in combined for term in cls.EDUCATION_TERMS)
            and cls._is_mandatory(combined)
        ):
            found.append(combined)

        return sorted(set(found))

    @classmethod
    def _has_matric(cls, profile):
        if profile.get("has_matric") is True:
            return True
        education = cls._text(profile.get("education_level"))
        if education in {
            "matric",
            "grade 12",
            "nsc",
            "national senior certificate",
            "higher",
            "tertiary",
        }:
            return True
        qualifications = profile.get("qualifications", [])
        if isinstance(qualifications, list):
            return any(
                any(term in cls._text(item) for term in (
                    "matric", "grade 12", "national senior certificate", "nsc"
                ))
                for item in qualifications
            )
        return False

    @classmethod
    def _skills(cls, values):
        if not isinstance(values, list):
            return set()
        return {
            cls._text(value).replace("-", "_")
            for value in values
            if cls._text(value)
        }

    def assess(self, profile, opportunity):
        """Return a transparent assessment without making a hiring decision."""
        if not isinstance(profile, dict):
            raise ValueError("profile must be a dictionary")
        if not isinstance(opportunity, dict):
            raise ValueError("opportunity must be a dictionary")

        education_gates = self._education_requirements(opportunity)
        missing_education = []
        if education_gates and not self._has_matric(profile):
            missing_education = education_gates

        person_skills = self._skills(profile.get("skills"))
        required_skills = self._skills(opportunity.get("skills"))
        matched_skills = sorted(person_skills & required_skills)
        skill_gaps = sorted(required_skills - person_skills)

        if missing_education:
            status = "not_eligible"
            reason = (
                "The opportunity explicitly states a mandatory education "
                "requirement that is not shown in this profile."
            )
        else:
            status = "potential_match"
            reason = (
                "No explicit mandatory matric requirement was found. "
                "This is not a guarantee of selection or employment."
            )

        unknowns = []
        if not opportunity.get("requirements") and not opportunity.get(
            "mandatory_requirements"
        ):
            metadata = opportunity.get("metadata")
            investigation = (
                metadata.get("requirement_investigation", {})
                if isinstance(metadata, dict)
                else {}
            )
            if not isinstance(investigation, dict) or not investigation.get(
                "mandatory"
            ):
                unknowns.append("Full employer qualification requirements are not confirmed.")

        return {
            "engine": "NoMatricOpportunityEngine",
            "version": self.VERSION,
            "status": status,
            "reason": reason,
            "education_gate_evidence": missing_education,
            "matched_skills": matched_skills,
            "skill_gaps": skill_gaps,
            "unknowns": unknowns,
            "human_review_required": True,
            "application_or_contact_performed": False,
            "employment_guaranteed": False,
        }

    def status(self):
        return {
            "version": self.VERSION,
            "status": "ready",
            "purpose": "fair_opportunity_assessment",
            "mode": "standalone_assessment",
            "work_hunter_integration_enabled": False,
            "external_actions_enabled": False,
        }
