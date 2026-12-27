from core.conversation_intent_planner import ConversationIntentPlanner


def definitions():
    return [
        {"agent_id": "education", "name": "Education Agent"},
        {"agent_id": "cash", "name": "Cash Agent"},
        {"agent_id": "guidance", "name": "Guidance Agent"},
        {"agent_id": "safety", "name": "Safety Agent"},
        {"agent_id": "coding_engineering", "name": "Coding and Engineering Agent"},
        {"agent_id": "execution_delivery", "name": "Execution and Delivery Agent"},
        {"agent_id": "opportunity_verification", "name": "Opportunity Verification Agent"},
        {"agent_id": "world_information", "name": "World Information Agent"},
    ]


def test_routes_coding_request_to_engineering_and_context():
    plan = ConversationIntentPlanner(definitions()).plan(
        "Help me debug the XYFUSS kernel and run Python tests."
    )
    assert "coding_engineering" in plan["selected_agent_ids"]
    assert plan["selected_agent_ids"] == ["coding_engineering"]
    assert "cash" not in plan["selected_agent_ids"]
    assert plan["status"] == "planned"


def test_routes_job_request_to_cash_and_verification():
    plan = ConversationIntentPlanner(definitions()).plan(
        "Help me find a legitimate job opportunity and verify the vacancy."
    )
    assert "cash" in plan["selected_agent_ids"]
    assert "opportunity_verification" in plan["selected_agent_ids"]


def test_consequential_action_language_adds_safety_without_authorizing():
    plan = ConversationIntentPlanner(definitions()).plan(
        "Publish the campaign and send the customer message."
    )
    assert "safety" in plan["selected_agent_ids"]
    assert plan["consequential_action_language_detected"] is True
    assert any("does not grant permission" in item for item in plan["limitations"])


def test_general_request_uses_small_fallback():
    plan = ConversationIntentPlanner(definitions()).plan("Hello, can you help?")
    assert plan["selected_agent_ids"] == ["guidance", "world_information"]


def test_rejects_empty_request():
    import pytest

    with pytest.raises(ValueError):
        ConversationIntentPlanner(definitions()).plan("  ")
