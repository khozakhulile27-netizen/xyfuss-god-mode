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


def test_dispatch_calls_only_the_registered_recipient_handler():
    coordinator = AgentCoordinator(make_registry())
    received = []
    coordinator.register_handler("education", lambda message: received.append(message) or {
        "status": "completed"
    })

    result = coordinator.dispatch(make_message())

    assert result == {"status": "completed"}
    assert len(received) == 1
    assert received[0]["recipient_agent"] == "education"


def test_unknown_agent_cannot_register_a_handler():
    coordinator = AgentCoordinator(make_registry())

    with pytest.raises(AgentCoordinatorError, match="Unknown agent"):
        coordinator.register_handler("cash", lambda message: {})


def test_non_callable_handler_is_rejected():
    coordinator = AgentCoordinator(make_registry())

    with pytest.raises(AgentCoordinatorError, match="callable"):
        coordinator.register_handler("education", "not-a-function")


def test_duplicate_handler_registration_is_rejected():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: {})

    with pytest.raises(AgentCoordinatorError, match="already registered"):
        coordinator.register_handler("education", lambda message: {})


def test_invalid_message_is_rejected_before_handler_runs():
    coordinator = AgentCoordinator(make_registry())
    called = []
    coordinator.register_handler("education", lambda message: called.append(True) or {})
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


def test_handler_must_return_a_dictionary():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: "done")

    with pytest.raises(AgentCoordinatorError, match="must return a dictionary"):
        coordinator.dispatch(make_message())


def test_handler_can_be_unregistered_without_removing_agent():
    coordinator = AgentCoordinator(make_registry())
    coordinator.register_handler("education", lambda message: {})
    assert coordinator.has_handler("education")

    assert coordinator.unregister_handler("education") is True
    assert coordinator.unregister_handler("education") is False
    assert coordinator.agent_registry.exists("education")
