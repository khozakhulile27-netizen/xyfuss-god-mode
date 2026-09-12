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


class WorkExecutionCoordinator:

    VERSION = "1.0"

    def __init__(
        self,
        work_service_registry,
        service_registry,
        evidence_engine=None,
        approval_service=None,
    ):
        self.work_service_registry = work_service_registry
        self.service_registry = service_registry
        self.evidence_engine = evidence_engine
        self.approval_service = approval_service
        self.last_execution = None

    def execute(
        self,
        opportunity,
        approved=False,
        approval_id=None,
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

        if opportunity.get("status") != "accepted":
            return {
                "status": "not_executable",
                "reason": (
                    "Opportunity must have status "
                    "'accepted' before execution."
                ),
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

        if self.evidence_engine is not None:
            verification = (
                "verified"
                if isinstance(job_result, dict)
                and job_result.get("status") == "COMPLETED"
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
