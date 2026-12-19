import pytest

from core.agent_coordinator import AgentCoordinator, AgentCoordinatorError
from core.agent_registry import AgentRegistry


def make_registry():
    registry = AgentRegistry()
    for agent_id in ("talent", "education"):
        registry.register({
            "agent_id": agent_id,
            "name": agent_id.title(),
            "description": "Test specialist agent",
            "input_schema": {"type": "object"},
            "output_schema": {"type": "object"},
            "permissions": [],
        })
    return registry


def make_message():
    return {
        "schema_version": "1.0",
        "message_id": "msg-001",
        "task_id": "task-001",
        "sender_agent": "talent",
        "recipient_agent": "education",
        "message_type": "task.request",
        "created_at": "2026-12-10T00:00:00Z",
        "purpose": "Request a learning pathway",
        "payload": {"skill_goal": "basic electrical installation"},
        "evidence": [],
        "limitations": [],
        "requested_action": "Return learning options",
        "sensitivity": "personal",
        "consent_scope": "Use only for this task",
    }


def make_response(agent_id="education", task_id="task-001"):
    return {
        "task_id": task_id,
        "agent_id": agent_id,
        "status": "completed",
        "summary": "A beginner learning pathway is available.",
        "findings": [{"claim": "Start with safety fundamentals", "evidence": []}],
        "limitations": [],
        "risk_flags": [],
        "recommended_next_step": "Review the pathway.",
        "requires_human_approval": False,
        "created_at": "2026-12-10T00:00:00Z",
    }


def test_dispatch_calls_only_the_registered_recipient_handler():
    coordinator = AgentCoordinator(make_registry())
    received = []
    coordinator.register_handler("education", lambda message: received.append(message) or make_response())

    result = coordinator.dispatch(make_message())

    assert result["status"] == "completed"
    assert len(received) == 1
    assert received[0]["recipient_agent"] == "education"


def test_unknown_agent_cannot_register_a_handler():
    coordinator = AgentCoordinator(make_registry())

    with pytest.raises(AgentCoordinatorError, match="Unknown agent"):
        coordinator.register_handler("cash", lambda message: make_response())


def test_non_callable_handler_is_rejected():
    coordinator = AgentCoordinator(make_registry())

    with pytest.raises(AgentCoordinatorError, match="callable"):
        coordinator.register_handler("education", "not-a-function")


def test_duplicate_handler_registration_is_rejected():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: make_response())

    with pytest.raises(AgentCoordinatorError, match="already registered"):
        coordinator.register_handler("education", lambda message: make_response())


def test_invalid_message_is_rejected_before_handler_runs():
    coordinator = AgentCoordinator(make_registry())
    called = []
    coordinator.register_handler("education", lambda message: called.append(True) or make_response())
    message = make_message()
    message["schema_version"] = "99"

    with pytest.raises(AgentCoordinatorError, match="Message rejected"):
        coordinator.dispatch(message)

    assert called == []


def test_missing_recipient_handler_is_reported():
    coordinator = AgentCoordinator(make_registry())

    with pytest.raises(AgentCoordinatorError, match="No handler"):
        coordinator.dispatch(make_message())


def test_handler_failure_is_wrapped_as_coordinator_error():
    coordinator = AgentCoordinator(make_registry())

    def fail(message):
        raise RuntimeError("simulated failure")

    coordinator.register_handler("education", fail)

    with pytest.raises(AgentCoordinatorError, match="handler failed"):
        coordinator.dispatch(make_message())


def test_invalid_handler_response_is_rejected():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: {"status": "completed"})

    with pytest.raises(AgentCoordinatorError, match="Agent response rejected"):
        coordinator.dispatch(make_message())


def test_response_for_wrong_task_is_rejected():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: make_response(task_id="other-task"))

    with pytest.raises(AgentCoordinatorError, match="task_id does not match"):
        coordinator.dispatch(make_message())


def test_response_from_wrong_agent_is_rejected():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: make_response(agent_id="talent"))

    with pytest.raises(AgentCoordinatorError, match="agent_id does not match"):
        coordinator.dispatch(make_message())


def test_handler_can_be_unregistered_without_removing_agent():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: make_response())
    assert coordinator.has_handler("education")

    assert coordinator.unregister_handler("education") is True
    assert coordinator.unregister_handler("education") is False
    assert coordinator.agent_registry.exists("education")



def test_dispatch_accepts_explicit_trusted_central_intelligence_sender():
    coordinator = AgentCoordinator(
        make_registry(),
        trusted_sender_ids=("central_intelligence",),
    )
    coordinator.register_handler("education", lambda message: make_response())
    message = make_message()
    message["sender_agent"] = "central_intelligence"

    result = coordinator.dispatch(message)

    assert result["agent_id"] == "education"
    assert result["status"] == "completed"



def test_all_specialist_handler_aliases_resolve_without_changing_dispatch_ids():
    from core.handler_names import SPECIALIST_HANDLER_NAMES

    registry = make_registry()
    coordinator = AgentCoordinator(registry)
    education_handler = lambda message: make_response()
    coordinator.register_handler("education", education_handler)

    aliases = SPECIALIST_HANDLER_NAMES["education"]
    assert len(aliases) == 3
    for alias in aliases:
        assert coordinator.resolve_handler_name(alias) == "education"
        assert coordinator.has_handler(alias)
        assert coordinator.get_handler(alias) is education_handler
        assert coordinator.handler_names(alias) == aliases

    # The original agent ID remains supported.
    assert coordinator.has_handler("education")
    assert coordinator.get_handler("education") is education_handler


def test_all_sixteen_registered_agents_have_three_documented_handler_names():
    from core.handler_names import SPECIALIST_HANDLER_NAMES

    assert len(SPECIALIST_HANDLER_NAMES) == 16
    assert all(len(names) == 3 for names in SPECIALIST_HANDLER_NAMES.values())
    assert len({
        alias
        for names in SPECIALIST_HANDLER_NAMES.values()
        for alias in names
    }) == 48


def test_handler_alias_does_not_replace_or_change_agent_identity():
    coordinator = AgentCoordinator(make_registry())
    handler = lambda message: make_response()
    coordinator.register_handler("education", handler)

    assert coordinator.resolve_handler_name("xyfuss_education_handler") == "education"
    assert coordinator.agent_registry.exists("education")
    assert coordinator.get_handler("xyfuss_education_handler") is handler
