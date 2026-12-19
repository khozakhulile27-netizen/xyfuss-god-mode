"""Canonical XYFUSS specialist registry loaded from the shared versioned manifest.

The manifest is also imported by the browser challenge. Central Intelligence is
a coordinator, not a specialist. Runtime permissions remain enforced elsewhere.
"""
import json
from copy import deepcopy
from pathlib import Path

from core.agent_registry import AgentRegistry

_MANIFEST_PATH = (
    Path(__file__).resolve().parents[1]
    / "hackathon"
    / "open-agentic-web"
    / "specialist-manifest.json"
)


def load_specialist_manifest():
    """Load and validate the shared specialist contract."""
    try:
        manifest = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Unable to load XYFUSS specialist manifest: {exc}") from exc
    if manifest.get("manifest_id") != "xyfuss-specialist-contract":
        raise RuntimeError("Unsupported XYFUSS specialist manifest identity.")
    if manifest.get("manifest_version") != "1.0.0":
        raise RuntimeError("Unsupported XYFUSS specialist manifest version.")
    specialists = manifest.get("specialists")
    if not isinstance(specialists, list) or not specialists:
        raise RuntimeError("Specialist manifest must contain a non-empty specialists list.")
    ids = [item.get("python", {}).get("agent_id") for item in specialists if isinstance(item, dict)]
    if len(ids) != len(specialists) or any(not isinstance(item, str) or not item for item in ids):
        raise RuntimeError("Every manifest specialist must define a Python agent identity.")
    if len(ids) != len(set(ids)):
        raise RuntimeError("Specialist manifest contains duplicate Python agent identities.")
    browser_ids = [
        item.get("browser", {}).get("agent_id")
        for item in specialists
        if item.get("browser", {}).get("enabled") is True
    ]
    if len(browser_ids) != len(set(browser_ids)):
        raise RuntimeError("Specialist manifest contains duplicate browser agent identities.")
    return manifest


def list_default_agent_definitions():
    """Return defensive copies of the Python definitions in the shared manifest."""
    definitions = []
    for item in load_specialist_manifest()["specialists"]:
        python = item["python"]
        if python.get("enabled") is not True:
            continue
        definitions.append({
            "agent_id": python["agent_id"],
            "name": python["name"],
            "description": python["description"],
            "input_schema": deepcopy(python["input_schema"]),
            "output_schema": deepcopy(python["output_schema"]),
            "permissions": list(python["permissions"]),
        })
    return definitions


def build_default_agent_registry():
    """Build a fresh registry from the shared manifest."""
    registry = AgentRegistry()
    for definition in list_default_agent_definitions():
        registry.register(definition)
    return registry
