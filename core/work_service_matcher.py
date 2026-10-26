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

    @staticmethod
    def _input_compatibility(opportunity, service):
        """Assess declared client inputs against a registered service contract.

        This is a semantic compatibility check only. It does not validate
        filesystem paths, execute work, consume approval, or authorize runtime
        execution.
        """
        metadata = opportunity.get("metadata")

        if not isinstance(metadata, dict):
            return {
                "status": "not_available",
                "required_inputs": [],
                "service_inputs": [],
                "compatible": True,
                "reason": "Requirement specification is not available.",
            }

        specification = metadata.get("requirement_specification")

        if not isinstance(specification, dict):
            return {
                "status": "not_available",
                "required_inputs": [],
                "service_inputs": [],
                "compatible": True,
                "reason": "Requirement specification is not available.",
            }

        required_inputs = specification.get("required_inputs") or []
        service_inputs = service.get("inputs") or []

        if not isinstance(required_inputs, list):
            required_inputs = []

        if not isinstance(service_inputs, list):
            service_inputs = []

        normalized_required = [
            str(item).strip().lower()
            for item in required_inputs
            if str(item).strip()
        ]
        normalized_service = [
            str(item).strip().lower()
            for item in service_inputs
            if str(item).strip()
        ]

        if not normalized_required:
            return {
                "status": "not_required",
                "required_inputs": [],
                "service_inputs": normalized_service,
                "compatible": True,
                "reason": "No client input requirements were identified.",
            }

        if not normalized_service:
            return {
                "status": "incompatible",
                "required_inputs": normalized_required,
                "service_inputs": [],
                "compatible": False,
                "reason": "Client input requirements exist but the service declares no inputs.",
            }

        unmatched = [
            item
            for item in normalized_required
            if not any(
                item == service_item
                for service_item in normalized_service
            )
        ]

        compatible = not unmatched

        return {
            "status": "compatible" if compatible else "incompatible",
            "required_inputs": normalized_required,
            "service_inputs": normalized_service,
            "unmatched_inputs": unmatched,
            "compatible": compatible,
            "reason": (
                "Declared client inputs are compatible with the service contract."
                if compatible
                else "One or more client input requirements are not covered by the service contract."
            ),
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

            input_compatibility = self._input_compatibility(
                opportunity,
                service,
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
                "input_compatibility": input_compatibility,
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
                "competence_status": "unverified",
                "competence_verified": False,
                "match": (
                    bool(required_skills)
                    and coverage == 1.0
                    and input_compatibility["compatible"]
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
