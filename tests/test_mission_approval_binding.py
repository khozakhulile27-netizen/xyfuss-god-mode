import os
import tempfile
import unittest

from core.approval_service import ApprovalService
from core.autonomous_work_mission_runner import AutonomousWorkMissionRunner
from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator
from core.opportunity_intelligence import OpportunityIntelligence
from core.work_lifecycle_coordinator import WorkLifecycleCoordinator


class CapturingApprovalService(ApprovalService):
    """Use real approval validation while retaining the test token."""

    def __init__(self, file_path):
        super().__init__(file_path=file_path)
        self.test_token = None

    def create_request(self, *args, **kwargs):
        approval = super().create_request(*args, **kwargs)
        self.test_token = approval.get("token")
        return approval


class FakeWorkServiceRegistry:
    def get(self, service_name):
        if service_name != "data_quality":
            return None

        return {
            "name": service_name,
            "status": "available",
            "executor": "data_job_orchestrator",
            "risk_level": "low",
        }


class FakeExecutionCoordinator:
    """Record execution attempts without performing real work."""

    def __init__(self, approval_service):
        self.approval_service = approval_service
        self.calls = []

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
                "approval_id": approval_id,
                "inputs": inputs,
            }
        )

        if not approved or not approval_id:
            return {"status": "approval_required"}

        consumption = self.approval_service.consume(
            approval_id,
            action="execute_work",
            opportunity_id=opportunity["opportunity_id"],
        )

        if not consumption.get("consumed"):
            return {"status": "approval_required"}

        if callable(execution_started_callback):
            started = execution_started_callback()
            if not isinstance(started, dict) or not started.get("started"):
                return {"status": "execution_failed"}

        return {
            "status": "completed",
            "test_only": True,
            "output_path": "test-only-output.txt",
        }


class FakeClientRequirementVerifier:
    def verify(self, opportunity, execution, requirement_specification):
        return {
            "verified": True,
            "status": "verified",
            "test_only": True,
            "deliverables": {"test_output": "test-only-output.txt"},
        }


class FakeDeliveryVerifier:
    def verify(self, opportunity, execution):
        return {
            "verified": True,
            "status": "verified",
            "test_only": True,
            "deliverables": {"test_output": "test-only-output.txt"},
        }


class TestMissionApprovalBinding(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = self.temp_dir.name

        self.opportunities = OpportunityIntelligence(
            file_path=os.path.join(root, "opportunities.json")
        )
        self.orchestrator = AutonomousWorkOrchestrator(
            file_path=os.path.join(root, "missions.json")
        )
        self.approvals = CapturingApprovalService(
            file_path=os.path.join(root, "approvals.json")
        )

        self.execution = FakeExecutionCoordinator(self.approvals)

        self.lifecycle = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunities,
            approval_service=self.approvals,
            work_execution_coordinator=self.execution,
            work_delivery_verifier=FakeDeliveryVerifier(),
            client_requirement_verifier=FakeClientRequirementVerifier(),
            work_service_registry=FakeWorkServiceRegistry(),
        )

        self.runner = AutonomousWorkMissionRunner(
            orchestrator=self.orchestrator,
            opportunity_intelligence=self.opportunities,
            approval_service=self.approvals,
            work_lifecycle_coordinator=self.lifecycle,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _create_authorized_mission(self, opportunity_id):
        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity_id,
            lane="xyfuss_capability",
        )

        for state in (
            "INVESTIGATING",
            "QUALIFIED",
            "MISSION_PREPARED",
            "APPROVAL_PENDING",
            "AUTHORIZED",
        ):
            self.orchestrator.transition(mission["mission_id"], state)

        return mission

    def test_approval_cannot_be_reused_by_another_mission(self):
        opportunity_a = self.opportunities.register(
            opportunity_id="opp-mission-binding-test-a",
            title="Test-only data quality opportunity A",
            source="local-security-test",
            description="A synthetic opportunity used only for testing.",
            url="https://example.com/test-only-a",
            metadata={
                "geographic_eligibility": "eligible",
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "data_job_orchestrator",
                },
                "requirement_specification": {
                    "investigation_status": "complete",
                    "confidence": "HIGH",
                },
            },
        )
        opportunity_b = self.opportunities.register(
            opportunity_id="opp-mission-binding-test-b",
            title="Test-only data quality opportunity B",
            source="local-security-test",
            description="A second synthetic opportunity used only for testing.",
            url="https://example.com/test-only-b",
            metadata={
                "geographic_eligibility": "eligible",
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "data_job_orchestrator",
                },
                "requirement_specification": {
                    "investigation_status": "complete",
                    "confidence": "HIGH",
                },
            },
        )

        self.opportunities.update_status(opportunity_a["opportunity_id"], "accepted")
        self.opportunities.update_status(opportunity_b["opportunity_id"], "accepted")

        mission_a = self._create_authorized_mission(opportunity_a["opportunity_id"])
        mission_b = self._create_authorized_mission(opportunity_b["opportunity_id"])

        inputs = {"input_path": "test-only-input.csv"}

        request = self.runner.request_execution_approval(
            mission_a["mission_id"],
            inputs=inputs,
        )

        self.assertEqual(request.get("status"), "approval_required")
        self.assertTrue(self.approvals.test_token)

        decision = self.approvals.respond(
            self.approvals.test_token,
            "accept",
        )
        self.assertTrue(decision.get("approved"))

        result = self.runner.execute_authorized_mission(
            mission_b["mission_id"],
            inputs=inputs,
            approval_id=request["approval_id"],
        )

        self.assertEqual(
            result.get("status"),
            "approval_required",
            "Mission B must not reuse Mission A's execution approval.",
        )
        self.assertEqual(
            self.execution.calls,
            [],
            "The executor must not be called for a different mission.",
        )

        # The rejected cross-mission attempt must not prevent the
        # original mission from using its own approval.
        original_result = self.runner.execute_authorized_mission(
            mission_a["mission_id"],
            inputs=inputs,
            approval_id=request["approval_id"],
        )

        self.assertEqual(
            original_result.get("status"),
            "verified_ready_for_delivery",
            "Mission A should still be able to use its own approval.",
        )
        self.assertEqual(
            len(self.execution.calls),
            1,
            "Only the original mission should reach the executor.",
        )
        self.assertEqual(
            self.execution.calls[0]["approval_id"],
            request["approval_id"],
        )


if __name__ == "__main__":
    unittest.main()
