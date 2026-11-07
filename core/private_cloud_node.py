"""Safe node inventory for the Xyfuss self-hosted private cloud.

This milestone tracks the machine running Xyfuss. It does not accept remote
agents, execute workloads, open listeners, or provision infrastructure.
"""
from __future__ import annotations

import platform
import uuid
from datetime import datetime, timezone
from typing import Any, Callable


class PrivateCloudNodeManager:
    """In-memory registry for explicitly observed self-hosted compute nodes."""

    def __init__(self, inventory_provider: Callable[[], dict[str, Any]]) -> None:
        if not callable(inventory_provider):
            raise TypeError("inventory_provider must be callable")
        self._inventory_provider = inventory_provider
        self._nodes: dict[str, dict[str, Any]] = {}

    def register_local_node(self, name: str = "xyfuss-local") -> dict[str, Any]:
        """Register/update this host from a trusted local inventory provider."""
        clean_name = str(name).strip()
        if not clean_name:
            raise ValueError("Node name cannot be empty")

        inventory = self._inventory_provider()
        if not isinstance(inventory, dict) or "host" not in inventory:
            raise ValueError("Inventory provider returned an invalid host record")

        host = inventory["host"]
        memory = inventory.get("memory_bytes", {})
        storage = inventory.get("storage", {})
        node_id = next(
            (
                key for key, value in self._nodes.items()
                if value.get("name") == clean_name and value.get("scope") == "local"
            ),
            None,
        ) or str(uuid.uuid4())

        record = {
            "node_id": node_id,
            "name": clean_name,
            "scope": "local",
            "status": "online",
            "trust": "local_observation",
            "operating_system": host.get("operating_system", "unknown"),
            "architecture": host.get("architecture", "unknown"),
            "cpu_count": host.get("cpu_count"),
            "memory_total_bytes": memory.get("total"),
            "memory_available_bytes": memory.get("available"),
            "storage_free_bytes": storage.get("free_bytes"),
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "workload_execution": "disabled",
        }
        self._nodes[node_id] = record
        return dict(record)

    def list_nodes(self) -> list[dict[str, Any]]:
        """Return copies so callers cannot mutate registry state."""
        return [dict(node) for node in self._nodes.values()]

    def status(self) -> dict[str, Any]:
        nodes = self.list_nodes()
        return {
            "name": "XyfussPrivateCloudNodeManager",
            "registered_nodes": len(nodes),
            "online_nodes": sum(node["status"] == "online" for node in nodes),
            "remote_enrollment": "not_available",
            "workload_execution": "disabled",
            "nodes": nodes,
        }
