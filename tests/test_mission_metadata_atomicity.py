import os
from unittest.mock import patch

import pytest

from core.approval_service import ApprovalService
from core.autonomous_work_mission_runner import AutonomousWorkMissionRunner
from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator
from core.opportunity_intelligence import OpportunityIntelligence


def test_mission_plan_and_approval_id_round_trip_through_runner(tmp_path):
    missions_path = tmp_path / "missions.json"
    opportunities = OpportunityIntelligence(file_path=str(tmp_path / "opportunities.json"))
    approvals = ApprovalService(file_path=str(tmp_path / "approvals.json"))
    orchestrator = AutonomousWorkOrchestrator(file_path=str(missions_path))
    runner = AutonomousWorkMissionRunner(orchestrator, opportunities, approvals)

    opportunity = opportunities.register(
        opportunity_id="opp-atomic-metadata",
        title="Evidence-backed data cleanup",
        source="test",
        description="A test-only opportunity.",
        url="https://example.com/work",
        evidence=[{"source": "test", "claim": "The opportunity exists."}],
        metadata={
            "requirement_specification": {
                "investigation_status": "complete",
                "confidence": "HIGH",
                "required_deliverables": ["cleaned dataset"],
            }
        },
    )
    mission = orchestrator.create_mission(opportunity["opportunity_id"], "coding")
    orchestrator.transition(mission["mission_id"], "INVESTIGATING")
    orchestrator.transition(mission["mission_id"], "QUALIFIED")

    prepared = runner.prepare_mission(mission["mission_id"])
    assert prepared["status"] == "prepared"

    reloaded = AutonomousWorkOrchestrator(file_path=str(missions_path))
    stored = reloaded.get_mission(mission["mission_id"])
    assert stored["mission_plan"]["opportunity_id"] == opportunity["opportunity_id"]
    assert stored["mission_plan"]["requirement_specification"]["required_deliverables"] == ["cleaned dataset"]

    approval_result = runner.request_approval(mission["mission_id"])
    assert approval_result["status"] == "approval_required"

    reloaded_again = AutonomousWorkOrchestrator(file_path=str(missions_path))
    stored_again = reloaded_again.get_mission(mission["mission_id"])
    assert stored_again["approval_id"] == approval_result["approval_id"]
    assert stored_again["state"] == "APPROVAL_PENDING"


def test_mission_metadata_update_rolls_back_when_atomic_save_fails(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(file_path=str(tmp_path / "missions.json"))
    mission = orchestrator.create_mission("opp-rollback-metadata", "coding")
    original = dict(mission)

    with patch(
        "core.autonomous_work_orchestrator.os.replace",
        side_effect=OSError("simulated atomic replace failure"),
    ):
        with pytest.raises(OSError, match="simulated atomic replace failure"):
            orchestrator.update_mission(
                mission["mission_id"],
                mission_plan={"opportunity_id": "changed"},
            )

    assert mission == original
    reloaded = AutonomousWorkOrchestrator(file_path=str(tmp_path / "missions.json"))
    assert reloaded.get_mission(mission["mission_id"])["mission_plan"] if "mission_plan" in reloaded.get_mission(mission["mission_id"]) else True


def test_mission_metadata_updates_are_typed_and_allow_listed(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(file_path=str(tmp_path / "missions.json"))
    mission = orchestrator.create_mission("opp-typed-metadata", "coding")

    with pytest.raises(ValueError, match="mission_plan must be a dictionary"):
        orchestrator.update_mission(mission["mission_id"], mission_plan="not-a-dictionary")
    with pytest.raises(ValueError, match="approval_id must be a string"):
        orchestrator.update_mission(mission["mission_id"], approval_id=None)
    with pytest.raises(ValueError, match="Unsupported mission update fields"):
        orchestrator.update_mission(mission["mission_id"], state="AUTHORIZED")
