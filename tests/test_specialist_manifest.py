import json
from pathlib import Path

from core.agent_catalog import (
    _MANIFEST_PATH,
    build_default_agent_registry,
    list_default_agent_definitions,
    load_specialist_manifest,
)


def test_python_catalogue_loads_the_shared_versioned_manifest():
    manifest = load_specialist_manifest()

    assert manifest["manifest_id"] == "xyfuss-specialist-contract"
    assert manifest["manifest_version"] == "1.0.0"
    assert manifest["counts"] == {
        "python_agents": 16,
        "browser_agents": 15,
        "kernel_only_agents": 1,
    }
    assert len(list_default_agent_definitions()) == 16
    assert build_default_agent_registry().count() == 16


def test_every_python_agent_is_accounted_for_in_the_manifest():
    manifest = load_specialist_manifest()
    python_ids = {
        item["python"]["agent_id"]
        for item in manifest["specialists"]
        if item["python"]["enabled"] is True
    }
    definitions = {item["agent_id"] for item in list_default_agent_definitions()}

    assert python_ids == definitions
    assert "central_intelligence" not in python_ids


def test_browser_agents_have_explicit_python_mappings_and_read_only_contracts():
    manifest = load_specialist_manifest()
    browser_agents = [
        item for item in manifest["specialists"]
        if item["browser"]["enabled"] is True
    ]

    assert len(browser_agents) == 15
    assert all(item["browser"]["effect"] == "read" for item in browser_agents)
    assert all(item["browser"]["agent_id"] for item in browser_agents)
    assert all(item["python"]["agent_id"] for item in browser_agents)
    assert all(
        permission.startswith("read:")
        for item in manifest["specialists"]
        for permission in item["python"]["permissions"]
    )


def test_world_information_is_explicitly_kernel_only():
    manifest = load_specialist_manifest()
    item = next(entry for entry in manifest["specialists"] if entry["id"] == "world_information")

    assert item["python"]["enabled"] is True
    assert item["python"]["agent_id"] == "world_information"
    assert item["browser"]["enabled"] is False
    assert item["browser"]["agent_id"] is None


def test_politics_browser_id_maps_to_python_politics_civic():
    manifest = load_specialist_manifest()
    item = next(entry for entry in manifest["specialists"] if entry["browser"]["agent_id"] == "politics")

    assert item["id"] == "politics_civic"
    assert item["python"]["agent_id"] == "politics_civic"


def test_manifest_file_is_valid_json_and_path_is_repository_relative():
    assert _MANIFEST_PATH.is_file()
    loaded = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    assert loaded["manifest_id"] == "xyfuss-specialist-contract"


def test_manifest_names_and_browser_output_contracts_are_explicit():
    manifest = load_specialist_manifest()
    definitions = {
        item["agent_id"]: item
        for item in list_default_agent_definitions()
    }
    for item in manifest["specialists"]:
        python = item["python"]
        assert python["name"] == definitions[python["agent_id"]]["name"]
        if item["browser"]["enabled"]:
            schema = item["browser"]["output_schema"]
            assert schema["type"] == "object"
            success = next(branch for branch in schema["oneOf"] if branch["properties"]["ok"]["const"] is True)
            failure = next(branch for branch in schema["oneOf"] if branch["properties"]["ok"]["const"] is False)
            assert {"ok", "agent_id", "status", "output", "safety_boundaries", "limitations"}.issubset(success["required"])
            assert {"ok", "agent_id", "error"}.issubset(failure["required"])
