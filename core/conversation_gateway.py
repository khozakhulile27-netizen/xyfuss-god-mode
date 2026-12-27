"""Human-facing conversation gateway for the complete XYFUSS kernel.

The gateway does not duplicate specialist logic. It passes a person's request
through Central Intelligence, supplies a safe inventory of kernel components,
and turns the structured specialist reports into an understandable response.
"""

from collections import OrderedDict
from uuid import uuid4


class ConversationGatewayError(ValueError):
    """Raised when a conversation request is invalid."""


class KernelConversationGateway:
    """One conversational entry point into the services owned by XyfussKernel."""

    MAX_MESSAGE_LENGTH = 4000
    MAX_ACTIVE_CONVERSATIONS = 100
    MAX_HISTORY_MESSAGES = 12

    def __init__(
        self,
        central_intelligence,
        service_registry,
        event_bus=None,
        capability_registry=None,
        service_router=None,
        intent_planner=None,
    ):
        if central_intelligence is None:
            raise ValueError("central_intelligence is required.")
        if service_registry is None:
            raise ValueError("service_registry is required.")
        self.central_intelligence = central_intelligence
        self.service_registry = service_registry
        self.event_bus = event_bus
        self.capability_registry = capability_registry
        self.service_router = service_router
        self.intent_planner = intent_planner
        # Bounded process-local context; conversation text is not persisted to disk.
        self._conversations = OrderedDict()

    def _component_inventory(self):
        services = getattr(self.service_registry, "services", {})
        if not isinstance(services, dict):
            services = {}
        capabilities = getattr(self.capability_registry, "capabilities", {})
        if not isinstance(capabilities, dict):
            capabilities = {}
        return {
            "registered_services": sorted(
                str(name) for name, service in services.items()
                if service is not None
            ),
            "registered_capabilities": sorted(
                str(name) for name in capabilities
            ),
        }

    def _publish(self, event_name, payload):
        if self.event_bus is not None:
            self.event_bus.publish(event_name, payload)

    @staticmethod
    def _human_response(request, report, service_context=None, routing_plan=None):
        reports = report.get("reports", [])
        usable = [
            item for item in reports
            if item.get("status") not in {"not_implemented", "failed"}
        ]
        unavailable = [
            item for item in reports
            if item.get("status") == "not_implemented"
        ]
        failed = [
            item for item in reports
            if item.get("status") == "failed"
        ]

        lines = [
            "I received your message:",
            request,
            "",
            "I sent it through XYFUSS Central Intelligence to the relevant registered specialists selected for this request.",
        ]

        if report.get("execution_mode") == "sequential_mediated_agent_handoffs":
            lines.extend([
                "",
                "The specialists collaborated in sequence through Central Intelligence, passing structured findings to the next specialist.",
            ])

        if isinstance(routing_plan, dict):
            selected = routing_plan.get("selected_specialists", [])
            if selected:
                lines.append("")
                lines.append("Specialists selected for this request:")
                reasons = routing_plan.get("selection_reasons", {})
                for specialist in selected:
                    agent_id = specialist.get("agent_id")
                    name = specialist.get("name") or agent_id or "Specialist"
                    why = reasons.get(agent_id, [])
                    lines.append(
                        f"- {name}" + (f" (matched: {', '.join(why)})" if why else "")
                    )

        if usable:
            lines.append("")
            lines.append("What the specialists reported:")
            for item in usable:
                name = item.get("name") or item.get("agent_id") or "Specialist"
                summary = item.get("summary") or "No summary was returned."
                lines.append(f"- {name}: {summary}")

                findings = item.get("findings", [])
                if isinstance(findings, list):
                    for finding in findings[:3]:
                        if isinstance(finding, dict):
                            detail = (
                                finding.get("summary")
                                or finding.get("description")
                                or finding.get("message")
                            )
                            if detail:
                                lines.append(f"  Finding: {detail}")

        if unavailable:
            lines.append("")
            lines.append(
                "Not yet available: "
                + ", ".join(
                    item.get("name") or item.get("agent_id", "unknown")
                    for item in unavailable
                )
            )
        if failed:
            lines.append("")
            lines.append(
                "Specialists that need attention: "
                + ", ".join(
                    item.get("name") or item.get("agent_id", "unknown")
                    for item in failed
                )
            )

        if isinstance(service_context, dict) and service_context.get("groups"):
            lines.append("")
            lines.append("Relevant kernel services checked (read-only):")
            for group_name, services in service_context["groups"].items():
                available = [
                    name for name, details in services.items()
                    if isinstance(details, dict)
                    and details.get("status") not in {"unavailable", "inspection_failed"}
                ]
                missing = [
                    name for name, details in services.items()
                    if isinstance(details, dict)
                    and details.get("status") in {"unavailable", "inspection_failed"}
                ]
                lines.append(
                    f"- {group_name}: "
                    + (", ".join(available) if available else "no service data available")
                    + (f"; unavailable: {', '.join(missing)}" if missing else "")
                )

        if not usable:
            lines.extend([
                "",
                "I could not produce a reliable specialist answer from the current handlers.",
            ])

        lines.extend([
            "",
            "You can correct me or explain more. I will use your clarification in the next response.",
        ])
        return "\n".join(lines)

    def respond(self, message, context=None, conversation_id=None):
        """Understand a message as a bounded task and return a human-readable report.

        The intent planner selects a bounded specialist subset for this request.
        Direct Central Intelligence callers can still request the full catalogue.
        Kernel service and capability names are supplied as routing context only;
        private service data and credentials are never copied into the prompt.
        """
        if not isinstance(message, str) or not message.strip():
            raise ConversationGatewayError("message must be a non-empty string.")
        request = message.strip()
        if len(request) > self.MAX_MESSAGE_LENGTH:
            raise ConversationGatewayError(
                f"message must contain no more than {self.MAX_MESSAGE_LENGTH} characters."
            )
        if context is None:
            context = {}
        if not isinstance(context, dict):
            raise ConversationGatewayError("context must be a dictionary.")

        if conversation_id is not None and (
            not isinstance(conversation_id, str)
            or not conversation_id.startswith("xyfuss-conversation-")
            or len(conversation_id) > 100
        ):
            raise ConversationGatewayError("conversation_id is invalid.")

        inventory = self._component_inventory()
        if conversation_id not in self._conversations:
            conversation_id = "xyfuss-conversation-" + uuid4().hex
            self._conversations[conversation_id] = []
            while len(self._conversations) > self.MAX_ACTIVE_CONVERSATIONS:
                self._conversations.popitem(last=False)
        else:
            self._conversations.move_to_end(conversation_id)
        previous_turns = list(self._conversations[conversation_id])
        turn_count = sum(1 for item in previous_turns if item.get("role") == "user") + 1

        integration_snapshot = None
        getter = getattr(self.service_registry, "get", None)
        if callable(getter):
            integration_service = getter("system_integration_report")
            generate = getattr(integration_service, "generate", None)
            if callable(generate):
                try:
                    snapshot = generate()
                    if isinstance(snapshot, dict):
                        integration_snapshot = {
                            "status": snapshot.get("status"),
                            "components": snapshot.get("components", {}),
                            "layers": snapshot.get("layers", {}),
                            "services": snapshot.get("services", {}),
                            "agents": snapshot.get("agents", {}),
                            "communication": snapshot.get("communication", {}),
                            "limitations": snapshot.get("limitations", []),
                        }
                except Exception:
                    integration_snapshot = {"status": "unavailable"}

        service_context = (
            self.service_router.inspect_request(request)
            if self.service_router is not None
            else {"status": "not_configured", "groups": {}, "limitations": []}
        )

        routing_plan = (
            self.intent_planner.plan(request)
            if self.intent_planner is not None
            else None
        )

        task_context = {
            "conversation_id": conversation_id,
            "conversation_routing_plan": routing_plan,
            "conversation_mode": (
                (
                    "intent_routed_agent_collaboration"
                    if isinstance(routing_plan, dict)
                    and len(routing_plan.get("selected_agent_ids", [])) > 1
                    else "intent_routed_specialist_consultation"
                )
                if isinstance(routing_plan, dict)
                else "full_specialist_consultation"
            ),
            "conversation_history": previous_turns,
            "turn_count": turn_count,
            "kernel_services": inventory["registered_services"],
            "kernel_capabilities": inventory["registered_capabilities"],
            "kernel_integration_snapshot": integration_snapshot,
            "relevant_kernel_service_context": service_context,
            "provided_context": dict(context),
        }

        self._publish("conversation.received", {
            "conversation_id": conversation_id,
            "message_length": len(request),
            "turn_count": turn_count,
        })

        try:
            consent_scope = (
                "Use this message and non-sensitive kernel component metadata for this response only"
            )
            selected_agent_ids = (
                routing_plan.get("selected_agent_ids", [])
                if isinstance(routing_plan, dict)
                else []
            )

            collaborate = getattr(self.central_intelligence, "collaborate", None)
            if len(selected_agent_ids) > 1 and callable(collaborate):
                collaboration = collaborate(
                    request,
                    selected_agent_ids,
                    context=task_context,
                    consent_scope=consent_scope,
                )
                specialist_names = {
                    item.get("agent_id"): item.get("name", item.get("agent_id"))
                    for item in routing_plan.get("selected_specialists", [])
                    if isinstance(item, dict) and item.get("agent_id")
                }
                reports = []
                for item in collaboration.get("reports", []):
                    if not isinstance(item, dict):
                        continue
                    normalized = dict(item)
                    normalized.setdefault(
                        "name",
                        specialist_names.get(item.get("agent_id"), item.get("agent_id", "Specialist")),
                    )
                    reports.append(normalized)

                unavailable = [
                    item.get("agent_id") for item in reports
                    if item.get("status") == "not_implemented"
                ]
                failures = [
                    item.get("agent_id") for item in reports
                    if item.get("status") == "failed"
                ]
                with_handlers = sum(
                    item.get("status") not in {"not_implemented", "failed"}
                    for item in reports
                )
                report = {
                    "task_id": collaboration.get("task_id"),
                    "execution_mode": collaboration.get("execution_mode"),
                    "collaboration": collaboration,
                    "specialists_consulted": collaboration.get("agent_count", len(selected_agent_ids)),
                    "specialists_with_handlers": with_handlers,
                    "specialists_not_implemented": unavailable,
                    "specialist_failures": failures,
                    "reports": reports,
                    "limitations": collaboration.get("limitations", []),
                    "evidence_review": collaboration.get("evidence_review", {}),
                    "conflict_review": collaboration.get("conflict_review", {}),
                }
            else:
                consult_kwargs = {
                    "context": task_context,
                    "consent_scope": consent_scope,
                }
                if isinstance(routing_plan, dict):
                    consult_kwargs["selected_agent_ids"] = selected_agent_ids
                report = self.central_intelligence.consult(request, **consult_kwargs)
        except Exception as exc:
            self._publish("conversation.failed", {
                "conversation_id": conversation_id,
                "error_type": type(exc).__name__,
            })
            raise ConversationGatewayError(
                "XYFUSS could not complete the specialist consultation."
            ) from exc

        answer = self._human_response(request, report, service_context, routing_plan)
        history = previous_turns + [
            {"role": "user", "content": request},
            {"role": "assistant", "content": answer},
        ]
        self._conversations[conversation_id] = history[-self.MAX_HISTORY_MESSAGES:]
        result = {
            "conversation_id": conversation_id,
            "turn_count": turn_count,
            "status": (
                "completed"
                if not report.get("specialist_failures")
                and not report.get("specialists_not_implemented")
                else "partial"
            ),
            "answer": answer,
            "request": request,
            "routing_plan": routing_plan,
            "specialists_consulted": report.get("specialists_consulted", 0),
            "specialists_with_handlers": report.get("specialists_with_handlers", 0),
            "specialists_not_implemented": report.get("specialists_not_implemented", []),
            "specialist_failures": report.get("specialist_failures", []),
            "reports": report.get("reports", []),
            "collaboration": (
                {
                    "execution_mode": report.get("execution_mode"),
                    "handoff_trace": report.get("collaboration", {}).get("handoff_trace", []),
                    "agents_completed_or_partial": report.get("collaboration", {}).get(
                        "agents_completed_or_partial", 0
                    ),
                    "evidence_review": report.get("collaboration", {}).get("evidence_review", {}),
                    "conflict_review": report.get("collaboration", {}).get("conflict_review", {}),
                }
                if isinstance(report.get("collaboration"), dict)
                else None
            ),
            "connected_kernel_services": inventory["registered_services"],
            "connected_capabilities": inventory["registered_capabilities"],
            "connected_kernel_layers": (
                integration_snapshot.get("layers", {})
                if isinstance(integration_snapshot, dict)
                else {}
            ),
            "relevant_kernel_service_context": service_context,
            "limitations": list(report.get("limitations", [])) + [
                "This is a local, handler-based specialist conversation, not unrestricted human-like understanding.",
                "No external message, payment, application, publication, deployment, or submission was performed.",
                "A specialist summary is not proof; evidence must be checked by the relevant verification workflow.",
            ],
            "external_action_performed": False,
        }
        self._publish("conversation.responded", {
            "conversation_id": conversation_id,
            "status": result["status"],
            "specialists_consulted": result["specialists_consulted"],
            "specialists_with_handlers": result["specialists_with_handlers"],
        })
        return result
