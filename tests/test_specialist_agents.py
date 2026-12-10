from core.education_agent import EducationAgent
from core.talent_agent import TalentAgent


def message(agent_id, payload):
    return {"task_id": "task-agent-test", "recipient_agent": agent_id, "payload": payload}


def test_talent_agent_only_records_explicitly_reported_skills():
    result = TalentAgent().handle(message("talent", {
        "experience_context": {
            "reported_skills": ["cleaning", "cooking"],
            "evidence": ["user-described work experience"],
        }
    }))

    assert result["status"] == "completed"
    assert [item["skill"] for item in result["findings"]] == ["cleaning", "cooking"]
    assert all(item["evidence_status"] == "user_reported" for item in result["findings"])


def test_talent_agent_does_not_infer_skills_when_none_are_supplied():
    result = TalentAgent().handle(message("talent", {
        "experience_context": {"reported_skills": [], "evidence": []}
    }))

    assert result["status"] == "needs_input"
    assert result["findings"] == []
    assert "cannot infer" in result["limitations"][0]


def test_talent_agent_rejects_invalid_skill_input():
    try:
        TalentAgent().handle(message("talent", {
            "experience_context": {"reported_skills": "cooking"}
        }))
    except ValueError as error:
        assert "reported_skills" in str(error)
    else:
        raise AssertionError("Expected invalid reported_skills to be rejected")


def test_education_agent_builds_a_four_stage_learning_pathway():
    result = EducationAgent().handle(message("education", {
        "learning_goal": "basic computer skills"
    }))

    pathway = result["findings"][0]["pathway"]
    assert result["status"] == "completed"
    assert len(pathway) == 4
    assert pathway[0]["title"] == "Understand the foundations"
    assert "not an accredited curriculum" in result["limitations"][0]


def test_education_agent_requires_a_learning_goal():
    try:
        EducationAgent().handle(message("education", {"learning_goal": " "}))
    except ValueError as error:
        assert "learning_goal" in str(error)
    else:
        raise AssertionError("Expected an empty learning goal to be rejected")
