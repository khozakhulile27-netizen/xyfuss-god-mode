import unittest

from core.work_lifecycle_coordinator import WorkLifecycleCoordinator


class FakeOpportunityIntelligence:
    def __init__(self, opportunity):
        self.opportunity = opportunity

    def list_opportunities(self):
        return [self.opportunity]


class FakeApprovalService:
    def __init__(self):
        self.approvals = {}
        self.consumed = []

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

    def consume(self, approval_id, action, opportunity_id=""):
        self.consumed.append(
            {
                "approval_id": approval_id,
                "action": action,
                "opportunity_id": opportunity_id,
            }
        )
        return {
            "consumed": True,
            "approval_id": approval_id,
            "action": action,
            "opportunity_id": opportunity_id,
        }


class FakeWorkExecutionCoordinator:
    def __init__(self):
        self.calls = []

    def execute(self, opportunity, approved=False, approval_id=None, **inputs):
        self.calls.append(
            {
                "opportunity_id": opportunity["opportunity_id"],
                "approved": approved,
                "approval_id": approval_id,
                "inputs": inputs,
            }
        )
        return {
            "status": "completed",
            "opportunity_id": opportunity["opportunity_id"],
            "inputs": inputs,
        }


class FakeWorkDeliveryVerifier:
    def verify(self, opportunity, execution):
        return {
            "status": "verified",
            "opportunity_id": opportunity["opportunity_id"],
        }


class TestWorkLifecycleCoordinator(unittest.TestCase):
    def setUp(self):
        self.opportunity = {
            "opportunity_id": "opp_test_001",
            "status": "accepted",
            "metadata": {
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "data_job_orchestrator",
                }
            },
        }

        self.opportunity_intelligence = FakeOpportunityIntelligence(
            self.opportunity
        )
        self.approval_service = FakeApprovalService()
        self.execution_coordinator = FakeWorkExecutionCoordinator()
        self.delivery_verifier = FakeWorkDeliveryVerifier()

        self.coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.execution_coordinator,
            work_delivery_verifier=self.delivery_verifier,
        )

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

        self.assertEqual(result["status"], "delivered")
        self.assertEqual(
            self.execution_coordinator.calls[0]["inputs"],
            {"input_path": "approved.csv"},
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


if __name__ == "__main__":
    unittest.main()
