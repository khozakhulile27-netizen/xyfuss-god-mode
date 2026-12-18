from core.agent_catalog import build_default_agent_registry
from core.agent_coordinator import AgentCoordinator
from core.education_agent import EducationAgent
from core.talent_agent import TalentAgent


def envelope(sender, recipient, message_id, payload):
    return {
        "schema_version": "1.0",
        "message_id": message_id,
        "task_id": "talent-education-slice-001",
        "sender_agent": sender,
        "recipient_agent": recipient,
        "message_type": "task.request",
        "created_at": "2026-12-10T00:00:00Z",
        "purpose": "Run the first Talent and Education specialist workflow",
        "payload": payload,
        "evidence": [],
        "limitations": [],
        "requested_action": "Return a structured specialist result only",
        "sensitivity": "personal",
        "consent_scope": "Use only for this test task",
    }


def test_talent_and_education_work_through_the_agent_coordinator():
    registry = build_default_agent_registry()
    coordinator = AgentCoordinator(registry)
    coordinator.register_handler("talent", TalentAgent().handle)
    coordinator.register_handler("education", EducationAgent().handle)

    talent_result = coordinator.dispatch(envelope(
        "guidance",
        "talent",
        "msg-talent-001",
        {
            "experience_context": {
                "reported_skills": ["cooking", "farm work"],
                "evidence": ["user-provided experience summary"],
            }
        },
    ))
    assert talent_result["agent_id"] == "talent"
    assert talent_result["status"] == "completed"

    # The coordinator is not yet registered as a specialist identity, so this
    # test uses an existing registered agent as the sender.
    education_result = coordinator.dispatch(envelope(
        "guidance",
        "education",
        "msg-education-001",
        {"learning_goal": "basic food safety"},
    ))
    assert education_result["agent_id"] == "education"
    assert education_result["status"] == "completed"
    assert len(education_result["findings"][0]["pathway"]) == 4
