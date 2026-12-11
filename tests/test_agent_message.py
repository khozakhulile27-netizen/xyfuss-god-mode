import pytest

from core.agent_message import AgentMessageError, AgentMessageValidator
from core.agent_registry import AgentRegistry


def valid_message():
    return {
        "schema_version": "1.0",
        "message_id": "msg-example-001",
        "task_id": "task-example-001",
        "sender_agent": "talent",
        "recipient_agent": "education",
        "message_type": "task.request",
        "created_at": "2026-12-10T00:00:00Z",
        "purpose": "Request a learning pathway",
        "payload": {"skill_goal": "basic electrical installation"},
        "evidence": [],
        "limitations": ["Current competence has not been independently assessed"],
        "requested_action": "Return learning options; do not enrol the user",
        "sensitivity": "personal",
        "consent_scope": "Use only for this learning-path request",
    }


def test_valid_message_is_accepted():
    assert AgentMessageValidator.validate(valid_message())["message_type"] == "task.request"


def test_missing_required_field_is_rejected():
    message = valid_message()
    del message["consent_scope"]

    with pytest.raises(AgentMessageError, match="Missing fields"):
        AgentMessageValidator.validate(message)


def test_unsupported_schema_version_is_rejected():
    message = valid_message()
    message["schema_version"] = "2.0"

    with pytest.raises(AgentMessageError, match="Unsupported schema_version"):
        AgentMessageValidator.validate(message)


def test_unsupported_message_type_is_rejected():
    message = valid_message()
    message["message_type"] = "agent.execute"

    with pytest.raises(AgentMessageError, match="Unsupported message_type"):
        AgentMessageValidator.validate(message)


def test_non_utc_or_timezone_naive_timestamp_is_rejected():
    message = valid_message()
    message["created_at"] = "2026-12-10T00:00:00"

    with pytest.raises(AgentMessageError, match="UTC"):
        AgentMessageValidator.validate(message)


def test_payload_and_evidence_types_are_checked():
    message = valid_message()
    message["payload"] = []

    with pytest.raises(AgentMessageError, match="payload"):
        AgentMessageValidator.validate(message)


def test_registry_can_be_used_to_reject_unknown_agents():
    registry = AgentRegistry()
    for agent_id in ("talent", "education"):
        registry.register({
            "agent_id": agent_id,
            "name": agent_id.title(),
            "description": "Test agent",
            "input_schema": {"type": "object"},
            "output_schema": {"type": "object"},
            "permissions": [],
        })

    message = valid_message()
    message["recipient_agent"] = "cash"

    with pytest.raises(AgentMessageError, match="Unknown recipient_agent"):
        AgentMessageValidator.validate(message, agent_registry=registry)



def test_explicit_trusted_coordinator_sender_is_accepted():
    message = valid_message()
    message["sender_agent"] = "central_intelligence"

    validated = AgentMessageValidator.validate(
        message,
        trusted_sender_ids=("central_intelligence",),
    )

    assert validated["sender_agent"] == "central_intelligence"


def test_unconfigured_coordinator_sender_is_rejected_by_registry():
    registry = AgentRegistry()
    for agent_id in ("talent", "education"):
        registry.register({
            "agent_id": agent_id,
            "name": agent_id.title(),
            "description": "Test agent",
            "input_schema": {"type": "object"},
            "output_schema": {"type": "object"},
            "permissions": [],
        })

    message = valid_message()
    message["sender_agent"] = "central_intelligence"

    with pytest.raises(AgentMessageError, match="Unknown sender_agent"):
        AgentMessageValidator.validate(message, agent_registry=registry)
