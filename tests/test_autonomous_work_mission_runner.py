import os
import tempfile
import unittest

from core.approval_service import ApprovalService
from core.autonomous_work_mission_runner import (
    AutonomousWorkMissionRunner,
)
from core.autonomous_work_orchestrator import (
    AutonomousWorkOrchestrator,
)
from core.opportunity_intelligence import OpportunityIntelligence


class TestAutonomousWorkMissionRunner(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.opportunities_path = os.path.join(
            self.temp_dir.name,
            "opportunities.json",
        )
        self.missions_path = os.path.join(
            self.temp_dir.name,
            "autonomous_work_missions.json",
        )
        self.approvals_path = os.path.join(
            self.temp_dir.name,
            "approvals.json",
        )

        self.opportunity_intelligence = OpportunityIntelligence(
            file_path=self.opportunities_path,
        )

        self.orchestrator = AutonomousWorkOrchestrator(
            file_path=self.missions_path,
        )
        self.approval_service = ApprovalService(
            file_path=self.approvals_path,
        )

        self.runner = AutonomousWorkMissionRunner(
            orchestrator=self.orchestrator,
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_investigate_qualifies_supported_opportunity(self):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-runner-001",
            title="Data Quality Contract",
            source="test",
            description="Clean and validate a dataset.",
            url="https://example.com/data-quality",
            estimated_amount=500,
            currency="ZAR",
            category="data",
            evidence=[
                {
                    "source": "test",
                    "claim": "Data quality contract exists.",
                    "verification": "verified",
                    "confidence": "HIGH",
                }
            ],
            metadata={
                "requirement_specification": {
                    "investigation_status": "complete",
                    "confidence": "HIGH",
                },
                "qualification": {
                    "qualified": True,
                    "reason": (
                        "Explicit work evidence and corroborating opportunity "
                        "signals were identified."
                    ),
                    "signals": ["requested_tasks"],
                    "corroborating_signals": ["payment_terms"],
                },
            },
            skills=[
                "data_cleaning",
                "data_validation",
            ],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="xyfuss_capability",
            current_step="approved opportunity registered",
            next_action="investigate opportunity",
        )

        result = self.runner.investigate(
            mission["mission_id"],
        )

        self.assertEqual(result["status"], "qualified")
        self.assertEqual(result["mission"]["state"], "QUALIFIED")
        self.assertEqual(
            result["opportunity"]["status"],
            "qualified",
        )

        stored_mission = self.orchestrator.get_mission(
            mission["mission_id"],
        )
        self.assertEqual(
            stored_mission["state"],
            "QUALIFIED",
        )
        self.assertEqual(
            stored_mission["attempt_count"],
            1,
        )

    def test_investigate_blocks_unqualified_opportunity(self):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-runner-001b",
            title="Unqualified Page",
            source="test",
            description="Page has evidence but is not an actionable work opportunity.",
            url="https://example.com/not-work",
            estimated_amount=0,
            currency="ZAR",
            category="general",
            evidence=[
                {
                    "source": "test",
                    "claim": "Page exists.",
                    "verification": "verified",
                    "confidence": "HIGH",
                }
            ],
            metadata={
                "qualification": {
                    "qualified": False,
                    "reason": (
                        "Insufficient corroborating evidence for an actionable "
                        "work opportunity."
                    ),
                    "signals": [],
                    "corroborating_signals": [],
                }
            },
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="coding",
        )

        result = self.runner.investigate(
            mission["mission_id"],
        )

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["mission"]["state"], "BLOCKED")
        self.assertEqual(
            result["opportunity"]["status"],
            "discovered",
        )
        self.assertEqual(
            result["mission"]["blocker"],
            "opportunity_not_qualified",
        )
        self.assertEqual(
            result["mission"]["last_error"],
            "Insufficient corroborating evidence for an actionable work opportunity.",
        )
        self.assertEqual(
            result["qualification"]["qualified"],
            False,
        )

    def test_investigate_blocks_insufficient_evidence(self):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-runner-002",
            title="Incomplete Opportunity",
            source="test",
            description="Missing authoritative URL and evidence.",
            url="",
            estimated_amount=0,
            currency="ZAR",
            category="general",
            evidence=[],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="coding",
        )

        result = self.runner.investigate(
            mission["mission_id"],
        )

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["mission"]["state"], "BLOCKED")
        self.assertEqual(
            result["opportunity"]["status"],
            "discovered",
        )
        self.assertEqual(
            result["mission"]["blocker"],
            "insufficient_evidence",
        )
        self.assertEqual(
            result["mission"]["attempt_count"],
            1,
        )


    def test_prepare_mission_from_qualified_mission(self):
        requirement_specification = {
            "contract_version": "1.0",
            "investigation_status": "needs_clarification",
            "confidence": "partial",
            "original_request": "Clean the supplied customer data.",
            "requested_tasks": ["Clean the supplied customer data."],
            "required_inputs": [],
            "required_deliverables": ["Cleaned dataset"],
            "output_format": ["xlsx"],
            "workload": None,
            "constraints": [],
            "client_instructions": [],
            "acceptance_criteria": [],
            "deadline": None,
            "payment_terms": [],
            "unknowns": ["Payment terms are not explicitly specified."],
            "client_questions": [
                "Payment terms are not explicitly specified."
            ],
            "evidence": [],
            "requirement_evidence": [],
            "metadata": {},
            "investigated_at": "2026-01-01T00:00:00",
        }

        opportunity = {
            "opportunity_id": "opp_test_001",
            "title": "Customer data cleanup",
            "source": "test",
            "url": "https://example.com/work",
            "status": "qualified",
            "metadata": {
                "requirement_specification": requirement_specification,
            },
        }

        self.opportunity_intelligence.register(
            opportunity["opportunity_id"],
            opportunity["title"],
            opportunity["source"],
            description="Test opportunity",
            url=opportunity["url"],
            metadata=opportunity["metadata"],
            evidence=[
                {
                    "type": "customer_request",
                    "source": "test",
                }
            ],
        )

        mission = self.orchestrator.create_mission(
            "opp_test_001",
            "coding",
            current_step="opportunity qualified",
            next_action="prepare mission",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
            current_step="investigate opportunity",
            next_action="assess evidence",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "QUALIFIED",
            current_step="opportunity qualified",
            next_action="prepare mission",
        )

        result = self.runner.prepare_mission(
            mission["mission_id"]
        )

        self.assertEqual(result["status"], "prepared")
        self.assertEqual(
            result["mission"]["state"],
            "MISSION_PREPARED",
        )
        self.assertEqual(
            result["mission"]["next_action"],
            "request approval",
        )
        self.assertEqual(
            result["mission"]["mission_plan"][
                "opportunity_id"
            ],
            "opp_test_001",
        )
        self.assertEqual(
            result["mission"]["mission_plan"][
                "requirement_specification"
            ],
            requirement_specification,
        )

        persisted = self.orchestrator.get_mission(
            mission["mission_id"]
        )

        self.assertEqual(
            persisted["state"],
            "MISSION_PREPARED",
        )
        self.assertEqual(
            persisted["mission_plan"][
                "requirement_specification"
            ],
            requirement_specification,
        )

    def test_prepare_mission_requires_qualified_state(self):
        requirement_specification = {
            "contract_version": "1.0",
            "original_request": "Test request",
        }

        self.opportunity_intelligence.register(
            "opp_test_002",
            "Test opportunity",
            "test",
            description="Test opportunity",
            url="https://example.com/work",
            metadata={
                "requirement_specification": requirement_specification,
            },
            evidence=[
                {
                    "type": "customer_request",
                    "source": "test",
                }
            ],
        )

        mission = self.orchestrator.create_mission(
            "opp_test_002",
            "coding",
            current_step="opportunity discovered",
            next_action="investigate",
        )

        result = self.runner.prepare_mission(
            mission["mission_id"]
        )

        self.assertEqual(result["status"], "not_ready")
        self.assertEqual(
            result["reason"],
            "mission_not_qualified",
        )
        self.assertEqual(
            result["mission"]["state"],
            "DISCOVERED",
        )


    def test_request_approval_from_prepared_mission(self):
        requirement_specification = {
            "contract_version": "1.0",
            "investigation_status": "complete",
            "confidence": "HIGH",
            "original_request": "Clean the supplied dataset.",
        }

        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-approval-001",
            title="Dataset cleanup",
            source="test",
            description="Prepared dataset cleanup opportunity.",
            url="https://example.com/work",
            estimated_amount=500,
            currency="ZAR",
            category="data",
            evidence=[
                {
                    "source": "test",
                    "claim": "Opportunity exists.",
                    "verification": "verified",
                    "confidence": "HIGH",
                }
            ],
            metadata={
                "requirement_specification": (
                    requirement_specification
                ),
            },
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="xyfuss_capability",
            current_step="opportunity qualified",
            next_action="prepare mission",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
            current_step="investigate opportunity",
            next_action="assess evidence",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "QUALIFIED",
            current_step="opportunity qualified",
            next_action="prepare mission",
        )

        prepared = self.runner.prepare_mission(
            mission["mission_id"]
        )

        self.assertEqual(
            prepared["mission"]["state"],
            "MISSION_PREPARED",
        )

        result = self.runner.request_approval(
            mission["mission_id"]
        )

        self.assertEqual(
            result["status"],
            "approval_required",
        )
        self.assertEqual(
            result["mission"]["state"],
            "APPROVAL_PENDING",
        )
        self.assertEqual(
            result["mission"]["next_action"],
            "await human approval",
        )
        self.assertTrue(
            result["approval_id"]
        )
        self.assertEqual(
            result["mission"]["approval_id"],
            result["approval_id"],
        )
        self.assertFalse(
            result["notified"]
        )

        approval = self.approval_service.get(
            result["approval_id"]
        )

        self.assertIsNotNone(approval)
        self.assertEqual(
            approval["action"],
            "authorize_work_mission",
        )
        self.assertEqual(
            approval["scope"],
            f"work_mission:{mission['mission_id']}",
        )
        self.assertEqual(
            approval["opportunity_id"],
            "opp-approval-001",
        )
        self.assertEqual(
            approval["status"],
            "awaiting_approval",
        )

        persisted = self.orchestrator.get_mission(
            mission["mission_id"]
        )

        self.assertEqual(
            persisted["state"],
            "APPROVAL_PENDING",
        )
        self.assertEqual(
            persisted["approval_id"],
            result["approval_id"],
        )

    def test_authorize_mission_consumes_approved_request(self):
        requirement_specification = {
            "contract_version": "1.0",
            "investigation_status": "complete",
            "confidence": "HIGH",
            "original_request": "Clean the supplied dataset.",
        }

        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-authorize-001",
            title="Dataset cleanup",
            source="test",
            description="Prepared dataset cleanup opportunity.",
            url="https://example.com/work",
            metadata={
                "requirement_specification": (
                    requirement_specification
                ),
            },
            evidence=[
                {
                    "source": "test",
                    "claim": "Opportunity exists.",
                    "verification": "verified",
                    "confidence": "HIGH",
                }
            ],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="xyfuss_capability",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "QUALIFIED",
        )

        self.runner.prepare_mission(
            mission["mission_id"]
        )

        class CapturingNotificationService:
            def __init__(self):
                self.message = ""

            def send_email(self, title, message):
                self.message = message
                return True

        notification_service = CapturingNotificationService()
        self.approval_service.notification_service = notification_service

        approval_result = self.runner.request_approval(
            mission["mission_id"]
        )

        approval_id = approval_result["approval_id"]

        self.assertEqual(approval_result["status"], "approval_required")
        self.assertTrue(approval_result["notified"])
        self.assertIn("Approval token:", notification_service.message)

        token = notification_service.message.split(
            "Approval token:\n", 1
        )[1].splitlines()[0]

        self.approval_service.respond(token, "accept")

        result = self.runner.authorize_mission(
            mission["mission_id"]
        )

        self.assertEqual(
            result["status"],
            "authorized",
        )
        self.assertEqual(
            result["mission"]["state"],
            "AUTHORIZED",
        )
        self.assertEqual(
            result["mission"]["next_action"],
            "execute mission",
        )
        self.assertEqual(
            result["approval_id"],
            approval_id,
        )

        approval = self.approval_service.get(
            approval_id
        )

        self.assertEqual(
            approval["status"],
            "consumed",
        )

    def test_authorize_mission_requires_approved_request(self):
        requirement_specification = {
            "contract_version": "1.0",
            "investigation_status": "complete",
            "confidence": "HIGH",
            "original_request": "Test work.",
        }

        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-authorize-002",
            title="Pending approval",
            source="test",
            description="Approval has not been granted.",
            url="https://example.com/work",
            metadata={
                "requirement_specification": (
                    requirement_specification
                ),
            },
            evidence=[
                {
                    "source": "test",
                    "claim": "Opportunity exists.",
                }
            ],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="coding",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "QUALIFIED",
        )

        self.runner.prepare_mission(
            mission["mission_id"]
        )
        approval_result = self.runner.request_approval(
            mission["mission_id"]
        )

        result = self.runner.authorize_mission(
            mission["mission_id"]
        )

        self.assertEqual(
            result["status"],
            "blocked",
        )
        self.assertEqual(
            result["reason"],
            "Approval has not been granted.",
        )
        self.assertEqual(
            result["mission"]["state"],
            "APPROVAL_PENDING",
        )

        approval = self.approval_service.get(
            approval_result["approval_id"]
        )

        self.assertEqual(
            approval["status"],
            "awaiting_approval",
        )

    def test_authorize_mission_rejects_mismatched_approval(self):
        requirement_specification = {
            "contract_version": "1.0",
            "investigation_status": "complete",
            "confidence": "HIGH",
            "original_request": "Test work.",
        }

        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-authorize-003",
            title="Approval mismatch",
            source="test",
            description="Approval belongs to another opportunity.",
            url="https://example.com/work",
            metadata={
                "requirement_specification": (
                    requirement_specification
                ),
            },
            evidence=[
                {
                    "source": "test",
                    "claim": "Opportunity exists.",
                }
            ],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="coding",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "QUALIFIED",
        )

        self.runner.prepare_mission(
            mission["mission_id"]
        )
        approval_result = self.runner.request_approval(
            mission["mission_id"]
        )

        wrong_approval = self.approval_service.create_request(
            action="authorize_work_mission",
            scope="work_mission:wrong-mission",
            reason="Wrong mission scope.",
            opportunity_id=opportunity["opportunity_id"],
        )

        self.approval_service.respond(
            wrong_approval["token"],
            "accept",
        )

        mission_record = self.orchestrator.get_mission(
            mission["mission_id"]
        )
        mission_record["approval_id"] = (
            wrong_approval["approval_id"]
        )
        self.orchestrator.save()

        result = self.runner.authorize_mission(
            mission["mission_id"]
        )

        self.assertEqual(
            result["status"],
            "blocked",
        )
        self.assertEqual(
            result["mission"]["state"],
            "APPROVAL_PENDING",
        )
        self.assertEqual(
            result["approval_id"],
            wrong_approval["approval_id"],
        )

        original_approval = self.approval_service.get(
            approval_result["approval_id"]
        )
        self.assertEqual(
            original_approval["status"],
            "awaiting_approval",
        )

        wrong_approval_record = self.approval_service.get(
            wrong_approval["approval_id"]
        )
        self.assertEqual(
            wrong_approval_record["status"],
            "approved",
        )

    def test_request_approval_requires_prepared_state(self):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-approval-002",
            title="Unprepared opportunity",
            source="test",
            description="Not yet prepared.",
            url="https://example.com/work",
            evidence=[
                {
                    "source": "test",
                    "claim": "Opportunity exists.",
                }
            ],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="coding",
        )

        result = self.runner.request_approval(
            mission["mission_id"]
        )

        self.assertEqual(
            result["status"],
            "not_ready",
        )
        self.assertEqual(
            result["reason"],
            "mission_not_prepared",
        )
        self.assertEqual(
            result["mission"]["state"],
            "DISCOVERED",
        )
        self.assertEqual(
            result["mission"]["approval_id"],
            "",
        )
        self.assertEqual(
            self.approval_service.approvals,
            [],
        )

if __name__ == "__main__":
    unittest.main()

class _FakeWorkLifecycleCoordinator:
    def __init__(self):
        self.calls = []

    def request_execution(
        self, opportunity_id, reason="", risk="", inputs=None,
        mission_id=None,
    ):
        self.calls.append(
            {
                "action": "request_execution",
                "opportunity_id": opportunity_id,
                "inputs": inputs,
                "reason": reason,
                "risk": risk,
                "mission_id": mission_id,
            }
        )
        return {
            "status": "approval_required",
            "opportunity_id": opportunity_id,
            "approval_id": "fake-execution-approval-001",
        }

    def execute_approved(
        self, opportunity_id, approval_id, inputs=None, mission_id=None
    ):
        self.calls.append(
            {
                "action": "execute_approved",
                "opportunity_id": opportunity_id,
                "approval_id": approval_id,
                "inputs": inputs,
                "mission_id": mission_id,
            }
        )
        return {
            "status": "verified_ready_for_delivery",
            "opportunity_id": opportunity_id,
            "verification": {
                "verified": True,
                "deliverables": {"test_output": "test-only-output.txt"},
            },
        }


class TestAuthorizedMissionExecution(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        opportunities_path = os.path.join(
            self.temp_dir.name,
            "opportunities.json",
        )
        missions_path = os.path.join(
            self.temp_dir.name,
            "autonomous_work_missions.json",
        )
        approvals_path = os.path.join(
            self.temp_dir.name,
            "approvals.json",
        )

        self.opportunity_intelligence = OpportunityIntelligence(
            file_path=opportunities_path,
        )
        self.orchestrator = AutonomousWorkOrchestrator(
            file_path=missions_path,
        )
        self.approval_service = ApprovalService(
            file_path=approvals_path,
        )

        self.lifecycle = _FakeWorkLifecycleCoordinator()

        self.runner = AutonomousWorkMissionRunner(
            orchestrator=self.orchestrator,
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_lifecycle_coordinator=self.lifecycle,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_request_execution_approval_does_not_execute_work(self):
        mission, opportunity = self._create_authorized_mission(accepted=True)

        result = self.runner.request_execution_approval(
            mission["mission_id"],
            inputs={},
        )

        self.assertEqual(result.get("status"), "approval_required")
        self.assertEqual(
            result.get("approval_id"),
            "fake-execution-approval-001",
        )
        self.assertEqual(len(self.lifecycle.calls), 1)
        self.assertEqual(
            self.lifecycle.calls[0].get("action"),
            "request_execution",
        )
        self.assertEqual(
            self.lifecycle.calls[0].get("opportunity_id"),
            opportunity["opportunity_id"],
        )
        self.assertEqual(self.lifecycle.calls[0].get("inputs"), {})
        self.assertNotEqual(
            self.lifecycle.calls[0].get("action"),
            "execute_approved",
        )

    def test_execute_authorized_mission_delegates_to_lifecycle(self):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-authorized-execution-001",
            title="Accepted data quality work",
            source="test",
            description="Accepted dataset cleanup work.",
            url="https://example.com/accepted-work",
            metadata={
                "requirement_specification": {
                    "investigation_status": "complete",
                    "confidence": "HIGH",
                },
            },
        )

        self.opportunity_intelligence.update_status(
            opportunity["opportunity_id"],
            "accepted",
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="xyfuss_capability",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "QUALIFIED",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "MISSION_PREPARED",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "APPROVAL_PENDING",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "AUTHORIZED",
            current_step="mission authorized",
            next_action="execute mission",
        )

        execution_approval = self.approval_service.create_request(
            action="execute_work",
            scope=f"Execute opportunity {opportunity['opportunity_id']}",
            reason="Test-only approval for the synthetic execution fixture.",
            opportunity_id=opportunity["opportunity_id"],
            metadata={
                "mission_id": mission["mission_id"],
                "inputs": {"input_path": "accepted.csv"},
            },
        )
        self.approval_service.respond(execution_approval["token"], "accept")
        execution_approval_id = execution_approval["approval_id"]

        result = self.runner.execute_authorized_mission(
            mission["mission_id"],
            inputs={"input_path": "accepted.csv"},
            approval_id=execution_approval_id,
        )

        self.assertEqual(
            result["status"],
            "verified_ready_for_delivery",
        )
        self.assertEqual(
            result["opportunity_id"],
            opportunity["opportunity_id"],
        )
        self.assertEqual(
            self.lifecycle.calls,
            [
                {
                    "action": "execute_approved",
                    "opportunity_id": opportunity["opportunity_id"],
                    "approval_id": execution_approval_id,
                    "inputs": {
                        "input_path": "accepted.csv",
                    },
                    "mission_id": mission["mission_id"],
                }
            ],
        )

        stored_mission = self.orchestrator.get_mission(
            mission["mission_id"],
        )
        self.assertEqual(
            stored_mission["state"],
            "DELIVERED",
        )

    def _create_authorized_mission(self, accepted):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id=(
                "opp-safety-accepted" if accepted
                else "opp-safety-unaccepted"
            ),
            title="Safety test work",
            source="test",
            description="A test opportunity; no real work is performed.",
            url="https://example.com/safety-test",
            metadata={
                "requirement_specification": {
                    "investigation_status": "complete",
                    "confidence": "HIGH",
                },
            },
        )

        if accepted:
            self.opportunity_intelligence.update_status(
                opportunity["opportunity_id"],
                "accepted",
            )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="xyfuss_capability",
        )
        for state in (
            "INVESTIGATING",
            "QUALIFIED",
            "MISSION_PREPARED",
            "APPROVAL_PENDING",
            "AUTHORIZED",
        ):
            self.orchestrator.transition(
                mission["mission_id"],
                state,
            )

        return mission, opportunity

    def test_missing_execution_approval_blocks_execution(self):
        mission, opportunity = self._create_authorized_mission(
            accepted=True,
        )

        result = self.runner.execute_authorized_mission(
            mission["mission_id"],
            inputs={},
        )

        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(
            result["reason"],
            "separate_execution_approval_id_required",
        )
        self.assertEqual(
            result["opportunity_id"],
            opportunity["opportunity_id"],
        )
        self.assertEqual(self.lifecycle.calls, [])

    def test_unaccepted_opportunity_is_not_accepted_automatically(self):
        mission, opportunity = self._create_authorized_mission(
            accepted=False,
        )

        result = self.runner.execute_authorized_mission(
            mission["mission_id"],
            inputs={},
            approval_id="fake-execution-approval-001",
        )

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(
            result["reason"],
            "opportunity_must_already_be_accepted",
        )
        self.assertEqual(
            next(
                item["status"]
                for item in self.opportunity_intelligence.list_opportunities()
                if item["opportunity_id"] == opportunity["opportunity_id"]
            ),
            opportunity["status"],
        )
        self.assertEqual(self.lifecycle.calls, [])

def test_execute_authorized_mission_updates_orchestrator_from_verified_delivery(tmp_path):
    from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator

    opportunity = {"opportunity_id": "opp-execution-link", "status": "accepted"}
    mission_store = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = mission_store.create_mission("opp-execution-link", "coding")
    for state in (
        "INVESTIGATING", "QUALIFIED", "MISSION_PREPARED",
        "APPROVAL_PENDING", "AUTHORIZED",
    ):
        mission_store.transition(mission["mission_id"], state)

    class OpportunityStore:
        def list_opportunities(self):
            return [opportunity]

    class ApprovalStore:
        def get(self, approval_id):
            return {
                "approval_id": approval_id,
                "metadata": {"mission_id": mission["mission_id"]},
            }

        def validate(self, approval_id, action, opportunity_id=""):
            assert action == "execute_work"
            assert opportunity_id == "opp-execution-link"
            return {"valid": True}

    class Lifecycle:
        def execute_approved(self, **kwargs):
            assert kwargs["mission_id"] == mission["mission_id"]
            return {
                "status": "verified_ready_for_delivery",
                "verification": {
                    "verified": True,
                    "deliverables": {"report": "report.json"},
                },
            }

    runner = AutonomousWorkMissionRunner(
        orchestrator=mission_store,
        opportunity_intelligence=OpportunityStore(),
        approval_service=ApprovalStore(),
        work_lifecycle_coordinator=Lifecycle(),
    )
    result = runner.execute_authorized_mission(
        mission["mission_id"],
        inputs={},
        approval_id="execution-approval",
    )

    assert result["status"] == "verified_ready_for_delivery"
    assert result["mission"]["state"] == "DELIVERED"
    assert result["mission"]["evidence"][-1]["record"]["verified"] is True


def test_execution_approval_scope_mismatch_does_not_start_mission(tmp_path):
    from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator

    opportunity = {"opportunity_id": "opp-scope-check", "status": "accepted"}
    mission_store = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = mission_store.create_mission("opp-scope-check", "coding")
    for state in (
        "INVESTIGATING", "QUALIFIED", "MISSION_PREPARED",
        "APPROVAL_PENDING", "AUTHORIZED",
    ):
        mission_store.transition(mission["mission_id"], state)

    class OpportunityStore:
        def list_opportunities(self):
            return [opportunity]

    class ApprovalStore:
        def get(self, approval_id):
            return {"approval_id": approval_id, "metadata": {"mission_id": "another-mission"}}

        def validate(self, approval_id, action, opportunity_id=""):
            return {"valid": True}

    class Lifecycle:
        def execute_approved(self, **kwargs):
            raise AssertionError("Lifecycle must not run for a mismatched approval.")

    runner = AutonomousWorkMissionRunner(
        orchestrator=mission_store,
        opportunity_intelligence=OpportunityStore(),
        approval_service=ApprovalStore(),
        work_lifecycle_coordinator=Lifecycle(),
    )
    result = runner.execute_authorized_mission(
        mission["mission_id"],
        inputs={},
        approval_id="wrong-scope-approval",
    )

    assert result["status"] == "approval_required"
    assert result["reason"] == "execution_approval_mission_scope_mismatch"
    assert mission_store.get_mission(mission["mission_id"])["state"] == "AUTHORIZED"
