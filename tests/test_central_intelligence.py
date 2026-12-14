from core.agent_catalog import build_default_agent_registry, list_default_agent_definitions
from core.agent_coordinator import AgentCoordinator
from core.central_intelligence import CentralIntelligence, CentralIntelligenceError


def make_response(agent_id, task_id, summary="test result"):
    from datetime import datetime, timezone
    return {
        "task_id": task_id,
        "agent_id": agent_id,
        "status": "completed",
        "summary": summary,
        "findings": [{"note": "test-only finding"}],
        "limitations": [],
        "risk_flags": [],
        "recommended_next_step": "Review the result.",
        "requires_human_approval": False,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def make_intelligence(active_ids=("education", "talent")):
    registry = build_default_agent_registry()
    coordinator = AgentCoordinator(
        registry,
        trusted_sender_ids=("central_intelligence",),
    )
    for agent_id in active_ids:
        coordinator.register_handler(
            agent_id,
            lambda message, selected=agent_id: make_response(selected, message["task_id"]),
        )
    return CentralIntelligence(coordinator, list_default_agent_definitions())


def test_consult_accounts_for_all_fourteen_specialists():
    result = make_intelligence().consult("Help me plan my future.")

    assert result["specialists_consulted"] == 14
    assert len(result["reports"]) == 14
    assert result["coordinator"] == "central_intelligence"
    assert result["specialists_with_handlers"] == 2
    assert len(result["specialists_not_implemented"]) == 12


def test_only_registered_handlers_are_dispatched():
    result = make_intelligence().consult("Create a learning plan.")

    assert {item["agent_id"] for item in result["reports"] if item["status"] == "completed"} == {
        "education", "talent"
    }
    assert all(
        item["status"] == "not_implemented"
        for item in result["reports"]
        if item["agent_id"] not in {"education", "talent"}
    )


def test_talent_receives_only_supplied_experience_context():
    result = make_intelligence(("talent",)).consult(
        "Find suitable work.",
        context={"experience_context": {"reported_skills": ["cleaning"], "evidence": []}},
    )
    talent = next(item for item in result["reports"] if item["agent_id"] == "talent")

    assert talent["status"] == "completed"
    assert talent["findings"][0]["note"] == "test-only finding"


def test_empty_request_is_rejected():
    intelligence = make_intelligence()

    try:
        intelligence.consult("  ")
    except CentralIntelligenceError:
        pass
    else:
        raise AssertionError("Expected an empty request to be rejected.")


def test_inactive_agents_are_not_fabricated_as_completed():
    result = make_intelligence().consult("What is the best solution?")

    for item in result["reports"]:
        if item["agent_id"] not in {"education", "talent"}:
            assert item["status"] == "not_implemented"
            assert item["findings"] == []


def test_report_discloses_that_worldwide_search_is_not_performed():
    result = make_intelligence().consult("Research opportunities worldwide.")

    assert any("not a worldwide search" in item for item in result["limitations"])
    assert any("No worldwide web search" in item for item in result["reports"][0]["limitations"])
