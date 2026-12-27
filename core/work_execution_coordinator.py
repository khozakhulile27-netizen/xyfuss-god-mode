"""
Controlled execution coordinator for approved Xyfuss work.

This layer orchestrates execution without replacing:
- OpportunityIntelligence
- TaskManager
- WorkServiceRegistry
- ServiceRegistry
- individual work executors
- EvidenceEngine

External acceptance, customer contact, spending, and payment actions
remain outside this coordinator unless explicitly approved and supported.
"""

from core.work_delivery_contract import WorkDeliveryContract
from core.work_execution_safety import is_bounty_opportunity, bounty_execution_block


class WorkExecutionCoordinator:

    VERSION = "1.0"

    def __init__(
        self,
        work_service_registry,
        service_registry,
        evidence_engine=None,
        approval_service=None,
        runtime_authorization=None,
    ):
        self.work_service_registry = work_service_registry
        self.service_registry = service_registry
        self.evidence_engine = evidence_engine
        self.approval_service = approval_service
        self.runtime_authorization = runtime_authorization
        self.last_execution = None

    @staticmethod
    def _execution_assessment_gate(opportunity):
        """Fail closed unless legitimacy and evidence assessments pass."""
        metadata = opportunity.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}

        legitimacy = opportunity.get("legitimacy_assessment")
        if not isinstance(legitimacy, dict):
            legitimacy = metadata.get("legitimacy_assessment")

        if not isinstance(legitimacy, dict):
            return {
                "status": "hold",
                "reason": "Legitimacy assessment is missing.",
            }

        if legitimacy.get("status") != "pass":
            return {
                "status": "approval_required",
                "reason": "Opportunity legitimacy has not passed.",
                "legitimacy_status": legitimacy.get("status"),
            }

        evidence = opportunity.get("evidence_assessment")
        if not isinstance(evidence, dict):
            evidence = metadata.get("evidence_assessment")

        if not isinstance(evidence, dict):
            return {
                "status": "hold",
                "reason": "Evidence assessment is missing.",
            }

        if evidence.get("status") != "supported":
            return {
                "status": "approval_required",
                "reason": "Evidence is not sufficiently supported.",
                "evidence_status": evidence.get("status"),
            }

        return None

    def authorize_runtime_execution(
        self,
        token,
        opportunity,
        service,
        executor,
        inputs,
    ):
        """
        Validate a bounded runtime authorization without executing work.

        This method does not replace human approval and does not execute
        the registered work service.
        """
        if self.runtime_authorization is None:
            return {
                "authorized": False,
                "reason": "Runtime authorization is not configured.",
            }

        if not isinstance(opportunity, dict):
            return {
                "authorized": False,
                "reason": "opportunity must be a dictionary.",
            }

        opportunity_id = str(
            opportunity.get("opportunity_id", "")
        ).strip()

        if is_bounty_opportunity(opportunity):
            blocked = bounty_execution_block(opportunity_id)
            return {
                "authorized": False,
                "status": blocked["status"],
                "reason": blocked["reason"],
                "opportunity_id": opportunity_id,
                "required_controls": blocked["required_controls"],
            }

        if not opportunity_id:
            return {
                "authorized": False,
                "reason": "opportunity_id is required.",
            }

        if opportunity.get("status") != "accepted":
            return {
                "authorized": False,
                "reason": (
                    "Opportunity must have status "
                    "'accepted' before runtime execution."
                ),
                "opportunity_id": opportunity_id,
            }

        assessment_gate = self._execution_assessment_gate(opportunity)

        if assessment_gate is not None:
            return {
                "authorized": False,
                "status": assessment_gate["status"],
                "reason": assessment_gate["reason"],
                "opportunity_id": opportunity_id,
            }

        result = self.runtime_authorization.validate(
            token=token,
            opportunity_id=opportunity_id,
            action="execute_work",
            service=service,
            executor=executor,
            inputs=inputs,
        )

        if not result.get("authorized"):
            return result

        return {
            "authorized": True,
            "authorization_id": result.get("authorization_id"),
            "opportunity_id": opportunity_id,
            "service": result.get("service"),
            "executor": result.get("executor"),
            "inputs": result.get("inputs"),
            "risk_level": result.get("risk_level"),
        }

    def execute_runtime(
        self,
        token,
        opportunity,
        service,
        executor,
        inputs,
    ):
        """
        Execute one accepted opportunity through a bounded runtime
        authorization.

        This path is separate from human approval and never treats
        runtime authorization as human approval.
        """
        authorization = self.authorize_runtime_execution(
            token=token,
            opportunity=opportunity,
            service=service,
            executor=executor,
            inputs=inputs,
        )

        if not authorization.get("authorized"):
            return {
                "status": "authorization_required",
                "reason": authorization.get(
                    "reason",
                    "Runtime authorization was not granted.",
                ),
                "opportunity_id": authorization.get(
                    "opportunity_id"
                ),
            }

        service_record = self.work_service_registry.get(service)

        if service_record is None:
            return {
                "status": "not_executable",
                "reason": (
                    f"Registered work service not found: {service}"
                ),
                "opportunity_id": authorization["opportunity_id"],
                "service": service,
            }

        if service_record.get("status") != "available":
            return {
                "status": "not_executable",
                "reason": (
                    f"Work service is not available: {service}"
                ),
                "opportunity_id": authorization["opportunity_id"],
                "service": service,
            }

        if service_record.get("executor") != executor:
            return {
                "status": "not_executable",
                "reason": (
                    "Runtime executor does not match "
                    "the currently registered service executor."
                ),
                "opportunity_id": authorization["opportunity_id"],
                "service": service,
                "expected_executor": service_record.get("executor"),
                "requested_executor": executor,
            }

        executor_instance = self.service_registry.get(executor)

        if executor_instance is None:
            return {
                "status": "not_executable",
                "reason": (
                    f"Executor is not registered: {executor}"
                ),
                "opportunity_id": authorization["opportunity_id"],
                "service": service,
                "executor": executor,
            }

        run_method = getattr(executor_instance, "run", None)

        if not callable(run_method):
            return {
                "status": "not_executable",
                "reason": (
                    "Registered executor does not provide "
                    f"a callable run method: {executor}"
                ),
                "opportunity_id": authorization["opportunity_id"],
                "service": service,
                "executor": executor,
            }

        consumed = self.runtime_authorization.consume(
            authorization["authorization_id"]
        )

        if not consumed.get("consumed"):
            return {
                "status": "authorization_required",
                "reason": consumed.get(
                    "reason",
                    "Runtime authorization could not be consumed.",
                ),
                "opportunity_id": authorization["opportunity_id"],
                "authorization_id": authorization[
                    "authorization_id"
                ],
            }

        execution = {
            "status": "started",
            "authorization_type": "runtime",
            "authorization_id": authorization[
                "authorization_id"
            ],
            "opportunity_id": authorization["opportunity_id"],
            "service": service,
            "executor": executor,
            "inputs": inputs,
        }
        self.last_execution = execution

        try:
            job_result = run_method(**inputs)

        except Exception as error:
            execution["status"] = "failed"
            execution["error"] = {
                "type": type(error).__name__,
                "message": str(error),
            }

            if self.evidence_engine is not None:
                self.evidence_engine.create_record(
                    source=executor,
                    observation=execution,
                    classification="result",
                    confidence="HIGH",
                    verification="unverified",
                    related_decision=authorization[
                        "opportunity_id"
                    ],
                )

            self.last_execution = execution
            raise

        execution["status"] = "completed"
        execution["result"] = job_result

        delivery_contract = WorkDeliveryContract.from_result(job_result)

        if self.evidence_engine is not None:
            verification = (
                "verified"
                if delivery_contract["execution_completed"]
                else "unverified"
            )
            self.evidence_engine.create_record(
                source=executor,
                observation=execution,
                classification="result",
                confidence="HIGH",
                verification=verification,
                related_decision=authorization[
                    "opportunity_id"
                ],
            )

        self.last_execution = execution
        return execution

    def execute(
        self,
        opportunity,
        approved=False,
        approval_id=None,
        execution_started_callback=None,
        **inputs,
    ):
        """
        Execute one already-accepted opportunity through its
        registered work service.

        Human approval is required before execution.
        """

        if not isinstance(opportunity, dict):
            raise ValueError(
                "opportunity must be a dictionary"
            )

        opportunity_id = str(
            opportunity.get("opportunity_id", "")
        ).strip()

        if not opportunity_id:
            raise ValueError(
                "opportunity_id is required"
            )

        if is_bounty_opportunity(opportunity):
            return bounty_execution_block(opportunity_id)

        if opportunity.get("status") not in {"accepted", "working"}:
            return {
                "status": "not_executable",
                "reason": (
                    "Opportunity must have status "
                    "'accepted' or 'working' before execution."
                ),
                "opportunity_id": opportunity_id,
            }

        assessment_gate = self._execution_assessment_gate(opportunity)

        if assessment_gate is not None:
            return {
                "status": assessment_gate["status"],
                "reason": assessment_gate["reason"],
                "opportunity_id": opportunity_id,
            }

        if approved is not True:
            return {
                "status": "approval_required",
                "reason": (
                    "Human approval is required "
                    "before execution."
                ),
                "opportunity_id": opportunity_id,
            }

        metadata = opportunity.get("metadata")

        if not isinstance(metadata, dict):
            return {
                "status": "not_executable",
                "reason": "Opportunity has no service match metadata.",
                "opportunity_id": opportunity_id,
            }

        geographic_eligibility = str(
            metadata.get("geographic_eligibility") or ""
        ).strip().lower()

        if geographic_eligibility != "eligible":
            return {
                "status": "not_executable",
                "reason": (
                    "Geographic eligibility must be explicitly confirmed "
                    "before execution."
                ),
                "opportunity_id": opportunity_id,
            }

        service_match = metadata.get("service_match")

        if not isinstance(service_match, dict):
            return {
                "status": "not_executable",
                "reason": "Service match is missing.",
                "opportunity_id": opportunity_id,
            }

        if service_match.get("match") is not True:
            return {
                "status": "not_executable",
                "reason": "Opportunity has no confirmed service match.",
                "opportunity_id": opportunity_id,
            }

        service_name = str(
            service_match.get("service", "")
        ).strip()

        executor_name = str(
            service_match.get("executor", "")
        ).strip()

        if not service_name:
            return {
                "status": "not_executable",
                "reason": "Matched service name is missing.",
                "opportunity_id": opportunity_id,
            }

        if not executor_name:
            return {
                "status": "not_executable",
                "reason": "Matched executor name is missing.",
                "opportunity_id": opportunity_id,
            }

        service = self.work_service_registry.get(
            service_name
        )

        if service is None:
            return {
                "status": "not_executable",
                "reason": (
                    f"Registered work service not found: "
                    f"{service_name}"
                ),
                "opportunity_id": opportunity_id,
                "service": service_name,
            }

        if service.get("status") != "available":
            return {
                "status": "not_executable",
                "reason": (
                    f"Work service is not available: "
                    f"{service_name}"
                ),
                "opportunity_id": opportunity_id,
                "service": service_name,
            }

        registered_executor = service.get("executor")

        if registered_executor != executor_name:
            return {
                "status": "not_executable",
                "reason": (
                    "Opportunity executor does not match "
                    "the currently registered service executor."
                ),
                "opportunity_id": opportunity_id,
                "service": service_name,
                "expected_executor": registered_executor,
                "requested_executor": executor_name,
            }

        executor = self.service_registry.get(
            executor_name
        )

        if executor is None:
            return {
                "status": "not_executable",
                "reason": (
                    f"Executor is not registered: "
                    f"{executor_name}"
                ),
                "opportunity_id": opportunity_id,
                "service": service_name,
                "executor": executor_name,
            }

        run_method = getattr(executor, "run", None)

        if not callable(run_method):
            return {
                "status": "not_executable",
                "reason": (
                    f"Registered executor does not provide "
                    f"a callable run method: {executor_name}"
                ),
                "opportunity_id": opportunity_id,
                "service": service_name,
                "executor": executor_name,
            }

        if self.approval_service is not None:
            if not approval_id:
                return {
                    "status": "approval_required",
                    "reason": (
                        "A structured approval request is required "
                        "before execution."
                    ),
                    "opportunity_id": opportunity_id,
                }

            approval_result = self.approval_service.consume(
                approval_id=approval_id,
                action="execute_work",
                opportunity_id=opportunity_id,
            )

            if not approval_result.get("consumed"):
                return {
                    "status": "approval_required",
                    "reason": approval_result.get(
                        "reason",
                        "Structured approval was not granted.",
                    ),
                    "opportunity_id": opportunity_id,
                    "approval_id": approval_id,
                }

        if execution_started_callback is not None:
            try:
                transition = execution_started_callback()
            except Exception as error:
                return {
                    "status": "execution_failed",
                    "reason": (
                        "Opportunity lifecycle transition failed: "
                        f"{type(error).__name__}: {error}"
                    ),
                    "opportunity_id": opportunity_id,
                    "approval_id": approval_id,
                    "approval_consumed": (
                        self.approval_service is not None
                    ),
                }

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
                    "opportunity_id": opportunity_id,
                    "approval_id": approval_id,
                    "approval_consumed": (
                        self.approval_service is not None
                    ),
                }

        execution = {
            "status": "started",
            "opportunity_id": opportunity_id,
            "service": service_name,
            "executor": executor_name,
            "inputs": inputs,
        }

        self.last_execution = execution

        try:
            job_result = run_method(**inputs)

        except Exception as error:
            execution["status"] = "failed"
            execution["error"] = {
                "type": type(error).__name__,
                "message": str(error),
            }

            if self.evidence_engine is not None:
                self.evidence_engine.create_record(
                    source=executor_name,
                    observation=execution,
                    classification="result",
                    confidence="HIGH",
                    verification="unverified",
                    related_decision=opportunity_id,
                )

            self.last_execution = execution
            raise

        execution["status"] = "completed"
        execution["result"] = job_result

        delivery_contract = WorkDeliveryContract.from_result(job_result)

        if self.evidence_engine is not None:
            verification = (
                "verified"
                if delivery_contract["execution_completed"]
                else "unverified"
            )
            self.evidence_engine.create_record(
                source=executor_name,
                observation=execution,
                classification="result",
                confidence="HIGH",
                verification=verification,
                related_decision=opportunity_id,
            )

        self.last_execution = execution

        return execution
