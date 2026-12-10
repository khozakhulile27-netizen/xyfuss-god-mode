import pytest

from core.agent_response import AgentResponseError, AgentResponseValidator


def valid_response():
    return {
        "task_id": "task-001",
        "agent_id": "education",
        "status": "completed",
        "summary": "A beginner learning pathway is available.",
        "findings": [{"claim": "Start with safety fundamentals", "evidence": []}],
        "limitations": ["No formal assessment has been performed."],
        "risk_flags": [],
        "recommended_next_step": "Review the pathway.",
        "requires_human_approval": False,
        "created_at": "2026-12-10T00:00:00Z",
    }


def test_valid_response_is_accepted():
    assert AgentResponseValidator.validate(valid_response())["status"] == "completed"


def test_missing_field_is_rejected():
    response = valid_response()
    del response["findings"]

    with pytest.raises(AgentResponseError, match="Missing fields"):
        AgentResponseValidator.validate(response)


def test_unknown_status_is_rejected():
    response = valid_response()
    response["status"] = "done"

    with pytest.raises(AgentResponseError, match="status"):
        AgentResponseValidator.validate(response)


def test_findings_must_be_structured_dictionaries():
    response = valid_response()
    response["findings"] = ["unstructured finding"]

    with pytest.raises(AgentResponseError, match="findings"):
        AgentResponseValidator.validate(response)


def test_limitations_must_be_non_empty_strings():
    response = valid_response()
    response["limitations"] = [""]

    with pytest.raises(AgentResponseError, match="limitations"):
        AgentResponseValidator.validate(response)


def test_approval_flag_must_be_boolean():
    response = valid_response()
    response["requires_human_approval"] = "no"

    with pytest.raises(AgentResponseError, match="boolean"):
        AgentResponseValidator.validate(response)


def test_timestamp_must_include_utc_timezone():
    response = valid_response()
    response["created_at"] = "2026-12-10T00:00:00"

    with pytest.raises(AgentResponseError, match="UTC"):
        AgentResponseValidator.validate(response)
