"""Registry for XYFUSS specialist-agent identities and contracts.

This registry stores metadata only. It does not execute agents, grant runtime
permissions, or provide inter-agent messaging.
"""

from copy import deepcopy
import re


class AgentRegistryError(ValueError):
    """Raised when an agent definition is invalid or conflicts with the registry."""


class AgentRegistry:
    REQUIRED_FIELDS = (
        "agent_id",
        "name",
        "description",
        "input_schema",
        "output_schema",
        "permissions",
    )

    AGENT_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]{1,63}$")

    def __init__(self):
        self._agents = {}

    def register(self, definition):
        """Register an agent definition; duplicate IDs are rejected."""
        if not isinstance(definition, dict):
            raise AgentRegistryError("Agent definition must be a dictionary.")

        missing = [
            field for field in self.REQUIRED_FIELDS
            if field not in definition
        ]
        if missing:
            raise AgentRegistryError(
                "Missing required agent fields: " + ", ".join(missing)
            )

        agent_id = definition["agent_id"]
        if not isinstance(agent_id, str) or not self.AGENT_ID_PATTERN.fullmatch(agent_id):
            raise AgentRegistryError(
                "agent_id must be 2-64 lowercase letters, numbers, or underscores "
                "and must start with a letter."
            )

        for field in ("name", "description", "input_schema", "output_schema"):
            value = definition[field]
            if not isinstance(value, (str, dict)) or not value:
                raise AgentRegistryError(
                    f"{field} must be a non-empty string or dictionary."
                )

        permissions = definition["permissions"]
        if (
            not isinstance(permissions, list)
            or any(not isinstance(item, str) or not item.strip() for item in permissions)
            or len(permissions) != len(set(permissions))
        ):
            raise AgentRegistryError(
                "permissions must be a list of unique, non-empty strings."
            )

        if agent_id in self._agents:
            raise AgentRegistryError(f"Agent already registered: {agent_id}")

        stored = deepcopy(definition)
        stored.setdefault("status", "defined")
        self._agents[agent_id] = stored
        return deepcopy(stored)

    def get(self, agent_id):
        """Return a copy of an agent definition, or None."""
        if not isinstance(agent_id, str):
            return None
        definition = self._agents.get(agent_id.lower())
        return deepcopy(definition) if definition is not None else None

    def exists(self, agent_id):
        """Return whether an agent ID is registered."""
        return isinstance(agent_id, str) and agent_id.lower() in self._agents

    def unregister(self, agent_id):
        """Remove an agent definition. Returns True when one was removed."""
        if not isinstance(agent_id, str):
            return False
        return self._agents.pop(agent_id.lower(), None) is not None

    def list_agents(self):
        """Return registered definitions in stable ID order."""
        return [
            deepcopy(self._agents[agent_id])
            for agent_id in sorted(self._agents)
        ]

    def count(self):
        return len(self._agents)
