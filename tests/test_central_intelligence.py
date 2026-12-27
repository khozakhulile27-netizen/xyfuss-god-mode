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


def test_consult_accounts_for_fifteen_specialists_and_one_general_agent():
    result = make_intelligence().consult("Help me plan my future.")

    assert result["specialists_consulted"] == 16
    assert len(result["reports"]) == 16
    assert result["coordinator"] == "central_intelligence"
    assert result["specialists_with_handlers"] == 2
    assert len(result["specialists_not_implemented"]) == 14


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


def test_central_intelligence_named_handler_entry_points_are_callable():
    intelligence = make_intelligence()
    assert intelligence.handle_agent_selection() == ["education", "talent"]
    assert intelligence.handle_permission_check(required=True)["allowed"] is False
    assert intelligence.handle_permission_check(approval_status=True, required=True)["allowed"] is True
    recovery = intelligence.handle_task_recovery("task-1", RuntimeError("temporary"))
    assert recovery["automatic_retry_performed"] is False
    assert recovery["status"] == "recovery_review_required"
    feedback = intelligence.handle_learning_feedback("test feedback", consent=False)
    assert feedback["persisted"] is False
    assert feedback["status"] == "consent_required"


def test_agent_delegation_dispatches_only_the_selected_registered_specialist():
    intelligence = make_intelligence()
    result = intelligence.handle_agent_delegation("education", "Create a basic learning plan.")
    assert result["agent_id"] == "education"
    assert result["status"] == "completed"


def test_parallel_execution_handler_discloses_current_execution_mode():
    result = make_intelligence().handle_parallel_execution("Assess this request.")
    assert result["parallel_execution_enabled"] is False
    assert result["execution_mode"] == "coordinator_managed"
    assert any("concurrent parallel execution is not enabled" in item for item in result["limitations"])



def test_selected_agent_ids_limit_consultation_to_relevant_specialists():
    result = make_intelligence().consult(
        "Create a learning plan.",
        selected_agent_ids=["education"],
    )

    assert result["specialists_consulted"] == 1
    assert result["selected_agent_ids"] == ["education"]
    assert result["excluded_specialists"]
    assert [item["agent_id"] for item in result["reports"]] == ["education"]
    assert result["reports"][0]["status"] == "completed"


def test_selected_agent_ids_reject_unknown_specialists():
    intelligence = make_intelligence()
    try:
        intelligence.consult("Do the task.", selected_agent_ids=["not-a-real-agent"])
    except CentralIntelligenceError as exc:
        assert "Unknown specialist IDs" in str(exc)
    else:
        raise AssertionError("Expected unknown specialist identity to be rejected.")
