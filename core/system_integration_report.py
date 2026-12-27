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
            "kernel_service_router": "kernel_service_router" in services,
            "conversation_intent_planner": "conversation_intent_planner" in services,
            "agent_registry": agent_registry is not None,
            "agent_coordinator": coordinator is not None,
            "event_bus": event_bus is not None,
            "challenge_registry": "challenge_registry" in services,
            "opportunity_delivery_intelligence": "opportunity_delivery_intelligence" in services,
            "funding_opportunity_intelligence": "funding_opportunity_intelligence" in services,
            "client_discovery_service": "client_discovery_service" in services,
            "github_repository_reader": "github_repository_reader" in services,
            "remote_repository_analyzer": "remote_repository_analyzer" in services,
            "job_seeker_registry": "job_seeker_registry" in services,
            "job_opportunity_bridge": "job_opportunity_bridge" in services,
            "no_matric_opportunity_engine": "no_matric_opportunity_engine" in services,
            "project_workspace_manager": "project_workspace_manager" in services,
            "project_intake": "project_intake" in services,
            "multi_file_change_engine": "multi_file_change_engine" in services,
            "web_app_scaffold_builder": "web_app_scaffold_builder" in services,
            "project_verification_engine": "project_verification_engine" in services,
            "project_preview_runtime": "project_preview_runtime" in services,
            "isolated_project_runner": "isolated_project_runner" in services,
            "evolution_architect": "evolution_architect" in services,
            "evolution_build_coordinator": "evolution_build_coordinator" in services,
            "coding_proposal_provider": "coding_proposal_provider" in services,
            "audit_log": "audit_log" in services,
        }
        required = (
            "service_registry",
            "central_intelligence",
            "conversation_gateway",
            "kernel_service_router",
            "conversation_intent_planner",
            "agent_registry",
            "agent_coordinator",
            "event_bus",
            "challenge_registry",
            "audit_log",
        )
        ready = all(components[name] for name in required) and len(active) == len(definitions)

        layer_services = {
            "foundation": (
                "event_bus", "memory", "task_manager", "configuration",
                "audit_log", "guardian", "backup_manager",
            ),
            "intelligence_and_evidence": (
                "intelligence_engine", "intelligence_orchestrator",
                "evidence_engine", "repository_intelligence",
                "central_intelligence", "conversation_gateway", "conversation_intent_planner",
            ),
            "agent_communication": (
                "agent_registry", "agent_coordinator", "event_bus",
                "central_intelligence", "conversation_gateway",
            ),
            "opportunity_and_delivery": (
                "opportunity_delivery_intelligence", "challenge_registry", "evidence_engine",
                "work_hunter", "work_opportunity_discovery_coordinator",
                "work_lifecycle_coordinator", "work_execution_coordinator",
                "work_delivery_verifier", "approval_service",
            ),
            "funding_and_partnerships": (
                "funding_opportunity_intelligence", "challenge_registry",
                "evidence_engine", "audit_log",
            ),
            "employment_and_fair_opportunity": (
                "work_hunter", "job_seeker_registry", "job_opportunity_bridge",
                "no_matric_opportunity_engine", "audit_log",
            ),
            "remote_repository_and_client_discovery": (
                "client_discovery_service", "github_repository_reader",
                "remote_repository_analyzer", "repository_intelligence",
            ),
            "project_build_and_evolution": (
                "project_workspace_manager", "project_intake", "multi_file_change_engine",
                "web_app_scaffold_builder", "project_verification_engine",
                "project_preview_runtime", "isolated_project_runner",
                "evolution_architect", "evolution_build_coordinator",
                "coding_work_executor", "approval_service", "audit_log",
            ),
            "interfaces_and_control": (
                "command_center", "copilot_bridge", "kernel_service_router", "system_integration_report",
                "authentication", "guardian",
            ),
        }
        layers = {}
        for layer_name, service_names in layer_services.items():
            connected = [name for name in service_names if name in services and services[name] is not None]
            missing = [name for name in service_names if name not in connected]
            layers[layer_name] = {
                "status": "connected" if not missing else "partial",
                "connected": connected,
                "missing": missing,
            }

        return {
            "status": "connected" if ready else "partial",
            "system": "XYFUSS-GOD-MODE",
            "architecture": "shared-kernel",
            "components": components,
            "layers": layers,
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
