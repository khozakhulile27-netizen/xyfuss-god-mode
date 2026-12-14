from core.agent_catalog import (
    build_default_agent_registry,
    list_default_agent_definitions,
)


ORIGINAL_SEVEN = {
    "education",
    "cash",
    "health",
    "politics_civic",
    "guidance",
    "talent",
    "safety",
}

ADDITIONAL_SEVEN = {
    "research_evidence",
    "coding_engineering",
    "execution_delivery",
    "payment_revenue",
    "memory_learning",
    "opportunity_verification",
    "world_information",
}


def test_default_catalog_registers_all_fourteen_specialists():
    registry = build_default_agent_registry()

    assert registry.count() == 14
    assert {item["agent_id"] for item in registry.list_agents()} == (
        ORIGINAL_SEVEN | ADDITIONAL_SEVEN
    )


def test_original_seven_agents_are_preserved():
    registry = build_default_agent_registry()

    assert ORIGINAL_SEVEN.issubset(
        {item["agent_id"] for item in registry.list_agents()}
    )


def test_six_extensions_and_world_information_agent_are_additive():
    registry = build_default_agent_registry()

    assert ADDITIONAL_SEVEN.issubset(
        {item["agent_id"] for item in registry.list_agents()}
    )


def test_central_intelligence_is_not_counted_as_a_specialist():
    registry = build_default_agent_registry()

    assert not registry.exists("central_intelligence")
    assert registry.count() == 14


def test_every_definition_has_contracts_and_limited_permissions():
    for definition in list_default_agent_definitions():
        assert definition["input_schema"]["type"] == "object"
        assert definition["output_schema"]["type"] == "object"
        assert isinstance(definition["permissions"], list)
        assert all(permission.startswith("read:") for permission in definition["permissions"])


def test_each_registry_build_is_independent():
    first = build_default_agent_registry()
    second = build_default_agent_registry()
    first.unregister("talent")

    assert first.count() == 13
    assert second.count() == 14


def test_catalog_definitions_are_returned_as_copies():
    definitions = list_default_agent_definitions()
    definitions[0]["permissions"].append("execute:external_action")

    fresh = list_default_agent_definitions()
    assert "execute:external_action" not in fresh[0]["permissions"]
