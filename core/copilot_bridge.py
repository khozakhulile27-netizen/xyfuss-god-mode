"""
XYFUSS COPILOT BRIDGE — BRIDGE 1

Purpose:
Expose the existing Xyfuss capabilities through one stable interface.

Design rules:
- Do not replace existing Xyfuss components.
- Do not duplicate the capability system.
- Use the existing CapabilityRegistry.
- Return structured results suitable for an online/copilot layer.
- Keep execution controlled and auditable.
"""

from datetime import datetime

from core.capability_registry import CapabilityRegistry
from core.service_registry import ServiceRegistry


class CopilotBridge:
    """Stable gateway between an external copilot and Xyfuss."""

    VERSION = "0.1.0"

    def __init__(
        self,
        capability_registry=None,
        service_registry=None,
    ):
        self.capability_registry = (
            capability_registry
            if capability_registry is not None
            else CapabilityRegistry()
        )

        self.service_registry = (
            service_registry
            if service_registry is not None
            else ServiceRegistry()
        )

    # =========================================================
    # BRIDGE STATUS
    # =========================================================

    def status(self):
        """Return bridge health and basic Xyfuss capability information."""

        capabilities = self._capability_names()

        return {
            "bridge": "copilot_bridge",
            "version": self.VERSION,
            "status": "READY",
            "timestamp": datetime.now().isoformat(),
            "capability_count": len(capabilities),
            "capabilities": capabilities,
        }

    # =========================================================
    # CAPABILITY DISCOVERY
    # =========================================================

    def discover_capabilities(self):
        """Expose capabilities already registered inside Xyfuss."""

        return {
            "status": "SUCCESS",
            "capabilities": self._capability_names(),
        }

    def _capability_names(self):
        """Safely obtain registered capability names."""

        registry = self.capability_registry

        if hasattr(registry, "capabilities"):
            capabilities = registry.capabilities

            if isinstance(capabilities, dict):
                return sorted(str(name) for name in capabilities.keys())

        return []

    # =========================================================
    # CAPABILITY LOOKUP
    # =========================================================

    def get_capability(self, name):
        """Return one existing Xyfuss capability."""

        name = str(name or "").strip()

        if not name:
            return {
                "status": "ERROR",
                "error": "Capability name is required.",
            }

        capability = self.capability_registry.get(name)

        if capability is None:
            return {
                "status": "NOT_FOUND",
                "capability": name,
            }

        return {
            "status": "SUCCESS",
            "capability": capability,
        }

    # =========================================================
    # SAFE EXECUTION ENTRY POINT
    # =========================================================

    def _execute_project_management(self, capability, action="status", **kwargs):
        """
        Execute a controlled project-management action using
        existing Xyfuss services.

        The first adapter is intentionally read-only.
        """
        action = str(action or "status").strip().lower()

        allowed_actions = {
            "status",
            "view_tasks",
            "suggestions",
            "add_task",
            "update_progress",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "project_management",
                "action": action,
                "message": (
                    "Only read-only project-management actions are enabled "
                    "in this execution adapter."
                ),
            }

        project_tracker = self.service_registry.get("project_tracker")
        task_manager = self.service_registry.get("task_manager")

        missing = []

        if project_tracker is None:
            missing.append("project_tracker")

        if task_manager is None:
            missing.append("task_manager")

        if missing:
            return {
                "status": "ERROR",
                "capability_name": "project_management",
                "action": action,
                "missing_services": missing,
            }

        if action == "status":
            task_status = task_manager.status()

            return {
                "status": "SUCCESS",
                "capability_name": "project_management",
                "action": action,
                "services": [
                    "project_tracker",
                    "task_manager",
                ],
                "project_tracker": {
                    "service": "project_tracker",
                    "status": "AVAILABLE",
                },
                "task_manager": {
                    "service": "task_manager",
                    "status": "AVAILABLE",
                    "result": task_status,
                },
                "message": (
                    "Project management status executed through "
                    "existing Xyfuss services."
                ),
            }

        if action == "view_tasks":
            result = task_manager.view_tasks()

            return {
                "status": "SUCCESS",
                "capability_name": "project_management",
                "action": action,
                "service": "task_manager",
                "result": result,
                "message": (
                    "Tasks retrieved through the existing Xyfuss "
                    "TaskManager service."
                ),
            }

        if action == "suggestions":
            limit = kwargs.get("limit", 3)

            try:
                limit = int(limit)
            except (TypeError, ValueError):
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "limit must be an integer.",
                }

            if limit < 1:
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "limit must be at least 1.",
                }

            result = task_manager.suggest_next_tasks(limit=limit)

            return {
                "status": "SUCCESS",
                "capability_name": "project_management",
                "action": action,
                "service": "task_manager",
                "limit": limit,
                "result": result,
                "message": (
                    "Task suggestions generated through the existing "
                    "Xyfuss TaskManager service."
                ),
            }

        if action == "add_task":
            task = kwargs.get("task")
            priority = kwargs.get("priority")
            customer_id = kwargs.get("customer_id")

            if task is None or not str(task).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "task is required.",
                }

            if priority is None or not str(priority).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "priority is required.",
                }

            priority = str(priority).strip().lower()

            if priority not in task_manager.VALID_PRIORITIES:
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": (
                        "Invalid priority. Use high, medium, or low."
                    ),
                }

            result = task_manager.add_task(
                task=str(task).strip(),
                priority=priority,
                save=True,
                customer_id=customer_id,
            )

            return {
                "status": "SUCCESS",
                "capability_name": "project_management",
                "action": action,
                "service": "task_manager",
                "result": result,
                "message": (
                    "Task added through the existing Xyfuss "
                    "TaskManager service."
                ),
            }

        if action == "update_progress":
            number = kwargs.get("number")
            progress = kwargs.get("progress")

            if number is None:
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "number is required.",
                }

            if progress is None:
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "progress is required.",
                }

            try:
                number = int(number)
                progress = int(progress)
            except (TypeError, ValueError):
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "number and progress must be integers.",
                }

            if number < 1:
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "number must be at least 1.",
                }

            if not 0 <= progress <= 100:
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "progress must be between 0 and 100.",
                }

            result = task_manager.update_progress(
                number=number,
                progress=progress,
                save=True,
            )

            if result is None:
                return {
                    "status": "ERROR",
                    "capability_name": "project_management",
                    "action": action,
                    "error": "Task could not be updated.",
                }

            return {
                "status": "SUCCESS",
                "capability_name": "project_management",
                "action": action,
                "service": "task_manager",
                "task_number": number,
                "progress": progress,
                "result": result,
                "message": (
                    "Task progress updated through the existing "
                    "Xyfuss TaskManager service."
                ),
            }

    def execute(self, capability_name, **kwargs):
        """
        Controlled execution entry point.

        Resolve the registered capability and route it to its
        controlled execution adapter when one is available.
        """

        result = self.get_capability(capability_name)

        if result["status"] != "SUCCESS":
            return result

        capability = result["capability"]
        name = str(capability.get("name", capability_name)).strip().lower()

        if name == "project_management":
            return self._execute_project_management(
                capability,
                **kwargs
            )

        return {
            "status": "READY_FOR_EXECUTION",
            "capability_name": capability_name,
            "capability": capability,
            "arguments": kwargs,
            "message": (
                "Capability resolved successfully. "
                "No execution adapter is registered for this capability yet."
            ),
        }


# =============================================================
# SIMPLE PROGRAMMATIC ENTRY POINT
# =============================================================

def create_bridge():
    """Create a standard Xyfuss Copilot Bridge."""

    return CopilotBridge()


if __name__ == "__main__":
    bridge = create_bridge()

    print("\n===== XYFUSS COPILOT BRIDGE =====")

    status = bridge.status()

    print(f"Bridge: {status['bridge']}")
    print(f"Version: {status['version']}")
    print(f"Status: {status['status']}")
    print(f"Capabilities: {status['capability_count']}")

    for capability in status["capabilities"]:
        print(f"  - {capability}")
