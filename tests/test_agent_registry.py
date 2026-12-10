import pytest

from core.agent_registry import AgentRegistry, AgentRegistryError


def definition(agent_id="talent"):
    return {
        "agent_id": agent_id,
        "name": "Talent Agent",
        "description": "Identifies demonstrated skills and development needs.",
        "input_schema": {"type": "object"},
        "output_schema": {"type": "object"},
        "permissions": ["read:task_context"],
    }


def test_register_and_retrieve_agent():
    registry = AgentRegistry()

    registered = registry.register(definition())

    assert registered["agent_id"] == "talent"
    assert registered["status"] == "defined"
    assert registry.exists("talent")
    assert registry.get("talent")["name"] == "Talent Agent"


def test_duplicate_agent_id_is_rejected():
    registry = AgentRegistry()
    registry.register(definition())

    with pytest.raises(AgentRegistryError, match="already registered"):
        registry.register(definition())


def test_invalid_agent_id_is_rejected():
    registry = AgentRegistry()

    with pytest.raises(AgentRegistryError, match="Invalid agent_id"):
        registry.register(definition("Talent Agent"))


def test_missing_required_field_is_rejected():
    registry = AgentRegistry()
    invalid = definition()
    del invalid["permissions"]

    with pytest.raises(AgentRegistryError, match="Missing fields"):
        registry.register(invalid)


def test_duplicate_or_empty_permissions_are_rejected():
    registry = AgentRegistry()
    invalid = definition()
    invalid["permissions"] = ["read:task_context", "read:task_context"]

    with pytest.raises(AgentRegistryError, match="permissions"):
        registry.register(invalid)


def test_registry_returns_copies_not_internal_mutable_state():
    registry = AgentRegistry()
    original = definition()
    registry.register(original)

    fetched = registry.get("talent")
    fetched["permissions"].append("execute:external_action")

    assert registry.get("talent")["permissions"] == ["read:task_context"]


def test_list_agents_is_sorted_and_unregister_works():
    registry = AgentRegistry()
    registry.register(definition("talent"))
    registry.register(definition("education"))

    assert [item["agent_id"] for item in registry.list_agents()] == [
        "education",
        "talent",
    ]
    assert registry.count() == 2
    assert registry.unregister("talent") is True
    assert registry.unregister("talent") is False
    assert registry.count() == 1
