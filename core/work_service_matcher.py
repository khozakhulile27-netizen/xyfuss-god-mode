class WorkServiceMatcher:

    """
    Match commercial opportunities to registered Xyfuss work services.

    This is a read-only matching layer.
    It does not accept, execute, deliver, or mark opportunities as paid.
    """

    def __init__(self, work_service_registry):
        if work_service_registry is None:
            raise ValueError(
                "WorkServiceRegistry is required."
            )

        self.work_service_registry = work_service_registry

    @staticmethod
    def _normalize_skills(skills):
        if not isinstance(skills, list):
            return []

        return {
            str(skill).strip().lower()
            for skill in skills
            if str(skill).strip()
        }

    def match_opportunity(self, opportunity):
        if not isinstance(opportunity, dict):
            raise ValueError(
                "Opportunity must be a dictionary."
            )

        required_skills = self._normalize_skills(
            opportunity.get("skills", [])
        )

        results = []

        for service in self.work_service_registry.list():

            if str(
                service.get("status", "available")
            ).lower() != "available":
                continue

            service_skills = self._normalize_skills(
                service.get("matching_skills", [])
            )

            matched_skills = sorted(
                required_skills.intersection(
                    service_skills
                )
            )

            missing_skills = sorted(
                required_skills - service_skills
            )

            coverage = (
                len(matched_skills) /
                len(required_skills)
                if required_skills
                else 0.0
            )

            results.append({
                "service": service.get("name", ""),
                "capability": service.get(
                    "capability",
                    ""
                ),
                "executor": service.get(
                    "executor",
                    ""
                ),
                "required_skills": sorted(
                    required_skills
                ),
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "coverage": round(
                    coverage,
                    4
                ),
                "risk_level": service.get(
                    "risk_level",
                    "unknown"
                ),
                "autonomy": service.get(
                    "autonomy",
                    "approval_required"
                ),
                "match": (
                    bool(required_skills)
                    and coverage == 1.0
                ),
            })

        return sorted(
            results,
            key=lambda item: (
                item["match"],
                item["coverage"]
            ),
            reverse=True
        )

    def best_match(self, opportunity):
        matches = self.match_opportunity(
            opportunity
        )

        for item in matches:
            if item["match"]:
                return item

        return None

    def status(self):
        services = self.work_service_registry.list()

        return {
            "available": True,
            "service_count": len(services),
            "services": [
                service.get("name", "")
                for service in services
            ],
        }
