class AutonomousWorkMissionRunner:
    """Coordinate the investigation and qualification phase of a work mission."""

    def __init__(
        self,
        orchestrator,
        opportunity_intelligence,
    ):
        if orchestrator is None:
            raise ValueError("AutonomousWorkOrchestrator is required.")

        if opportunity_intelligence is None:
            raise ValueError(
                "OpportunityIntelligence is required."
            )

        self.orchestrator = orchestrator
        self.opportunity_intelligence = (
            opportunity_intelligence
        )

    @staticmethod
    def _supported_evidence(opportunity):
        evidence = opportunity.get("evidence")

        if not isinstance(evidence, list):
            evidence = []

        evidence_count = len(
            [
                item
                for item in evidence
                if isinstance(item, dict)
            ]
        )

        source = str(
            opportunity.get("source") or ""
        ).strip()

        url = str(
            opportunity.get("url") or ""
        ).strip()

        return {
            "status": (
                "supported"
                if source and url and evidence_count > 0
                else "insufficient"
            ),
            "evidence_count": evidence_count,
            "has_source": bool(source),
            "has_url": bool(url),
        }

    def prepare_mission(self, mission_id):
        """Prepare a qualified mission from its evidence-backed requirements."""

        mission = self.orchestrator.get_mission(
            mission_id
        )

        if mission is None:
            return {
                "status": "not_found",
                "mission_id": mission_id,
            }

        opportunity_id = mission.get(
            "opportunity_id"
        )

        opportunity = next(
            (
                item
                for item
                in self.opportunity_intelligence.list_opportunities()
                if item.get("opportunity_id")
                == opportunity_id
            ),
            None,
        )

        if opportunity is None:
            return {
                "status": "not_found",
                "mission": mission,
                "opportunity": None,
            }

        if mission.get("state") != "QUALIFIED":
            return {
                "status": "not_ready",
                "reason": "mission_not_qualified",
                "mission": mission,
                "opportunity": opportunity,
            }

        metadata = opportunity.get("metadata")

        if not isinstance(metadata, dict):
            return {
                "status": "blocked",
                "reason": "missing_opportunity_metadata",
                "mission": mission,
                "opportunity": opportunity,
            }

        requirement_specification = metadata.get(
            "requirement_specification"
        )

        if not isinstance(requirement_specification, dict):
            return {
                "status": "blocked",
                "reason": "missing_requirement_specification",
                "mission": mission,
                "opportunity": opportunity,
            }

        mission["mission_plan"] = {
            "opportunity_id": opportunity_id,
            "prepared_at": self.orchestrator._now(),
            "requirement_specification": requirement_specification,
        }

        mission = self.orchestrator.transition(
            mission["mission_id"],
            "MISSION_PREPARED",
            current_step="mission prepared",
            next_action="request approval",
        )

        self.orchestrator.save()

        return {
            "status": "prepared",
            "mission": mission,
            "opportunity": opportunity,
        }

    def investigate(self, mission_id):
        mission = self.orchestrator.get_mission(
            mission_id
        )

        if mission is None:
            return {
                "status": "not_found",
                "mission_id": mission_id,
            }

        opportunity_id = mission.get(
            "opportunity_id"
        )

        opportunity = next(
            (
                item
                for item
                in self.opportunity_intelligence.list_opportunities()
                if item.get("opportunity_id")
                == opportunity_id
            ),
            None,
        )

        if opportunity is None:
            return {
                "status": "not_found",
                "mission": mission,
                "opportunity": None,
            }

        if mission.get("state") != "DISCOVERED":
            return {
                "status": "not_ready",
                "reason": "mission_not_discovered",
                "mission": mission,
                "opportunity": opportunity,
            }

        mission = self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
            current_step="investigate opportunity",
            next_action="assess evidence",
        )

        mission = self.orchestrator.increment_attempt(
            mission["mission_id"]
        )

        evidence_assessment = (
            self._supported_evidence(opportunity)
        )

        if evidence_assessment["status"] != "supported":
            mission = self.orchestrator.transition(
                mission["mission_id"],
                "BLOCKED",
                current_step="investigation blocked",
                next_action="resolve insufficient evidence",
            )

            mission["blocker"] = (
                "insufficient_evidence"
            )
            mission["last_error"] = (
                "Opportunity evidence is insufficient."
            )

            self.orchestrator.save()

            return {
                "status": "blocked",
                "mission": mission,
                "opportunity": opportunity,
                "evidence_assessment": evidence_assessment,
            }

        opportunity = (
            self.opportunity_intelligence.update_status(
                opportunity_id,
                "qualified",
            )
        )

        mission = self.orchestrator.transition(
            mission["mission_id"],
            "QUALIFIED",
            current_step="opportunity qualified",
            next_action="prepare mission",
        )

        return {
            "status": "qualified",
            "mission": mission,
            "opportunity": opportunity,
            "evidence_assessment": evidence_assessment,
        }
