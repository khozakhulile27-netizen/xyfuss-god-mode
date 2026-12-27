"""Regression tests for the existing opportunity-to-mission integration."""

from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator


def test_registered_opportunity_can_be_promoted_into_mission_once(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = orchestrator.create_mission(
        "opp_from_work_hunter",
        "xyfuss_capability",
        current_step="approved opportunity registered",
        next_action="investigate opportunity",
    )
    same_mission = orchestrator.create_mission(
        "opp_from_work_hunter",
        "xyfuss_capability",
    )
    assert same_mission["mission_id"] == mission["mission_id"]
    assert mission["state"] == "DISCOVERED"


def test_mission_cannot_skip_human_approval_boundary(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = orchestrator.create_mission("opp-approval-boundary", "coding")
    for illegal_state in ("AUTHORIZED", "EXECUTING", "DELIVERED", "COMPLETED"):
        try:
            orchestrator.transition(mission["mission_id"], illegal_state)
        except ValueError:
            pass
        else:
            raise AssertionError(f"transition to {illegal_state} should be rejected")
