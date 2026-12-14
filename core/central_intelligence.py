"""Central Intelligence fan-out orchestration for the fourteen XYFUSS specialists.

The orchestrator consults every catalogue identity, dispatches only to agents
with registered handlers, and reports unavailable specialists explicitly.
It does not perform web research, grant permissions, or execute client actions.
"""

from datetime import datetime, timezone
from uuid import uuid4


class CentralIntelligenceError(ValueError):
    """Raised when a Central Intelligence request is invalid."""


class CentralIntelligence:
    """Coordinate one client request across the canonical specialist catalogue."""

    def __init__(self, agent_coordinator, agent_definitions):
        if agent_coordinator is None:
            raise ValueError("agent_coordinator is required.")
        if not isinstance(agent_definitions, (list, tuple)) or not agent_definitions:
            raise ValueError("agent_definitions must be a non-empty list or tuple.")
        self.agent_coordinator = agent_coordinator
        self.agent_definitions = tuple(dict(item) for item in agent_definitions)

    @staticmethod
    def _timestamp():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    @staticmethod
    def _payload_for(agent_id, request, context):
        """Adapt shared task context to the explicit contracts of active agents."""
        if agent_id == "education":
            return {"learning_goal": request}
        if agent_id == "talent":
            experience = context.get("experience_context", {})
            if not isinstance(experience, dict):
                experience = {}
            return {"experience_context": experience}
        # Inactive specialists are not dispatched. This generic payload is
        # retained for future handlers and is not treated as schema validation.
        return {"client_request": request, "task_context": dict(context)}

    def consult(self, client_request, context=None, consent_scope="Use supplied context for this request only"):
        """Consult all fourteen identities and return an honest consolidated report.

        Active handlers are called through AgentCoordinator's validated message
        contract. Catalogue-only agents are represented as unavailable, never
        as fabricated findings.
        """
        if not isinstance(client_request, str) or not client_request.strip():
            raise CentralIntelligenceError("client_request must be a non-empty string.")
        if context is None:
            context = {}
        if not isinstance(context, dict):
            raise CentralIntelligenceError("context must be a dictionary.")
        if not isinstance(consent_scope, str) or not consent_scope.strip():
            raise CentralIntelligenceError("consent_scope must be a non-empty string.")

        request = client_request.strip()
        task_id = "ci-task-" + uuid4().hex
        reports = []

        for definition in self.agent_definitions:
            agent_id = definition.get("agent_id")
            name = definition.get("name", agent_id or "Unknown specialist")
            if not isinstance(agent_id, str) or not agent_id:
                continue

            if not self.agent_coordinator.has_handler(agent_id):
                reports.append({
                    "agent_id": agent_id,
                    "name": name,
                    "status": "not_implemented",
                    "summary": "No runtime handler is registered; no findings were generated.",
                    "findings": [],
                    "limitations": ["This specialist is catalogued but not yet implemented."],
                    "risk_flags": [],
                    "requires_human_approval": False,
                })
                continue

            message = {
                "schema_version": "1.0",
                "message_id": "ci-msg-" + uuid4().hex,
                "task_id": task_id,
                "sender_agent": "central_intelligence",
                "recipient_agent": agent_id,
                "message_type": "task.request",
                "created_at": self._timestamp(),
                "purpose": "Contribute a bounded specialist assessment to the client request.",
                "payload": self._payload_for(agent_id, request, context),
                "evidence": context.get("evidence", []) if isinstance(context.get("evidence", []), list) else [],
                "limitations": [
                    "This consultation uses only supplied context and the registered local handler.",
                    "No worldwide web search is performed by this orchestration layer.",
                ],
                "requested_action": "Analyse the request within the specialist's implemented scope; do not execute external actions.",
                "sensitivity": str(context.get("sensitivity", "personal")),
                "consent_scope": consent_scope.strip(),
            }
            try:
                response = self.agent_coordinator.dispatch(message)
                report_limitations = list(response["limitations"])
                for limitation in message["limitations"]:
                    if limitation not in report_limitations:
                        report_limitations.append(limitation)
                reports.append({
                    "agent_id": agent_id,
                    "name": name,
                    "status": response["status"],
                    "summary": response["summary"],
                    "findings": response["findings"],
                    "limitations": report_limitations,
                    "risk_flags": response["risk_flags"],
                    "contradictions": response.get("contradictions", []),
                    "evidence_assessment": response.get("evidence_assessment", {}),
                    "research_metadata": response.get("research_metadata", {}),
                    "requires_human_approval": response["requires_human_approval"],
                    "recommended_next_step": response["recommended_next_step"],
                })
            except Exception as exc:
                reports.append({
                    "agent_id": agent_id,
                    "name": name,
                    "status": "failed",
                    "summary": "The registered handler could not complete this consultation.",
                    "findings": [],
                    "limitations": [str(exc)],
                    "risk_flags": [{"type": "handler_failure", "severity": "review"}],
                    "requires_human_approval": False,
                })

        active = [item for item in reports if item["status"] not in {"not_implemented", "failed"}]
        unavailable = [item["agent_id"] for item in reports if item["status"] == "not_implemented"]
        failures = [item["agent_id"] for item in reports if item["status"] == "failed"]
        limitations = [
            "This is a local multi-agent consultation, not a worldwide search.",
            "Only specialists with registered runtime handlers can provide findings.",
            "No external action was executed and no payment, application, or submission was made.",
        ]
        if unavailable:
            limitations.append("Not yet implemented: " + ", ".join(unavailable) + ".")
        if failures:
            limitations.append("Handlers requiring investigation: " + ", ".join(failures) + ".")

        return {
            "task_id": task_id,
            "coordinator": "central_intelligence",
            "client_request": request,
            "specialists_consulted": len(reports),
            "specialists_with_handlers": len(active),
            "specialists_not_implemented": unavailable,
            "specialist_failures": failures,
            "reports": reports,
            "limitations": limitations,
            "requires_human_approval": any(
                item.get("requires_human_approval", False) for item in reports
            ),
            "created_at": self._timestamp(),
        }
