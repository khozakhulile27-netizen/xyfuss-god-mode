from datetime import datetime, timezone

import pytest

from core.agent_catalog import build_default_agent_registry, list_default_agent_definitions
from core.agent_coordinator import AgentCoordinator
from core.central_intelligence import CentralIntelligence, CentralIntelligenceError


def response(agent_id, message):
    return {
        "task_id": message["task_id"],
        "agent_id": agent_id,
        "status": "completed",
        "summary": agent_id + " reviewed the task",
        "findings": [{"agent": agent_id, "note": "structured finding"}],
        "limitations": [],
        "risk_flags": [],
        "recommended_next_step": "Pass findings to the next specialist.",
        "requires_human_approval": False,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


class RecordingEventBus:
    def __init__(self):
        self.events = []

    def publish(self, name, data=None):
        self.events.append((name, data))


class RecordingAuditLog:
    def __init__(self):
        self.entries = []

    def record(self, event, category="system", data=None):
        self.entries.append((event, category, data))


def build_collaborator():
    registry = build_default_agent_registry()
    coordinator = AgentCoordinator(
        registry,
        trusted_sender_ids=("central_intelligence",),
    )
    received = []

    def first(message):
        received.append(("cash", message))
        return response("cash", message)

    def second(message):
        received.append(("marketing", message))
        return response("marketing", message)

    coordinator.register_handler("cash", first)
    coordinator.register_handler("marketing", second)
    events = RecordingEventBus()
    audit = RecordingAuditLog()
    intelligence = CentralIntelligence(
        coordinator,
        list_default_agent_definitions(),
        event_bus=events,
        audit_log=audit,
    )
    return intelligence, received, events, audit


def test_selected_agents_receive_a_mediated_sequential_handoff():
    intelligence, received, events, audit = build_collaborator()

    result = intelligence.collaborate(
        "Review a new business opportunity.",
        ["cash", "marketing"],
    )

    assert result["status"] == "completed"
    assert result["execution_mode"] == "sequential_mediated_agent_handoffs"
    assert result["agents_completed_or_partial"] == 2
    assert received[0][1]["sender_agent"] == "central_intelligence"
    assert received[1][1]["sender_agent"] == "cash"
    assert received[1][1]["payload"]["task_context"]["prior_agent_reports"][0]["agent_id"] == "cash"
    assert len(result["combined_findings"]) == 2
    assert received[1][1]["payload"]["task_context"]["peer_review_instruction"]
    assert received[1][1]["payload"]["task_context"]["prior_agent_reports"][0]["findings"]
    assert result["evidence_review"]["items_reviewed"] == 2
    assert result["evidence_review"]["verified"] is False
    assert result["evidence_review"]["status"] == "source_check_required"
    assert result["conflict_review"]["conflict_count"] == 0
    assert any(name == "collaboration.evidence_reviewed" for name, _ in events.events)
    assert any(item[0] == "collaboration.evidence_reviewed" for item in audit.entries)
    assert any(name == "agent.collaboration.message_sent" for name, _ in events.events)
    assert any(item[0] == "collaboration.completed" for item in audit.entries)


def test_missing_handler_is_reported_without_fabricating_findings():
    intelligence, _, _, _ = build_collaborator()

    result = intelligence.collaborate(
        "Review this task.",
        ["cash", "education"],
    )

    education = next(item for item in result["reports"] if item["agent_id"] == "education")
    assert result["status"] == "partial"
    assert education["status"] == "not_implemented"
    assert education["findings"] == []


def test_unknown_or_duplicate_agents_are_rejected():
    intelligence, _, _, _ = build_collaborator()

    with pytest.raises(CentralIntelligenceError, match="registered"):
        intelligence.collaborate("Review this.", ["not_a_real_agent"])
    with pytest.raises(CentralIntelligenceError, match="Duplicate"):
        intelligence.collaborate("Review this.", ["cash", "cash"])


def test_empty_collaboration_request_is_rejected():
    intelligence, _, _, _ = build_collaborator()

    with pytest.raises(CentralIntelligenceError):
        intelligence.collaborate(" ", ["cash"])



def test_explicit_agent_contradictions_are_reported_for_review():
    intelligence, received, events, audit = build_collaborator()

    # Replace the second specialist handler with one that reports an explicit
    # contradiction to be surfaced, not automatically resolved.
    def second_with_contradiction(message):
        result = response("marketing", message)
        result["contradictions"] = [
            {"with_agent": "cash", "claim": "The estimated margin differs."}
        ]
        return result

    intelligence.agent_coordinator.unregister_handler("marketing")
    intelligence.agent_coordinator.register_handler("marketing", second_with_contradiction)

    result = intelligence.collaborate("Review the opportunity.", ["cash", "marketing"])

    assert result["conflict_review"]["conflict_count"] == 1
    assert result["conflict_review"]["conflicts"][0]["agent_id"] == "marketing"
    assert result["evidence_review"]["verified"] is False
