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
    ):
        self.work_service_registry = work_service_registry
        self.service_registry = service_registry
        self.evidence_engine = evidence_engine
        self.last_execution = None

    def execute(
        self,
        opportunity,
        approved=False,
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

        result = {
            "status": "ready",
            "opportunity_id": opportunity_id,
            "service": service_name,
            "executor": executor_name,
            "inputs": inputs,
        }

        self.last_execution = result

        return result
