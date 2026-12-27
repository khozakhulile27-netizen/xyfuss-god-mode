"""Read-only integration health report for the shared XYFUSS kernel.

The report describes registered components and available communication paths.
It does not execute agents, expose private data, or grant permissions.
"""


class SystemIntegrationReport:
    def __init__(self, kernel):
        if kernel is None:
            raise ValueError("kernel is required")
        self.kernel = kernel

    def generate(self):
        kernel = self.kernel
        registry = getattr(kernel, "registry", None)
        services = getattr(registry, "services", {}) if registry else {}
        agent_registry = getattr(kernel, "agent_registry", None)
        coordinator = getattr(kernel, "agent_coordinator", None)
        event_bus = getattr(kernel, "event_bus", None)

        definitions = (
            agent_registry.list_agents()
            if agent_registry is not None and hasattr(agent_registry, "list_agents")
            else []
        )
        active = [
            item.get("agent_id")
            for item in definitions
            if coordinator is not None
            and coordinator.has_handler(item.get("agent_id"))
        ]
        waiting = [
            item.get("agent_id")
            for item in definitions
            if item.get("agent_id") not in active
        ]

        listeners = getattr(event_bus, "listeners", {}) if event_bus else {}
        global_listeners = getattr(event_bus, "global_listeners", []) if event_bus else []
        event_listener_count = sum(len(items) for items in listeners.values())

        components = {
            "service_registry": registry is not None,
            "central_intelligence": getattr(kernel, "central_intelligence", None) is not None,
            "conversation_gateway": "conversation_gateway" in services,
            "agent_registry": agent_registry is not None,
            "agent_coordinator": coordinator is not None,
            "event_bus": event_bus is not None,
            "challenge_registry": "challenge_registry" in services,
            "audit_log": "audit_log" in services,
        }
        required = (
            "service_registry",
            "central_intelligence",
            "conversation_gateway",
            "agent_registry",
            "agent_coordinator",
            "event_bus",
            "challenge_registry",
            "audit_log",
        )
        ready = all(components[name] for name in required) and len(active) == len(definitions)

        return {
            "status": "connected" if ready else "partial",
            "system": "XYFUSS-GOD-MODE",
            "architecture": "shared-kernel",
            "components": components,
            "services": {"registered": len(services)},
            "agents": {
                "registered": len(definitions),
                "handlers_active": len(active),
                "awaiting_handler": waiting,
            },
            "communication": {
                "central_dispatch_available": coordinator is not None,
                "event_bus_available": event_bus is not None,
                "event_types": len(listeners),
                "event_listeners": event_listener_count,
                "global_event_listeners": len(global_listeners),
                "mode": "validated in-process agent messages and shared event bus",
            },
            "owner_approval_required_for_external_actions": True,
            "limitations": [
                "This is a live component-wiring check, not proof that every external provider is reachable.",
                "Agent dispatch is bounded and in-process; it does not mean every agent runs continuously.",
                "External actions remain subject to separate authorisation and owner approval.",
            ],
        }
