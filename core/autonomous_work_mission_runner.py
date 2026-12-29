class AutonomousWorkMissionRunner:
    """Coordinate the investigation and qualification phase of a work mission."""

    def __init__(
        self,
        orchestrator,
        opportunity_intelligence,
        approval_service,
        work_lifecycle_coordinator=None,
    ):
        if orchestrator is None:
            raise ValueError("AutonomousWorkOrchestrator is required.")

        if opportunity_intelligence is None:
            raise ValueError(
                "OpportunityIntelligence is required."
            )

        if approval_service is None:
            raise ValueError("ApprovalService is required.")

        self.orchestrator = orchestrator
        self.opportunity_intelligence = (
            opportunity_intelligence
        )
        self.approval_service = approval_service
        self.work_lifecycle_coordinator = work_lifecycle_coordinator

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

        mission = self.orchestrator.update_mission(
            mission["mission_id"],
            mission_plan={
                "opportunity_id": opportunity_id,
                "prepared_at": self.orchestrator._now(),
                "requirement_specification": requirement_specification,
            },
        )

        mission = self.orchestrator.transition(
            mission["mission_id"],
            "MISSION_PREPARED",
            current_step="mission prepared",
            next_action="request approval",
        )

        return {
            "status": "prepared",
            "mission": mission,
            "opportunity": opportunity,
        }

    def request_approval(self, mission_id):
        """Request human approval for a prepared work mission."""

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

        if mission.get("state") != "MISSION_PREPARED":
            return {
                "status": "not_ready",
                "reason": "mission_not_prepared",
                "mission": mission,
                "opportunity": opportunity,
            }

        approval = self.approval_service.create_request(
            action="authorize_work_mission",
            scope=f"work_mission:{mission_id}",
            reason=(
                "Authorize the prepared autonomous work mission "
                "for human review."
            ),
            risk=str(
                opportunity.get("metadata", {})
                .get("legitimacy_assessment", {})
                .get("risk_level", "")
            ),
            opportunity_id=opportunity_id,
            metadata={
                "mission_id": mission_id,
                "lane": mission.get("lane"),
                "mission_plan": mission.get(
                    "mission_plan", {}
                ),
            },
        )

        mission = self.orchestrator.update_mission(
            mission["mission_id"],
            approval_id=approval["approval_id"],
        )

        mission = self.orchestrator.transition(
            mission["mission_id"],
            "APPROVAL_PENDING",
            current_step="approval requested",
            next_action="await human approval",
        )

        notified = self.approval_service.notify_request(
            approval
        )

        return {
            "status": "approval_required",
            "mission": mission,
            "opportunity": opportunity,
            "approval_id": approval["approval_id"],
            "notified": notified,
        }

    def authorize_mission(self, mission_id):
        """Consume human approval and authorize a prepared work mission."""

        mission = self.orchestrator.get_mission(
            mission_id
        )

        if mission is None:
            return {
                "status": "not_found",
                "mission_id": mission_id,
            }

        if mission.get("state") != "APPROVAL_PENDING":
            return {
                "status": "not_ready",
                "reason": "mission_not_awaiting_approval",
                "mission": mission,
            }

        approval_id = str(
            mission.get("approval_id") or ""
        ).strip()

        if not approval_id:
            return {
                "status": "blocked",
                "reason": "missing_approval_id",
                "mission": mission,
            }

        approval = self.approval_service.get(
            approval_id
        )

        expected_scope = (
            f"work_mission:{mission['mission_id']}"
        )

        if approval is None:
            return {
                "status": "blocked",
                "reason": "approval_not_found",
                "mission": mission,
                "approval_id": approval_id,
            }

        if str(
            approval.get("scope") or ""
        ).strip() != expected_scope:
            return {
                "status": "blocked",
                "reason": "approval_scope_mismatch",
                "mission": mission,
                "approval_id": approval_id,
            }

        opportunity_id = str(
            mission.get("opportunity_id") or ""
        ).strip()

        approval_result = self.approval_service.consume(
            approval_id,
            action="authorize_work_mission",
            opportunity_id=opportunity_id,
        )

        if not approval_result.get("consumed"):
            return {
                "status": "blocked",
                "reason": approval_result.get(
                    "reason",
                    "approval_not_consumed",
                ),
                "mission": mission,
                "approval_id": approval_id,
            }

        mission = self.orchestrator.transition(
            mission["mission_id"],
            "AUTHORIZED",
            current_step="mission authorized",
            next_action="execute mission",
        )

        return {
            "status": "authorized",
            "mission": mission,
            "approval_id": approval_id,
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

            mission = self.orchestrator.update_mission(
                mission["mission_id"],
                blocker="insufficient_evidence",
                last_error="Opportunity evidence is insufficient.",
            )

            return {
                "status": "blocked",
                "mission": mission,
                "opportunity": opportunity,
                "evidence_assessment": evidence_assessment,
            }

        qualification = (
            opportunity.get("metadata", {}).get("qualification", {})
            if isinstance(opportunity.get("metadata"), dict)
            else {}
        )

        if qualification.get("qualified") is not True:
            mission = self.orchestrator.transition(
                mission["mission_id"],
                "BLOCKED",
                current_step="investigation blocked",
                next_action="resolve opportunity qualification",
            )
            mission = self.orchestrator.update_mission(
                mission["mission_id"],
                blocker="opportunity_not_qualified",
                last_error=qualification.get(
                    "reason",
                    "Opportunity qualification evidence is missing.",
                ),
            )

            return {
                "status": "blocked",
                "mission": mission,
                "opportunity": opportunity,
                "evidence_assessment": evidence_assessment,
                "qualification": qualification,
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

    def request_execution_approval(self, mission_id, inputs=None):
        """Request separate human approval to execute an authorized mission."""
        mission = self.orchestrator.get_mission(mission_id)

        if mission is None:
            return {"status": "not_found", "mission_id": mission_id}

        if mission.get("state") != "AUTHORIZED":
            return {
                "status": "not_ready",
                "reason": "mission_not_authorized",
                "mission": mission,
            }

        if self.work_lifecycle_coordinator is None:
            return {
                "status": "not_ready",
                "reason": "Work lifecycle coordinator is not connected.",
                "mission": mission,
            }

        if not isinstance(inputs, dict):
            return {
                "status": "blocked",
                "reason": "execution_inputs_must_be_a_dictionary",
                "mission": mission,
            }

        opportunity_id = str(mission.get("opportunity_id") or "").strip()
        if not opportunity_id:
            return {
                "status": "blocked",
                "reason": "missing_opportunity_id",
                "mission": mission,
            }

        opportunity = next(
            (
                item
                for item in self.opportunity_intelligence.list_opportunities()
                if item.get("opportunity_id") == opportunity_id
            ),
            None,
        )

        if opportunity is None:
            return {
                "status": "not_found",
                "reason": "opportunity_not_found",
                "mission": mission,
                "opportunity_id": opportunity_id,
            }

        if opportunity.get("status") != "accepted":
            return {
                "status": "blocked",
                "reason": "opportunity_must_already_be_accepted",
                "mission": mission,
                "opportunity": opportunity,
                "opportunity_id": opportunity_id,
            }

        metadata = opportunity.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
        legitimacy = metadata.get("legitimacy_assessment")
        if not isinstance(legitimacy, dict):
            legitimacy = {}

        result = self.work_lifecycle_coordinator.request_execution(
            opportunity_id=opportunity_id,
            inputs=inputs,
            mission_id=str(mission.get("mission_id") or mission_id).strip(),
            risk=str(legitimacy.get("risk_level") or ""),
            reason="Request human approval to execute an authorized work mission.",
        )

        if not isinstance(result, dict):
            result = {
                "status": "error",
                "reason": "Execution approval service returned an invalid result.",
            }

        return {
            "status": result.get("status", "unknown"),
            "mission": mission,
            "opportunity": opportunity,
            "opportunity_id": opportunity_id,
            "approval_id": result.get("approval_id"),
            "lifecycle_result": result,
        }

    def execute_authorized_mission(
        self, mission_id, inputs=None, approval_id=None
    ):
        """Execute an authorized mission only through its separate approval."""
        mission = self.orchestrator.get_mission(mission_id)

        if mission is None:
            return {"status": "not_found", "mission_id": mission_id}

        if mission.get("state") != "AUTHORIZED":
            return {
                "status": "not_ready",
                "reason": "mission_not_authorized",
                "mission": mission,
            }

        if self.work_lifecycle_coordinator is None:
            return {
                "status": "not_ready",
                "reason": "Work lifecycle coordinator is not connected.",
                "mission": mission,
            }

        opportunity_id = str(mission.get("opportunity_id") or "").strip()
        if not opportunity_id:
            return {
                "status": "blocked",
                "reason": "missing_opportunity_id",
                "mission": mission,
            }

        opportunity = next(
            (
                item
                for item in self.opportunity_intelligence.list_opportunities()
                if item.get("opportunity_id") == opportunity_id
            ),
            None,
        )

        if opportunity is None:
            return {
                "status": "not_found",
                "reason": "opportunity_not_found",
                "mission": mission,
                "opportunity_id": opportunity_id,
            }

        if opportunity.get("status") != "accepted":
            return {
                "status": "blocked",
                "reason": "opportunity_must_already_be_accepted",
                "mission": mission,
                "opportunity": opportunity,
                "opportunity_id": opportunity_id,
            }

        if not isinstance(inputs, dict):
            return {
                "status": "blocked",
                "reason": "execution_inputs_must_be_a_dictionary",
                "mission": mission,
                "opportunity_id": opportunity_id,
            }

        approval_id = str(approval_id or "").strip()
        if not approval_id:
            return {
                "status": "approval_required",
                "reason": "separate_execution_approval_id_required",
                "mission": mission,
                "opportunity": opportunity,
                "opportunity_id": opportunity_id,
            }

        bound_mission_id = str(mission.get("mission_id") or mission_id).strip()
        approval = self.approval_service.get(approval_id)
        if not isinstance(approval, dict):
            return {
                "status": "approval_required",
                "reason": "execution_approval_not_found",
                "mission": mission,
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        approval_metadata = approval.get("metadata")
        if not isinstance(approval_metadata, dict) or str(
            approval_metadata.get("mission_id") or ""
        ).strip() != bound_mission_id:
            return {
                "status": "approval_required",
                "reason": "execution_approval_mission_scope_mismatch",
                "mission": mission,
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        validator = getattr(self.approval_service, "validate", None)
        if not callable(validator):
            return {
                "status": "approval_required",
                "reason": "approval_service_cannot_validate_execution",
                "mission": mission,
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }
        validation = validator(
            approval_id,
            action="execute_work",
            opportunity_id=opportunity_id,
        )
        if not isinstance(validation, dict) or validation.get("valid") is not True:
            return {
                "status": "approval_required",
                "reason": (
                    validation.get("reason", "execution_approval_invalid")
                    if isinstance(validation, dict)
                    else "execution_approval_invalid"
                ),
                "mission": mission,
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        mission = self.orchestrator.transition(
            bound_mission_id,
            "EXECUTING",
            current_step="approved execution started",
            next_action="execute and verify deliverables",
        )
        try:
            lifecycle_result = self.work_lifecycle_coordinator.execute_approved(
                opportunity_id=opportunity_id,
                approval_id=approval_id,
                inputs=inputs,
                mission_id=bound_mission_id,
            )
        except Exception as error:
            self.orchestrator.update_mission(
                bound_mission_id,
                last_error=f"{type(error).__name__}: {error}",
                blocker="execution_exception_requires_inspection",
            )
            mission = self.orchestrator.transition(
                bound_mission_id,
                "RECOVERING",
                current_step="execution interrupted by error",
                next_action="inspect execution evidence before retry",
            )
            return {
                "status": "execution_failed",
                "reason": str(error),
                "mission": mission,
                "opportunity": opportunity,
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        if not isinstance(lifecycle_result, dict):
            lifecycle_result = {
                "status": "error",
                "reason": "Work lifecycle returned an invalid result.",
            }

        lifecycle_status = lifecycle_result.get("status", "unknown")
        if lifecycle_status in {"verified_ready_for_delivery", "sent_to_customer"}:
            mission = self.orchestrator.transition(
                bound_mission_id,
                "VERIFYING",
                current_step="execution completed; validating delivery evidence",
                next_action="record verified deliverables",
            )
            verification = lifecycle_result.get("verification")
            deliverables = (
                verification.get("deliverables")
                if isinstance(verification, dict)
                else None
            )
            delivery_evidence = {
                "verified": isinstance(verification, dict)
                and verification.get("verified") is True,
                "deliverables": deliverables,
                "verification": verification,
            }
            if not delivery_evidence["verified"] or not deliverables:
                self.orchestrator.update_mission(
                    bound_mission_id,
                    blocker="delivery_verification_evidence_missing",
                    last_error="Lifecycle result did not contain verified deliverables.",
                )
                mission = self.orchestrator.transition(
                    bound_mission_id,
                    "BLOCKED",
                    current_step="delivery verification evidence missing",
                    next_action="inspect verifier output",
                )
                lifecycle_status = "delivery_evidence_missing"
            else:
                mission = self.orchestrator.transition(
                    bound_mission_id,
                    "DELIVERED",
                    current_step="deliverables verified",
                    next_action="await customer acceptance or payment workflow",
                    evidence=delivery_evidence,
                )
        elif lifecycle_status == "execution_failed":
            self.orchestrator.update_mission(
                bound_mission_id,
                last_error=lifecycle_result.get("reason", "Execution failed."),
                blocker="execution_failed_requires_inspection",
            )
            mission = self.orchestrator.transition(
                bound_mission_id,
                "RECOVERING",
                current_step="execution failed",
                next_action="inspect execution evidence before retry",
            )
        else:
            self.orchestrator.update_mission(
                bound_mission_id,
                blocker=lifecycle_status,
                last_error=lifecycle_result.get("reason", "Lifecycle did not verify delivery."),
            )
            mission = self.orchestrator.transition(
                bound_mission_id,
                "BLOCKED",
                current_step="lifecycle blocked before verified delivery",
                next_action="review blocker and required evidence",
            )

        return {
            "status": lifecycle_status,
            "mission": mission,
            "opportunity": opportunity,
            "opportunity_id": opportunity_id,
            "approval_id": approval_id,
            "lifecycle_result": lifecycle_result,
        }
