class WorkLifecycleCoordinator:
    """
    Coordinates the controlled lifecycle of an accepted work opportunity.

    This component does not discover work or execute jobs itself. It connects
    the existing opportunity, approval, execution, and delivery-verification
    components while preserving their individual responsibilities.
    """

    VERSION = "1.0"

    def __init__(
        self,
        opportunity_intelligence,
        approval_service,
        work_execution_coordinator,
        work_delivery_verifier,
        client_requirement_verifier=None,
        work_service_registry=None,
        work_execution_policy=None,
        runtime_authorization=None,
        memory=None,
        client_delivery_service=None,
    ):
        self.opportunity_intelligence = opportunity_intelligence
        self.approval_service = approval_service
        self.work_execution_coordinator = work_execution_coordinator
        self.work_delivery_verifier = work_delivery_verifier
        self.client_requirement_verifier = client_requirement_verifier
        self.work_service_registry = work_service_registry
        self.work_execution_policy = work_execution_policy
        self.runtime_authorization = runtime_authorization
        self.memory = memory
        self.client_delivery_service = client_delivery_service

    @staticmethod
    def _is_bounty_opportunity(opportunity):
        """Identify bounty work from its preserved classification metadata."""
        if not isinstance(opportunity, dict):
            return False

        metadata = opportunity.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}

        classification = metadata.get("opportunity_type_classification")
        if not isinstance(classification, dict):
            classification = {}

        opportunity_type = (
            classification.get("opportunity_type")
            or metadata.get("opportunity_type")
            or opportunity.get("opportunity_type")
        )
        lane = metadata.get("work_hunter_lane") or opportunity.get("lane")

        return (
            str(opportunity_type or "").strip().lower() == "bounty"
            or str(lane or "").strip().lower() == "bounty"
        )

    @staticmethod
    def _bounty_execution_block(opportunity_id):
        return {
            "status": "not_executable",
            "reason": (
                "Bounty execution is disabled until a dedicated program-scope "
                "verifier and bounty-specific executor are configured."
            ),
            "opportunity_id": opportunity_id,
            "required_controls": [
                "verified_program_identity",
                "explicit_in_scope_targets",
                "permitted_testing_methods",
                "program_dates_and_disclosure_rules",
                "dedicated_bounty_executor",
                "human_execution_approval",
            ],
        }

    def request_execution(
        self,
        opportunity_id,
        reason="Approved work execution requires human approval.",
        risk="",
        inputs=None,
        mission_id=None,
    ):
        """Create and notify a scoped approval request for an accepted opportunity."""
        opportunity = self._get_opportunity(opportunity_id)

        if self._is_bounty_opportunity(opportunity):
            blocked = self._bounty_execution_block(opportunity_id)
            blocked["status"] = "blocked"
            return blocked

        if opportunity.get("status") != "accepted":
            return {
                "status": "not_executable",
                "reason": "Opportunity must be accepted before execution approval.",
                "opportunity_id": opportunity_id,
            }

        self._validate_service_match(opportunity)

        if not isinstance(inputs, dict):
            inputs = {}

        approval_metadata = {"inputs": inputs}
        if mission_id is not None:
            mission_id = str(mission_id).strip()
            if not mission_id:
                return {
                    "status": "blocked",
                    "reason": "mission_id_must_not_be_empty",
                    "opportunity_id": opportunity_id,
                }
            approval_metadata["mission_id"] = mission_id

        approval = self.approval_service.create_request(
            action="execute_work",
            scope=f"Execute opportunity {opportunity_id}",
            reason=reason,
            risk=risk,
            opportunity_id=opportunity_id,
            metadata=approval_metadata,
        )

        notified = self.approval_service.notify_request(approval)

        return {
            "status": "approval_required",
            "opportunity_id": opportunity_id,
            "approval_id": approval["approval_id"],
            "notified": notified,
        }

    def execute_automatic(self, opportunity_id, inputs=None):
        """
        Execute one opportunity through the automatic execution policy.

        Automatic execution is allowed only when the policy returns
        AUTO_EXECUTE and a bounded runtime authorization can be created.
        """
        opportunity = self._get_opportunity(opportunity_id)

        if self._is_bounty_opportunity(opportunity):
            return self._bounty_execution_block(opportunity_id)

        if opportunity.get("status") != "accepted":
            return {
                "status": "not_executable",
                "reason": (
                    "Opportunity must be accepted before automatic execution."
                ),
                "opportunity_id": opportunity_id,
            }

        self._validate_service_match(opportunity)

        if self.work_execution_policy is None:
            return {
                "status": "not_ready",
                "reason": "Work execution policy is not configured.",
                "opportunity_id": opportunity_id,
            }

        if self.runtime_authorization is None:
            return {
                "status": "not_ready",
                "reason": "Runtime authorization is not configured.",
                "opportunity_id": opportunity_id,
            }

        if not isinstance(inputs, dict):
            inputs = {}

        decision = self.work_execution_policy.decide(opportunity)

        if decision.get("decision") != self.work_execution_policy.AUTO_EXECUTE:
            return {
                "status": "approval_required",
                "reason": decision.get(
                    "reason",
                    "Automatic execution policy did not permit execution.",
                ),
                "opportunity_id": opportunity_id,
                "policy_decision": decision,
            }

        service_match = opportunity["metadata"]["service_match"]
        service = service_match["service"]
        executor = service_match["executor"]

        service_record = (
            self.work_execution_coordinator.work_service_registry.get(
                service
            )
        )

        if not isinstance(service_record, dict):
            return {
                "status": "not_executable",
                "reason": "Matched work service is not registered.",
                "opportunity_id": opportunity_id,
                "service": service,
            }

        risk_level = str(
            service_record.get("risk_level", "unknown")
        ).strip().lower()

        try:
            authorization = self.runtime_authorization.create(
                opportunity_id=opportunity_id,
                action="execute_work",
                service=service,
                executor=executor,
                inputs=inputs,
                risk_level=risk_level,
            )
        except ValueError as exc:
            return {
                "status": "approval_required",
                "reason": str(exc),
                "opportunity_id": opportunity_id,
                "service": service,
                "policy_decision": decision,
            }

        updated = self.opportunity_intelligence.update_status(
            opportunity_id,
            "working",
        )
        if updated is None:
            return {
                "status": "execution_failed",
                "reason": "Opportunity could not transition to working.",
                "opportunity_id": opportunity_id,
                "policy_decision": decision,
            }
        opportunity = updated

        execution = self.work_execution_coordinator.execute_runtime(
            token=authorization["token"],
            opportunity=opportunity,
            service=service,
            executor=executor,
            inputs=inputs,
        )

        if execution.get("status") != "completed":
            return {
                "status": "execution_failed",
                "opportunity_id": opportunity_id,
                "execution": execution,
                "policy_decision": decision,
            }

        requirement_verification = self._verify_client_requirements(
            opportunity,
            execution,
        )
        if requirement_verification.get("verified") is not True:
            return {
                "status": "client_requirements_not_verified",
                "opportunity_id": opportunity_id,
                "execution": execution,
                "client_requirement_verification": requirement_verification,
                "policy_decision": decision,
            }

        verification = self.work_delivery_verifier.verify(
            opportunity,
            execution,
        )

        return self._complete_customer_delivery(
            opportunity,
            execution,
            verification,
            policy_decision=decision,
        )

    def execute_approved(
        self, opportunity_id, approval_id, inputs=None, mission_id=None
    ):
        """Execute one specifically approved opportunity and verify its delivery."""
        opportunity = self._get_opportunity(opportunity_id)

        if self._is_bounty_opportunity(opportunity):
            return self._bounty_execution_block(opportunity_id)

        if opportunity.get("status") != "accepted":
            return {
                "status": "not_executable",
                "reason": "Opportunity must be accepted before execution.",
                "opportunity_id": opportunity_id,
            }

        metadata = opportunity.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}

        geographic_eligibility = str(
            metadata.get("geographic_eligibility") or ""
        ).strip().lower()

        if geographic_eligibility != "eligible":
            return {
                "status": "not_executable",
                "reason": (
                    "Geographic eligibility must be explicitly confirmed before "
                    "execution."
                ),
                "opportunity_id": opportunity_id,
            }

        self._validate_service_match(opportunity)

        if not isinstance(inputs, dict):
            inputs = {}

        approval = self.approval_service.get(approval_id)

        if not isinstance(approval, dict):
            return {
                "status": "approval_required",
                "reason": "Approval was not found.",
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        approval_metadata = approval.get("metadata")

        if not isinstance(approval_metadata, dict):
            return {
                "status": "approval_required",
                "reason": "Approval metadata is missing.",
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        approved_mission_id = str(
            approval_metadata.get("mission_id") or ""
        ).strip()
        requested_mission_id = str(mission_id or "").strip()

        # Mission-bound approvals cannot be used by another mission,
        # or through a call that omits the mission identity.
        if approved_mission_id or requested_mission_id:
            if (
                not approved_mission_id
                or not requested_mission_id
                or approved_mission_id != requested_mission_id
            ):
                return {
                    "status": "approval_required",
                    "reason": "Approval mission scope does not match.",
                    "opportunity_id": opportunity_id,
                    "approval_id": approval_id,
                }

        approved_inputs = approval_metadata.get("inputs")

        if not isinstance(approved_inputs, dict):
            return {
                "status": "approval_required",
                "reason": "Approved execution inputs are missing.",
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        if inputs != approved_inputs:
            return {
                "status": "approval_required",
                "reason": (
                    "Execution inputs do not match the inputs approved "
                    "for this opportunity."
                ),
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }


        approval_validator = getattr(self.approval_service, "validate", None)
        if not callable(approval_validator):
            return {
                "status": "approval_required",
                "reason": "Approval service cannot validate execution approvals.",
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        approval_validation = approval_validator(
            approval_id,
            action="execute_work",
            opportunity_id=opportunity_id,
        )
        if (
            not isinstance(approval_validation, dict)
            or approval_validation.get("valid") is not True
        ):
            reason = (
                approval_validation.get("reason", "Approval is invalid.")
                if isinstance(approval_validation, dict)
                else "Approval validation returned an invalid result."
            )
            return {
                "status": "approval_required",
                "reason": reason,
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
            }

        def mark_execution_started():
            updated = self.opportunity_intelligence.update_status(
                opportunity_id,
                "working",
            )
            if updated is None:
                return {
                    "started": False,
                    "reason": "Opportunity could not transition to working.",
                }

            opportunity.update(updated)
            return {"started": True}

        execution = self.work_execution_coordinator.execute(
            opportunity,
            approved=True,
            approval_id=approval_id,
            execution_started_callback=mark_execution_started,
            **approved_inputs,
        )

        if execution.get("status") != "completed":
            return {
                "status": "execution_failed",
                "opportunity_id": opportunity_id,
                "execution": execution,
            }

        requirement_verification = self._verify_client_requirements(
            opportunity,
            execution,
        )
        if requirement_verification.get("verified") is not True:
            return {
                "status": "client_requirements_not_verified",
                "opportunity_id": opportunity_id,
                "execution": execution,
                "client_requirement_verification": requirement_verification,
            }

        verification = self.work_delivery_verifier.verify(
            opportunity,
            execution,
        )

        return self._complete_customer_delivery(
            opportunity,
            execution,
            verification,
        )

    def _complete_customer_delivery(
        self, opportunity, execution, verification, policy_decision=None
    ):
        """Separate verified work from actual customer transmission.

        Without an explicitly configured delivery service and order-scoped
        customer consent, the work remains ready for delivery and is never
        described as having been sent to the customer.
        """
        opportunity_id = opportunity.get("opportunity_id")
        opportunity["status"] = "verified_ready_for_delivery"
        base = {
            "opportunity_id": opportunity_id,
            "execution": execution,
            "verification": verification,
        }
        if policy_decision is not None:
            base["policy_decision"] = policy_decision

        if self.client_delivery_service is None:
            return {
                **base,
                "status": "verified_ready_for_delivery",
                "reason": (
                    "Work passed verification, but no client delivery service "
                    "is configured. No customer email was sent."
                ),
                "learning": self.record_verified_outcome(
                    opportunity, verification
                ),
            }

        delivery = self.client_delivery_service.send_verified_deliverables(
            opportunity,
            verification,
        )
        delivery_status = delivery.get("status")
        if delivery_status != "sent":
            return {
                **base,
                "status": delivery_status or "delivery_failed",
                "delivery": delivery,
                "learning": self.record_verified_outcome(
                    opportunity, verification
                ),
            }

        opportunity_metadata = opportunity.setdefault("metadata", {})
        opportunity_metadata["customer_delivery_result"] = {
            "status": "sent",
            "recipient": delivery.get("recipient"),
            "attachment_count": delivery.get("attachment_count"),
            "attachments": delivery.get("attachments", []),
            "delivery_confirmation": delivery.get("delivery_confirmation"),
        }
        save_opportunities = getattr(
            self.opportunity_intelligence, "save", None
        )
        if callable(save_opportunities):
            save_opportunities()
        current_opportunity = next(
            (
                item
                for item in self.opportunity_intelligence.list_opportunities()
                if item.get("opportunity_id") == opportunity_id
            ),
            opportunity,
        )
        if current_opportunity.get("status") == "verified_ready_for_delivery":
            self.opportunity_intelligence.update_status(
                opportunity_id,
                "delivered",
            )
            opportunity["status"] = "delivered"
        else:
            # Preserve an already-recorded payment state; delivery is recorded
            # independently in customer_delivery_result metadata.
            opportunity["status"] = current_opportunity.get(
                "status", "verified_ready_for_delivery"
            )
        learning = self.record_verified_outcome(opportunity, verification)
        return {
            **base,
            "status": "sent_to_customer",
            "delivery": delivery,
            "learning": learning,
        }

    def _verify_client_requirements(self, opportunity, execution):
        """Verify the executed work against the client's requirements."""
        if self.client_requirement_verifier is None:
            return {
                "contract_version": "1.0",
                "verified": False,
                "status": "needs_clarification",
                "reason": "Client requirement verifier is not configured.",
                "opportunity_id": opportunity.get("opportunity_id"),
            }

        metadata = opportunity.get("metadata")
        if not isinstance(metadata, dict):
            return {
                "contract_version": "1.0",
                "verified": False,
                "status": "needs_clarification",
                "reason": "Client requirement metadata is missing.",
                "opportunity_id": opportunity.get("opportunity_id"),
            }

        requirement_specification = metadata.get(
            "requirement_specification"
        )
        if not isinstance(requirement_specification, dict):
            return {
                "contract_version": "1.0",
                "verified": False,
                "status": "needs_clarification",
                "reason": "Client requirement specification is missing.",
                "opportunity_id": opportunity.get("opportunity_id"),
            }

        return self.client_requirement_verifier.verify(
            opportunity,
            execution,
            requirement_specification,
        )

    def _get_opportunity(self, opportunity_id):
        if not opportunity_id:
            raise ValueError("Opportunity ID is required.")

        opportunities = self.opportunity_intelligence.list_opportunities()

        for opportunity in opportunities:
            if opportunity.get("opportunity_id") == opportunity_id:
                return opportunity

        raise ValueError("Opportunity was not found.")

    def record_verified_outcome(self, opportunity, verification):
        """Record a work outcome only after delivery has been verified."""
        if self.memory is None:
            return {
                "status": "learning_not_recorded",
                "reason": "Shared memory is not configured.",
            }

        if not isinstance(opportunity, dict):
            raise ValueError("Opportunity must be a dictionary.")

        if not isinstance(verification, dict):
            raise ValueError("Verification must be a dictionary.")

        if verification.get("verified") is not True:
            return {
                "status": "learning_not_recorded",
                "reason": "Delivery verification is not verified.",
                "opportunity_id": opportunity.get("opportunity_id"),
            }

        if opportunity.get("status") not in (
            "verified_ready_for_delivery",
            "delivered",
            "paid",
        ):
            return {
                "status": "learning_not_recorded",
                "reason": "Opportunity has not passed delivery verification.",
                "opportunity_id": opportunity.get("opportunity_id"),
            }

        opportunity_id = opportunity.get("opportunity_id")
        service = verification.get("service")

        outcome_status = opportunity.get("status")
        lesson = (
            f"Verified work outcome for opportunity {opportunity_id}: "
            f"service {service} passed delivery verification. "
            f"Customer transmission status: {outcome_status}."
        )

        record = self.memory.record_lesson(
            lesson=lesson,
            source="work_lifecycle_coordinator",
            context={
                "opportunity_id": opportunity_id,
                "service": service,
                "deliverables": verification.get("deliverables", []),
                "verification": verification.get("verification", []),
                "summary": verification.get("summary"),
                "outcome_status": outcome_status,
            },
            confidence="high",
            verified=True,
        )

        return {
            "status": "learning_recorded",
            "opportunity_id": opportunity_id,
            "record": record,
        }

    def _validate_service_match(self, opportunity):
        metadata = opportunity.get("metadata")

        if not isinstance(metadata, dict):
            raise ValueError("Opportunity metadata is required.")

        service_match = metadata.get("service_match")

        if not isinstance(service_match, dict):
            raise ValueError("Opportunity service match is required.")

        if service_match.get("match") is not True:
            raise ValueError("Opportunity does not have a valid service match.")

        service_name = service_match.get("service")

        if not service_name:
            raise ValueError("Matched service is required.")

        executor_name = service_match.get("executor")

        if not executor_name:
            raise ValueError("Matched executor is required.")

        if self.work_service_registry is None:
            raise ValueError("Work service registry is not configured.")

        service = self.work_service_registry.get(service_name)

        if not isinstance(service, dict):
            raise ValueError("Matched work service is not registered.")

        if service.get("status") != "available":
            raise ValueError("Matched work service is not available.")

        if service.get("executor") != executor_name:
            raise ValueError(
                "Registered work service executor does not match "
                "the opportunity service match."
            )
