import unittest

from core.work_lifecycle_coordinator import WorkLifecycleCoordinator


class FakeOpportunityIntelligence:
    def __init__(self, opportunity):
        self.opportunity = opportunity
        self.status_updates = []

    def list_opportunities(self):
        return [self.opportunity]

    def update_status(self, opportunity_id, status):
        if opportunity_id != self.opportunity["opportunity_id"]:
            return None
        self.status_updates.append(status)
        self.opportunity["status"] = status
        return self.opportunity


class FakeApprovalService:
    def __init__(self):
        self.approvals = {}
        self.consumed = []
        self.consume_result = {"consumed": True}

    def create_request(
        self,
        action,
        scope,
        reason="",
        risk="",
        opportunity_id="",
        metadata=None,
    ):
        approval = {
            "approval_id": "approval_test_001",
            "action": action,
            "scope": scope,
            "reason": reason,
            "risk": risk,
            "opportunity_id": opportunity_id,
            "metadata": metadata or {},
            "status": "awaiting_approval",
            "approved": False,
        }
        self.approvals[approval["approval_id"]] = approval
        return dict(approval)

    def notify_request(self, approval):
        return True

    def get(self, approval_id):
        return self.approvals.get(approval_id)

    def validate(self, approval_id, action, opportunity_id=""):
        approval = self.approvals.get(approval_id)
        if not isinstance(approval, dict):
            return {"valid": False, "reason": "Approval was not found."}
        if approval.get("status") != "approved" or approval.get("approved") is not True:
            return {"valid": False, "reason": "Approval is not approved."}
        if approval.get("action") != action:
            return {"valid": False, "reason": "Approval action does not match."}
        if approval.get("opportunity_id") != opportunity_id:
            return {"valid": False, "reason": "Approval opportunity scope does not match."}
        return {"valid": True, "approval_id": approval_id}

    def consume(self, approval_id, action, opportunity_id=""):
        self.consumed.append(
            {
                "approval_id": approval_id,
                "action": action,
                "opportunity_id": opportunity_id,
            }
        )
        return {
            **self.consume_result,
            "approval_id": approval_id,
            "action": action,
            "opportunity_id": opportunity_id,
        }


class FakeWorkServiceRegistry:
    def get(self, service):
        return {
            "name": service,
            "status": "available",
            "executor": "data_job_orchestrator",
            "risk_level": "low",
        }


class FakeWorkExecutionCoordinator:
    def __init__(self, approval_service=None):
        self.calls = []
        self.approval_service = approval_service

    def execute(
        self,
        opportunity,
        approved=False,
        approval_id=None,
        execution_started_callback=None,
        **inputs,
    ):
        self.calls.append(
            {
                "opportunity_id": opportunity["opportunity_id"],
                "approved": approved,
                "approval_id": approval_id,
                "inputs": inputs,
            }
        )
        if self.approval_service is not None and approval_id is not None:
            consumption = self.approval_service.consume(
                approval_id,
                action="execute_work",
                opportunity_id=opportunity["opportunity_id"],
            )
            if not consumption.get("consumed"):
                return {
                    "status": "approval_required",
                    "reason": consumption.get(
                        "reason", "Structured approval was not granted."
                    ),
                    "opportunity_id": opportunity["opportunity_id"],
                    "approval_id": approval_id,
                }
        if execution_started_callback is not None:
            transition = execution_started_callback()
            if (
                not isinstance(transition, dict)
                or transition.get("started") is not True
            ):
                reason = (
                    transition.get(
                        "reason",
                        "Opportunity could not transition to working.",
                    )
                    if isinstance(transition, dict)
                    else "Lifecycle callback did not confirm execution start."
                )
                return {
                    "status": "execution_failed",
                    "reason": reason,
                    "opportunity_id": opportunity["opportunity_id"],
                    "approval_id": approval_id,
                }

        return {
            "status": "completed",
            "opportunity_id": opportunity["opportunity_id"],
            "inputs": inputs,
        }


class FakeClientRequirementVerifier:
    def __init__(self, status="satisfied", verified=True):
        self.status = status
        self.verified = verified
        self.calls = []

    def verify(self, opportunity, execution, requirement_specification):
        self.calls.append(
            {
                "opportunity_id": opportunity["opportunity_id"],
                "execution": execution,
                "requirement_specification": requirement_specification,
            }
        )
        return {
            "contract_version": "1.0",
            "verified": self.verified,
            "status": self.status,
            "opportunity_id": opportunity["opportunity_id"],
            "checks": {},
        }


class FakeWorkDeliveryVerifier:
    def __init__(self, opportunity_intelligence):
        self.opportunity_intelligence = opportunity_intelligence
        self.calls = []

    def verify(self, opportunity, execution):
        self.calls.append(
            {
                "opportunity_id": opportunity["opportunity_id"],
                "execution": execution,
            }
        )
        self.opportunity_intelligence.update_status(
            opportunity["opportunity_id"],
            "verified_ready_for_delivery",
        )
        opportunity["status"] = "verified_ready_for_delivery"
        return {
            "status": "verified",
            "verified": True,
            "opportunity_id": opportunity["opportunity_id"],
            "service": opportunity["metadata"]["service_match"]["service"],
            "deliverables": ["cleaned dataset", "data quality report"],
            "verification": ["validation", "quality scoring"],
            "summary": "Verified data quality delivery.",
        }


class FakeClientDeliveryService:
    def __init__(self, result=None):
        self.calls = []
        self.result = result or {
            "status": "sent",
            "opportunity_id": "opp_test_001",
            "recipient": "customer@example.com",
            "attachment_count": 1,
            "attachments": ["result.csv"],
            "delivery_confirmation": "smtp_server_accepted_message_not_mailbox_receipt",
        }

    def send_verified_deliverables(self, opportunity, verification):
        self.calls.append({
            "opportunity_id": opportunity.get("opportunity_id"),
            "verification": verification,
        })
        return dict(self.result)


class FakeMemory:
    def __init__(self):
        self.lessons = []

    def record_lesson(
        self,
        lesson,
        source="xyfuss",
        context=None,
        confidence="medium",
        verified=False,
    ):
        record = {
            "lesson": lesson,
            "source": source,
            "context": context or {},
            "confidence": confidence,
            "verified": verified,
        }
        self.lessons.append(record)
        return record


class TestWorkLifecycleCoordinator(unittest.TestCase):
    def setUp(self):
        self.opportunity = {
            "opportunity_id": "opp_test_001",
            "status": "accepted",
            "metadata": {
                "geographic_eligibility": "eligible",
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "data_job_orchestrator",
                },
                "requirement_specification": {
                    "contract_version": "1.0",
                    "original_request": "Complete the accepted data quality work.",
                    "requested_tasks": [],
                    "required_inputs": [],
                    "required_deliverables": [],
                    "output_format": [],
                    "constraints": [],
                    "client_instructions": [],
                    "acceptance_criteria": [],
                    "deadline": None,
                    "payment_terms": {},
                    "unknowns": [],
                    "client_questions": [],
                    "evidence": [],
                    "confidence": "high",
                    "investigation_status": "sufficient_for_scope_review",
                }
            },
        }

        self.opportunity_intelligence = FakeOpportunityIntelligence(
            self.opportunity
        )
        self.approval_service = FakeApprovalService()
        self.work_service_registry = FakeWorkServiceRegistry()
        self.execution_coordinator = FakeWorkExecutionCoordinator(
            approval_service=self.approval_service
        )
        self.delivery_verifier = FakeWorkDeliveryVerifier(
            self.opportunity_intelligence
        )
        self.client_requirement_verifier = FakeClientRequirementVerifier()

        self.coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            client_requirement_verifier=self.client_requirement_verifier,
            work_service_registry=self.work_service_registry,
        )

    def test_bounty_cannot_request_execution_approval(self):
        self.opportunity["metadata"]["opportunity_type_classification"] = {
            "opportunity_type": "bounty",
            "confidence": "high",
        }

        result = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"target": "unverified"},
        )

        self.assertEqual(result["status"], "blocked")
        self.assertIn("dedicated program-scope verifier", result["reason"])
        self.assertEqual(self.approval_service.approvals, {})
        self.assertEqual(self.opportunity_intelligence.status_updates, [])

    def test_bounty_cannot_execute_automatically(self):
        self.opportunity["metadata"]["opportunity_type_classification"] = {
            "opportunity_type": "bounty",
            "confidence": "high",
        }

        class AllowingPolicy:
            AUTO_EXECUTE = "AUTO_EXECUTE"

            def decide(self, opportunity):
                return {"decision": self.AUTO_EXECUTE}

        class RuntimeAuthorization:
            def __init__(self):
                self.create_calls = []

            def create(self, **kwargs):
                self.create_calls.append(kwargs)
                return {"token": "must-not-be-created"}

        runtime_authorization = RuntimeAuthorization()
        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_execution_policy=AllowingPolicy(),
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.execute_automatic(
            opportunity_id="opp_test_001",
            inputs={"target": "unverified"},
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertIn("bounty-specific executor", result["reason"])
        self.assertEqual(runtime_authorization.create_calls, [])
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.opportunity_intelligence.status_updates, [])

    def test_bounty_cannot_execute_with_generic_approval(self):
        self.opportunity["metadata"]["opportunity_type_classification"] = {
            "opportunity_type": "bounty",
            "confidence": "high",
        }

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"target": "unverified"},
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertIn("program-scope verifier", result["reason"])
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.opportunity_intelligence.status_updates, [])

    def test_failed_client_requirements_block_delivery(self):
        self.client_requirement_verifier.status = "failed"
        self.client_requirement_verifier.verified = False

        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "failed-requirements.csv"},
        )

        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "failed-requirements.csv"},
        )

        self.assertEqual(
            result["status"],
            "client_requirements_not_verified",
        )
        self.assertEqual(
            result["client_requirement_verification"]["status"],
            "failed",
        )
        self.assertEqual(
            len(self.delivery_verifier.calls),
            0,
        )
        self.assertNotEqual(
            self.opportunity["status"],
            "delivered",
        )

    def test_unclear_client_requirements_block_delivery(self):
        self.client_requirement_verifier.status = "needs_clarification"
        self.client_requirement_verifier.verified = False

        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "unclear-requirements.csv"},
        )

        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "unclear-requirements.csv"},
        )

        self.assertEqual(
            result["status"],
            "client_requirements_not_verified",
        )
        self.assertEqual(
            result["client_requirement_verification"]["status"],
            "needs_clarification",
        )
        self.assertEqual(
            len(self.delivery_verifier.calls),
            0,
        )
        self.assertNotEqual(
            self.opportunity["status"],
            "delivered",
        )

    def test_record_verified_outcome_records_only_verified_delivery(self):
        memory = FakeMemory()
        self.coordinator.memory = memory
        self.opportunity["status"] = "delivered"

        verification = {
            "verified": True,
            "opportunity_id": "opp_test_001",
            "service": "data_quality",
            "deliverables": ["cleaned dataset", "data quality report"],
            "verification": ["validation", "quality scoring"],
            "summary": "Verified data quality delivery.",
        }

        result = self.coordinator.record_verified_outcome(
            self.opportunity,
            verification,
        )

        self.assertEqual(result["status"], "learning_recorded")
        self.assertEqual(len(memory.lessons), 1)
        self.assertTrue(memory.lessons[0]["verified"])
        self.assertEqual(
            memory.lessons[0]["context"]["opportunity_id"],
            "opp_test_001",
        )


    def test_automatic_execution_requires_policy_permission(self):
        class DenyingPolicy:
            AUTO_EXECUTE = "AUTO_EXECUTE"

            def decide(self, opportunity):
                return {
                    "decision": "APPROVAL_REQUIRED",
                    "reason": "Automatic execution is disabled.",
                }

        class FakeRuntimeAuthorization:
            def __init__(self):
                self.create_calls = []

            def create(self, **kwargs):
                self.create_calls.append(kwargs)
                return {"token": "should_not_be_created"}

        self.execution_coordinator.work_service_registry = type(
            "FakeRegistry",
            (),
            {
                "get": lambda self, service: {
                    "name": service,
                    "risk_level": "low",
                }
            },
        )()

        runtime_authorization = FakeRuntimeAuthorization()

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=self.work_service_registry,
            work_execution_policy=DenyingPolicy(),
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.execute_automatic(
            opportunity_id="opp_test_001",
            inputs={"input_path": "automatic.csv"},
        )

        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(runtime_authorization.create_calls, [])
        self.assertEqual(self.execution_coordinator.calls, [])

    def test_automatic_execution_uses_bounded_runtime_authorization(self):
        class AllowingPolicy:
            AUTO_EXECUTE = "AUTO_EXECUTE"

            def decide(self, opportunity):
                return {
                    "decision": self.AUTO_EXECUTE,
                    "reason": "Policy permits bounded automatic execution.",
                }

        class FakeRuntimeAuthorization:
            def __init__(self):
                self.create_calls = []

            def create(self, **kwargs):
                self.create_calls.append(kwargs)
                return {"token": "runtime-token-001"}

        class RuntimeExecutionCoordinator(FakeWorkExecutionCoordinator):
            def __init__(self):
                super().__init__()
                self.work_service_registry = type(
                    "FakeRegistry",
                    (),
                    {
                        "get": lambda self, service: {
                            "name": service,
                            "risk_level": "low",
                        }
                    },
                )()

            def execute_runtime(
                self,
                token,
                opportunity,
                service,
                executor,
                inputs,
            ):
                self.calls.append(
                    {
                        "token": token,
                        "opportunity_id": opportunity["opportunity_id"],
                        "service": service,
                        "executor": executor,
                        "inputs": inputs,
                    }
                )
                return {
                    "status": "completed",
                    "opportunity_id": opportunity["opportunity_id"],
                    "inputs": inputs,
                }

        execution_coordinator = RuntimeExecutionCoordinator()
        runtime_authorization = FakeRuntimeAuthorization()
        memory = FakeMemory()

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            client_requirement_verifier=self.client_requirement_verifier,
            work_service_registry=self.work_service_registry,
            work_execution_policy=AllowingPolicy(),
            runtime_authorization=runtime_authorization,
            memory=memory,
            client_delivery_service=FakeClientDeliveryService(),
        )

        result = coordinator.execute_automatic(
            opportunity_id="opp_test_001",
            inputs={"input_path": "automatic.csv"},
        )

        self.assertEqual(result["status"], "sent_to_customer")
        self.assertEqual(
            self.opportunity_intelligence.status_updates,
            ["working", "verified_ready_for_delivery", "delivered"],
        )
        self.assertEqual(len(runtime_authorization.create_calls), 1)
        self.assertEqual(
            runtime_authorization.create_calls[0]["opportunity_id"],
            "opp_test_001",
        )
        self.assertEqual(
            runtime_authorization.create_calls[0]["action"],
            "execute_work",
        )
        self.assertEqual(
            runtime_authorization.create_calls[0]["service"],
            "data_quality",
        )
        self.assertEqual(
            runtime_authorization.create_calls[0]["executor"],
            "data_job_orchestrator",
        )
        self.assertEqual(
            execution_coordinator.calls[0]["token"],
            "runtime-token-001",
        )
        self.assertEqual(
            execution_coordinator.calls[0]["inputs"],
            {"input_path": "automatic.csv"},
        )
        self.assertEqual(
            result["verification"]["status"],
            "verified",
        )
        self.assertEqual(result["learning"]["status"], "learning_recorded")
        self.assertEqual(len(memory.lessons), 1)
        self.assertTrue(memory.lessons[0]["verified"])
        self.assertEqual(
            memory.lessons[0]["context"]["opportunity_id"],
            "opp_test_001",
        )


    def test_ineligible_opportunity_cannot_start_execution(self):
        self.opportunity["metadata"]["geographic_eligibility"] = "ineligible"

        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "ineligible.csv"},
        )
        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "ineligible.csv"},
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertEqual(
            result["reason"],
            "Geographic eligibility must be explicitly confirmed before ""execution.",
        )
        self.assertEqual(self.opportunity["status"], "accepted")
        self.assertEqual(self.opportunity_intelligence.status_updates, [])
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.approval_service.consumed, [])

    def test_unknown_geographic_eligibility_cannot_start_execution(self):
        self.opportunity["metadata"]["geographic_eligibility"] = "unknown"

        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "unknown-geography.csv"},
        )
        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "unknown-geography.csv"},
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertEqual(self.opportunity["status"], "accepted")
        self.assertEqual(self.opportunity_intelligence.status_updates, [])
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.approval_service.consumed, [])

    def test_missing_geographic_eligibility_cannot_start_execution(self):
        self.opportunity["metadata"].pop("geographic_eligibility", None)

        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "missing-geography.csv"},
        )
        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "missing-geography.csv"},
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertEqual(self.opportunity["status"], "accepted")
        self.assertEqual(self.opportunity_intelligence.status_updates, [])
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.approval_service.consumed, [])

    def test_invalid_geographic_eligibility_cannot_start_execution(self):
        self.opportunity["metadata"]["geographic_eligibility"] = "maybe"

        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "invalid-geography.csv"},
        )
        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "invalid-geography.csv"},
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertEqual(self.opportunity["status"], "accepted")
        self.assertEqual(self.opportunity_intelligence.status_updates, [])
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.approval_service.consumed, [])

    def test_pending_approval_cannot_start_execution(self):
        self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "approved.csv"},
        )

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "approved.csv"},
        )

        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(self.opportunity_intelligence.status_updates, [])
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.approval_service.consumed, [])

    def test_failed_approval_consumption_does_not_leave_working_status(self):
        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "approved.csv"},
        )
        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True
        self.approval_service.consume_result = {
            "consumed": False,
            "reason": "Approval could not be consumed.",
        }

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "approved.csv"},
        )

        self.assertNotEqual(result["status"], "delivered")
        self.assertEqual(self.opportunity["status"], "accepted")
        self.assertEqual(self.delivery_verifier.calls, [])

    def test_matching_approved_inputs_execute_and_verify(self):
        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "approved.csv"},
        )

        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "approved.csv"},
        )

        self.assertEqual(result["status"], "verified_ready_for_delivery")
        self.assertEqual(
            self.opportunity_intelligence.status_updates,
            ["working", "verified_ready_for_delivery"],
        )
        self.assertEqual(
            self.execution_coordinator.calls[0]["inputs"],
            {"input_path": "approved.csv"},
        )
        self.assertEqual(
            self.approval_service.consumed,
            [
                {
                    "approval_id": "approval_test_001",
                    "action": "execute_work",
                    "opportunity_id": "opp_test_001",
                }
            ],
        )
        self.assertEqual(
            result["verification"]["status"],
            "verified",
        )


    def test_approved_inputs_must_match_execution_inputs(self):
        request = self.coordinator.request_execution(
            opportunity_id="opp_test_001",
            inputs={"input_path": "approved.csv"},
        )

        self.assertEqual(request["status"], "approval_required")

        approval = self.approval_service.get("approval_test_001")
        approval["status"] = "approved"
        approval["approved"] = True

        result = self.coordinator.execute_approved(
            opportunity_id="opp_test_001",
            approval_id="approval_test_001",
            inputs={"input_path": "different.csv"},
        )

        self.assertNotEqual(result["status"], "delivered")
        self.assertEqual(self.execution_coordinator.calls, [])
        self.assertEqual(self.approval_service.consumed, [])


    def test_execution_rejects_unregistered_service(self):
        class EmptyRegistry:
            def get(self, service):
                return None

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=EmptyRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Matched work service is not registered.",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "unregistered.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])


    def test_execution_rejects_unavailable_service(self):
        class UnavailableRegistry:
            def get(self, service):
                return {
                    "name": service,
                    "status": "disabled",
                    "executor": "data_job_orchestrator",
                }

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=UnavailableRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Matched work service is not available.",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "unavailable.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])


    def test_execution_rejects_registered_executor_mismatch(self):
        class MismatchedExecutorRegistry:
            def get(self, service):
                return {
                    "name": service,
                    "status": "available",
                    "executor": "different_executor",
                }

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=MismatchedExecutorRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Registered work service executor does not match",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "mismatch.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])


    def test_execution_rejects_unregistered_service(self):
        class EmptyRegistry:
            def get(self, service):
                return None

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=EmptyRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Matched work service is not registered.",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "unregistered.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])

    def test_execution_rejects_unavailable_service(self):
        class UnavailableRegistry:
            def get(self, service):
                return {
                    "name": service,
                    "status": "disabled",
                    "executor": "data_job_orchestrator",
                }

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=UnavailableRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Matched work service is not available.",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "unavailable.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])

    def test_execution_rejects_registered_executor_mismatch(self):
        class MismatchedExecutorRegistry:
            def get(self, service):
                return {
                    "name": service,
                    "status": "available",
                    "executor": "different_executor",
                }

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=MismatchedExecutorRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Registered work service executor does not match",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "mismatch.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])


    def test_execution_rejects_unregistered_service(self):
        class EmptyRegistry:
            def get(self, service):
                return None

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=EmptyRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Matched work service is not registered.",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "unregistered.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])

    def test_execution_rejects_unavailable_service(self):
        class UnavailableRegistry:
            def get(self, service):
                return {
                    "name": service,
                    "status": "disabled",
                    "executor": "data_job_orchestrator",
                }

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=UnavailableRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Matched work service is not available.",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "unavailable.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])

    def test_execution_rejects_registered_executor_mismatch(self):
        class MismatchedExecutorRegistry:
            def get(self, service):
                return {
                    "name": service,
                    "status": "available",
                    "executor": "different_executor",
                }

        coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
            work_service_registry=MismatchedExecutorRegistry(),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Registered work service executor does not match",
        ):
            coordinator.request_execution(
                opportunity_id="opp_test_001",
                inputs={"input_path": "mismatch.csv"},
            )

        self.assertEqual(self.execution_coordinator.calls, [])


if __name__ == "__main__":
    unittest.main()
