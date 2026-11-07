"""Local-first private cloud foundation for Xyfuss.

This first layer inventories the machine running Xyfuss. It does not create
cloud accounts, provision remote servers, open network ports, or incur costs.
"""
from __future__ import annotations

import os
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class XyfussPrivateCloud:
    """Read-only inventory and health view of Xyfuss's local host."""

    def __init__(self, root_path: str | Path = ".") -> None:
        self.root_path = Path(root_path).expanduser().resolve()

    @staticmethod
    def _memory_bytes() -> dict[str, int | None]:
        """Return portable memory estimates where the OS exposes them."""
        try:
            page_size = int(os.sysconf("SC_PAGE_SIZE"))
            total_pages = int(os.sysconf("SC_PHYS_PAGES"))
            available_pages = int(os.sysconf("SC_AVPHYS_PAGES"))
            return {
                "total": page_size * total_pages,
                "available": page_size * available_pages,
            }
        except (AttributeError, OSError, TypeError, ValueError):
            return {"total": None, "available": None}

    def inspect_host(self) -> dict[str, Any]:
        """Collect local machine facts without contacting external services."""
        usage = shutil.disk_usage(self.root_path)
        memory = self._memory_bytes()
        return {
            "provider": "self-hosted-local",
            "control_plane": "xyfuss-private-cloud",
            "host": {
                "operating_system": platform.system() or "unknown",
                "os_release": platform.release() or "unknown",
                "architecture": platform.machine() or "unknown",
                "python_version": platform.python_version(),
                "cpu_count": os.cpu_count(),
            },
            "memory_bytes": memory,
            "storage": {
                "path": str(self.root_path),
                "total_bytes": usage.total,
                "used_bytes": usage.used,
                "free_bytes": usage.free,
                "free_percent": (
                    round((usage.free / usage.total) * 100, 2)
                    if usage.total
                    else None
                ),
            },
            "network": {
                "mode": "not-configured",
                "external_connections_attempted": False,
            },
            "observed_at": datetime.now(timezone.utc).isoformat(),
        }

    def health_check(self) -> dict[str, Any]:
        """Evaluate local resource visibility; never changes host settings."""
        inventory = self.inspect_host()
        checks: list[dict[str, str]] = [
            {"name": "control_plane", "status": "healthy",
             "detail": "Private-cloud inventory service is running."},
            {"name": "compute_visibility", "status": "healthy",
             "detail": "CPU count is available."
             if inventory["host"]["cpu_count"]
             else "CPU count is unavailable."},
            {"name": "storage_visibility", "status": "healthy",
             "detail": "Local storage usage is readable."},
            {"name": "network", "status": "not_configured",
             "detail": "No cloud network or external endpoint is configured."},
        ]
        free_percent = inventory["storage"]["free_percent"]
        if free_percent is not None and free_percent < 10:
            checks[2] = {
                "name": "storage_visibility",
                "status": "warning",
                "detail": "Less than 10% free storage remains on the project volume.",
            }
        if inventory["memory_bytes"]["total"] is None:
            checks.append({
                "name": "memory_visibility",
                "status": "unknown",
                "detail": "This operating system does not expose portable memory metrics.",
            })
        else:
            checks.append({
                "name": "memory_visibility",
                "status": "healthy",
                "detail": "Physical memory metrics are readable.",
            })
        overall = (
            "warning" if any(item["status"] == "warning" for item in checks)
            else "healthy"
        )
        return {
            "overall": overall,
            "mode": "local_only",
            "checks": checks,
            "inventory": inventory,
        }

    def status(self) -> dict[str, Any]:
        """Return a concise, machine-readable private-cloud status."""
        health = self.health_check()
        inventory = health["inventory"]
        return {
            "name": "XyfussPrivateCloud",
            "status": health["overall"],
            "mode": health["mode"],
            "provider": inventory["provider"],
            "compute": inventory["host"]["cpu_count"],
            "memory_bytes": inventory["memory_bytes"],
            "storage_free_bytes": inventory["storage"]["free_bytes"],
            "network": inventory["network"]["mode"],
            "capabilities": [
                "local_host_inventory",
                "local_resource_health",
                "self_hosted_control_plane_foundation",
            ],
            "not_yet_available": [
                "remote_node_provisioning",
                "distributed_compute",
                "cloud_networking",
                "object_storage",
                "high_availability",
                "public_cloud_api_compatibility",
            ],
        }
