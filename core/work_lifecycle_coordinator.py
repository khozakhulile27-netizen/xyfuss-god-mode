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
    ):
        self.opportunity_intelligence = opportunity_intelligence
        self.approval_service = approval_service
        self.work_execution_coordinator = work_execution_coordinator
        self.work_delivery_verifier = work_delivery_verifier

    def request_execution(
        self,
        opportunity_id,
        reason="Approved work execution requires human approval.",
        risk="",
        inputs=None,
    ):
        """Create and notify a scoped approval request for an accepted opportunity."""
        opportunity = self._get_opportunity(opportunity_id)

        if opportunity.get("status") != "accepted":
            return {
                "status": "not_executable",
                "reason": "Opportunity must be accepted before execution approval.",
                "opportunity_id": opportunity_id,
            }

        self._validate_service_match(opportunity)

        if not isinstance(inputs, dict):
            inputs = {}

        approval = self.approval_service.create_request(
            action="execute_work",
            scope=f"Execute opportunity {opportunity_id}",
            reason=reason,
            risk=risk,
            opportunity_id=opportunity_id,
            metadata={"inputs": inputs},
        )

        notified = self.approval_service.notify_request(approval)

        return {
            "status": "approval_required",
            "opportunity_id": opportunity_id,
            "approval_id": approval["approval_id"],
            "notified": notified,
        }

    def execute_approved(self, opportunity_id, approval_id, inputs=None):
        """Execute one specifically approved opportunity and verify its delivery."""
        opportunity = self._get_opportunity(opportunity_id)

        if opportunity.get("status") != "accepted":
            return {
                "status": "not_executable",
                "reason": "Opportunity must be accepted before execution.",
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

        execution = self.work_execution_coordinator.execute(
            opportunity,
            approved=True,
            approval_id=approval_id,
            **approved_inputs,
        )

        if execution.get("status") != "completed":
            return {
                "status": "execution_failed",
                "opportunity_id": opportunity_id,
                "execution": execution,
            }

        verification = self.work_delivery_verifier.verify(
            opportunity,
            execution,
        )

        return {
            "status": "delivered",
            "opportunity_id": opportunity_id,
            "execution": execution,
            "verification": verification,
        }

    def _get_opportunity(self, opportunity_id):
        if not opportunity_id:
            raise ValueError("Opportunity ID is required.")

        opportunities = self.opportunity_intelligence.list_opportunities()

        for opportunity in opportunities:
            if opportunity.get("opportunity_id") == opportunity_id:
                return opportunity

        raise ValueError("Opportunity was not found.")

    @staticmethod
    def _validate_service_match(opportunity):
        metadata = opportunity.get("metadata")

        if not isinstance(metadata, dict):
            raise ValueError("Opportunity metadata is required.")

        service_match = metadata.get("service_match")

        if not isinstance(service_match, dict):
            raise ValueError("Opportunity service match is required.")

        if service_match.get("match") is not True:
            raise ValueError("Opportunity does not have a valid service match.")

        if not service_match.get("service"):
            raise ValueError("Matched service is required.")

        if not service_match.get("executor"):
            raise ValueError("Matched executor is required.")
