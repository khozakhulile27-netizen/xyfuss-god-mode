"""Central Intelligence fan-out orchestration for fifteen domain specialists and one cross-domain information agent.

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

    def __init__(self, agent_coordinator, agent_definitions, event_bus=None, audit_log=None):
        if agent_coordinator is None:
            raise ValueError("agent_coordinator is required.")
        if not isinstance(agent_definitions, (list, tuple)) or not agent_definitions:
            raise ValueError("agent_definitions must be a non-empty list or tuple.")
        self.agent_coordinator = agent_coordinator
        self.agent_definitions = tuple(dict(item) for item in agent_definitions)
        self.event_bus = event_bus
        self.audit_log = audit_log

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

    def consult(self, client_request, context=None, consent_scope="Use supplied context for this request only", selected_agent_ids=None):
        """Consult all specialists by default or a validated selected subset.

        Active handlers are called through AgentCoordinator's validated message
        contract. Catalogue-only agents are represented as unavailable, never
        as fabricated findings. Selection changes dispatch scope, not permissions.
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
        if selected_agent_ids is None:
            selected_definitions = self.agent_definitions
        else:
            if not isinstance(selected_agent_ids, (list, tuple)) or not selected_agent_ids:
                raise CentralIntelligenceError("selected_agent_ids must be a non-empty list or tuple.")
            if any(not isinstance(agent_id, str) or not agent_id.strip() for agent_id in selected_agent_ids):
                raise CentralIntelligenceError("selected_agent_ids must contain non-empty strings.")
            requested_ids = list(dict.fromkeys(agent_id.strip() for agent_id in selected_agent_ids))
            known_ids = {item.get("agent_id") for item in self.agent_definitions}
            unknown_ids = [agent_id for agent_id in requested_ids if agent_id not in known_ids]
            if unknown_ids:
                raise CentralIntelligenceError("Unknown specialist IDs: " + ", ".join(unknown_ids))
            selected_set = set(requested_ids)
            selected_definitions = tuple(
                item for item in self.agent_definitions
                if item.get("agent_id") in selected_set
            )

        task_id = "ci-task-" + uuid4().hex
        reports = []

        for definition in selected_definitions:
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
            "selected_agent_ids": [item.get("agent_id") for item in selected_definitions],
            "excluded_specialists": [
                item.get("agent_id") for item in self.agent_definitions
                if item.get("agent_id") not in {selected.get("agent_id") for selected in selected_definitions}
            ],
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


    # -------------------------------------------------
    # CENTRAL INTELLIGENCE HANDLER ENTRY POINTS
    # -------------------------------------------------

    def handle_incoming_task(self, client_request, context=None, consent_scope="Use supplied context for this request only"):
        """Receive a task and pass it through the existing consultation flow."""
        return self.consult(client_request, context=context, consent_scope=consent_scope)

    def handle_user_request(self, client_request, context=None, consent_scope="Use supplied context for this request only"):
        """Handle a user request using the existing specialist consultation."""
        return self.consult(client_request, context=context, consent_scope=consent_scope)

    def handle_agent_selection(self, requested_agent_ids=None):
        """List registered specialists, optionally restricted to requested IDs."""
        available = [
            item.get("agent_id")
            for item in self.agent_definitions
            if isinstance(item.get("agent_id"), str)
            and self.agent_coordinator.has_handler(item["agent_id"])
        ]
        if requested_agent_ids is None:
            return available
        if not isinstance(requested_agent_ids, (list, tuple, set)):
            raise CentralIntelligenceError("requested_agent_ids must be a list, tuple, or set.")
        requested = {str(item).strip() for item in requested_agent_ids}
        return [agent_id for agent_id in available if agent_id in requested]

    def handle_agent_delegation(self, agent_id, client_request, context=None, consent_scope="Use supplied context for this request only"):
        """Dispatch one task to one registered specialist using the validated message contract."""
        if not isinstance(client_request, str) or not client_request.strip():
            raise CentralIntelligenceError("client_request must be a non-empty string.")
        if not isinstance(context, dict) and context is not None:
            raise CentralIntelligenceError("context must be a dictionary.")
        context = dict(context or {})
        definition = next((item for item in self.agent_definitions if item.get("agent_id") == agent_id), None)
        if definition is None or not self.agent_coordinator.has_handler(agent_id):
            raise CentralIntelligenceError(f"No active specialist handler for: {agent_id}")
        task_id = "ci-task-" + uuid4().hex
        message = {
            "schema_version": "1.0",
            "message_id": "ci-msg-" + uuid4().hex,
            "task_id": task_id,
            "sender_agent": "central_intelligence",
            "recipient_agent": agent_id,
            "message_type": "task.request",
            "created_at": self._timestamp(),
            "purpose": "Handle a delegated specialist task.",
            "payload": self._payload_for(agent_id, client_request.strip(), context),
            "evidence": context.get("evidence", []) if isinstance(context.get("evidence", []), list) else [],
            "limitations": ["Only the selected registered local handler is invoked."],
            "requested_action": "Analyse within implemented scope; do not execute external actions.",
            "sensitivity": str(context.get("sensitivity", "personal")),
            "consent_scope": consent_scope,
        }
        return self.agent_coordinator.dispatch(message)

    def handle_agent_coordination(self, client_request, context=None, consent_scope="Use supplied context for this request only"):
        """Coordinate all catalogue specialists through the established consultation."""
        return self.consult(client_request, context=context, consent_scope=consent_scope)

    def handle_parallel_execution(self, client_request, context=None, consent_scope="Use supplied context for this request only"):
        """Run the current supported coordination flow; report its actual execution mode."""
        report = self.consult(client_request, context=context, consent_scope=consent_scope)
        report["execution_mode"] = "coordinator_managed"
        report["parallel_execution_enabled"] = False
        report["limitations"].append("This handler currently uses the existing coordinator flow; concurrent parallel execution is not enabled.")
        return report

    def handle_agent_results(self, reports):
        """Validate and summarize a collection of specialist reports."""
        if not isinstance(reports, (list, tuple)):
            raise CentralIntelligenceError("reports must be a list or tuple.")
        valid = [dict(item) for item in reports if isinstance(item, dict)]
        return {
            "report_count": len(valid),
            "successful_or_partial": [item for item in valid if item.get("status") in {"completed", "partial", "success"}],
            "failed": [item for item in valid if item.get("status") in {"failed", "error"}],
            "reports": valid,
        }

    def handle_evidence_verification(self, evidence_items):
        """Mark evidence items for review without claiming independent verification."""
        if not isinstance(evidence_items, (list, tuple)):
            raise CentralIntelligenceError("evidence_items must be a list or tuple.")
        reviewed = []
        for item in evidence_items:
            if isinstance(item, dict):
                record = dict(item)
                record["verification_review"] = "requires_source_check"
                reviewed.append(record)
        return {"items_reviewed": len(reviewed), "evidence": reviewed, "verified": False}

    def handle_evidence_conflicts(self, reports):
        """Surface explicit contradictions already reported by specialists."""
        summary = self.handle_agent_results(reports)
        conflicts = []
        for report in summary["reports"]:
            for conflict in report.get("contradictions", []) if isinstance(report.get("contradictions", []), list) else []:
                conflicts.append({"agent_id": report.get("agent_id"), "conflict": conflict})
        return {"conflict_count": len(conflicts), "conflicts": conflicts}

    def handle_permission_check(self, approval_status=False, required=False):
        """Fail closed when an action requires approval and none is explicitly supplied."""
        approved = approval_status is True or str(approval_status).strip().lower() in {"approved", "true"}
        allowed = approved or not required
        return {"allowed": allowed, "approval_required": bool(required), "approval_confirmed": approved}

    def handle_agent_errors(self, errors):
        """Normalize handler errors for reporting without hiding their origin."""
        if not isinstance(errors, (list, tuple)):
            errors = [errors]
        return [{"type": type(item).__name__, "message": str(item)[:1000]} for item in errors]

    def handle_task_recovery(self, task_id, error=None):
        """Produce a recovery recommendation; does not silently retry side effects."""
        return {
            "task_id": str(task_id),
            "status": "recovery_review_required",
            "error": str(error)[:1000] if error is not None else None,
            "recommended_action": "Inspect the failure and retry only after confirming that repeating the task is safe.",
            "automatic_retry_performed": False,
        }

    def handle_final_response(self, report):
        """Build a concise final response from a consultation report."""
        if not isinstance(report, dict):
            raise CentralIntelligenceError("report must be a dictionary.")
        reports = report.get("reports", [])
        reports = reports if isinstance(reports, list) else []
        return {
            "task_id": report.get("task_id"),
            "request": report.get("client_request"),
            "specialists_consulted": report.get("specialists_consulted", len(reports)),
            "reports": reports,
            "limitations": report.get("limitations", []),
            "requires_human_approval": bool(report.get("requires_human_approval", False)),
        }

    def handle_learning_feedback(self, feedback, consent=False):
        """Accept feedback for this call only; persistent learning requires a separate approved flow."""
        if not consent:
            return {"accepted": False, "status": "consent_required", "persisted": False}
        return {"accepted": True, "status": "received_for_review", "feedback": feedback, "persisted": False}


    def collaborate(
        self,
        client_request,
        agent_ids,
        context=None,
        consent_scope="Use supplied context for this request only",
    ):
        """Relay one bounded task through selected agents in sequence.

        Central Intelligence mediates every handoff. The next agent receives
        prior structured reports in task_context. This is sequential,
        in-process collaboration, not autonomous agent-to-agent networking.
        """
        if not isinstance(client_request, str) or not client_request.strip():
            raise CentralIntelligenceError("client_request must be a non-empty string.")
        if not isinstance(agent_ids, (list, tuple)) or not agent_ids:
            raise CentralIntelligenceError("agent_ids must be a non-empty list or tuple.")
        if context is None:
            context = {}
        if not isinstance(context, dict):
            raise CentralIntelligenceError("context must be a dictionary.")
        if not isinstance(consent_scope, str) or not consent_scope.strip():
            raise CentralIntelligenceError("consent_scope must be a non-empty string.")

        selected = []
        for agent_id in agent_ids:
            if not isinstance(agent_id, str) or not self.agent_coordinator.agent_registry.exists(agent_id):
                raise CentralIntelligenceError("Every selected agent must be registered.")
            if agent_id in selected:
                raise CentralIntelligenceError("Duplicate agent IDs are not allowed.")
            selected.append(agent_id)

        task_id = "ci-collab-" + uuid4().hex
        request = client_request.strip()
        reports = []
        trace = []
        previous_agent = None

        def publish(event_name, data):
            if self.event_bus is not None:
                self.event_bus.publish(event_name, data)

        def audit(event_name, data):
            if self.audit_log is not None:
                self.audit_log.record(event_name, category="agent_collaboration", data=data)

        audit("collaboration.started", {
            "task_id": task_id,
            "agent_ids": selected,
            "agent_count": len(selected),
        })
        publish("collaboration.started", {"task_id": task_id, "agent_ids": selected})

        for index, agent_id in enumerate(selected, start=1):
            if not self.agent_coordinator.has_handler(agent_id):
                report = {
                    "agent_id": agent_id,
                    "status": "not_implemented",
                    "summary": "No runtime handler is registered; this step was not executed.",
                    "findings": [],
                    "limitations": ["The selected agent has no active handler."],
                    "risk_flags": [],
                    "requires_human_approval": False,
                }
                reports.append(report)
                trace.append({"step": index, "sender": previous_agent or "central_intelligence",
                              "recipient": agent_id, "status": report["status"]})
                publish("agent.collaboration.unavailable", {
                    "task_id": task_id, "agent_id": agent_id, "step": index,
                })
                continue

            shared_context = dict(context)
            shared_context["prior_agent_reports"] = [
                {
                    "agent_id": item.get("agent_id"),
                    "status": item.get("status"),
                    "summary": item.get("summary"),
                    "findings": item.get("findings", []),
                    "limitations": item.get("limitations", []),
                    "risk_flags": item.get("risk_flags", []),
                    "contradictions": item.get("contradictions", []),
                }
                for item in reports
            ]
            shared_context["peer_review_instruction"] = (
                "Review the prior specialists' findings critically. Identify which points "
                "your own expertise can support, which remain unsupported, and any explicit "
                "contradictions. Do not treat another agent's statement as verified evidence."
            )
            payload = self._payload_for(agent_id, request, shared_context)
            if agent_id == "education":
                payload["task_context"] = shared_context
            elif agent_id == "talent":
                payload["prior_agent_reports"] = shared_context["prior_agent_reports"]
            else:
                payload["task_context"] = shared_context

            sender = previous_agent or "central_intelligence"
            message = {
                "schema_version": "1.0",
                "message_id": "ci-msg-" + uuid4().hex,
                "task_id": task_id,
                "sender_agent": sender,
                "recipient_agent": agent_id,
                "message_type": "task.request",
                "created_at": self._timestamp(),
                "purpose": (
                    "Critically review prior specialist findings and add your domain assessment."
                    if previous_agent else
                    "Start a bounded sequential specialist collaboration."
                ),
                "payload": payload,
                "evidence": context.get("evidence", []) if isinstance(context.get("evidence", []), list) else [],
                "limitations": [
                    "Central Intelligence mediates this in-process handoff.",
                    "Prior reports are supplied context, not independently verified facts.",
                    "No external action may be performed by this collaboration flow.",
                ],
                "requested_action": (
                    "Analyse the request; critically review supplied prior reports; identify "
                    "supported, unsupported, and explicitly conflicting points; return structured "
                    "findings only. Do not claim independent source verification."
                ),
                "sensitivity": str(context.get("sensitivity", "personal")),
                "consent_scope": consent_scope.strip(),
            }
            publish("agent.collaboration.message_sent", {
                "task_id": task_id, "sender": sender, "recipient": agent_id, "step": index,
            })
            try:
                response = self.agent_coordinator.dispatch(message)
                report = {
                    "agent_id": agent_id,
                    "status": response["status"],
                    "summary": response["summary"],
                    "findings": response["findings"],
                    "limitations": response["limitations"],
                    "risk_flags": response["risk_flags"],
                    "contradictions": (
                        response.get("contradictions", [])
                        if isinstance(response.get("contradictions", []), list)
                        else []
                    ),
                    "recommended_next_step": response["recommended_next_step"],
                    "requires_human_approval": response["requires_human_approval"],
                }
                previous_agent = agent_id
                publish("agent.collaboration.response_received", {
                    "task_id": task_id, "agent_id": agent_id, "status": response["status"], "step": index,
                })
            except Exception as exc:
                report = {
                    "agent_id": agent_id,
                    "status": "failed",
                    "summary": "The selected specialist could not complete this handoff.",
                    "findings": [],
                    "limitations": [str(exc)],
                    "risk_flags": [{"type": "handler_failure", "severity": "review"}],
                    "requires_human_approval": False,
                }
                publish("agent.collaboration.failed", {
                    "task_id": task_id, "agent_id": agent_id, "error_type": type(exc).__name__, "step": index,
                })

            reports.append(report)
            trace.append({
                "step": index,
                "sender": sender,
                "recipient": agent_id,
                "status": report["status"],
                "findings_forwarded_to_next_agent": index < len(selected),
            })
            audit("collaboration.agent_step", {
                "task_id": task_id,
                "sender": sender,
                "recipient": agent_id,
                "status": report["status"],
                "step": index,
            })

        statuses = [item["status"] for item in reports]
        completed = sum(status in {"completed", "partial"} for status in statuses)
        combined_findings = [
            {"agent_id": item["agent_id"], "finding": finding}
            for item in reports for finding in item.get("findings", [])
        ]
        evidence_review = self.handle_evidence_verification(combined_findings)
        evidence_review["status"] = (
            "source_check_required" if evidence_review["items_reviewed"] else "no_findings_to_review"
        )
        conflict_review = self.handle_evidence_conflicts(reports)

        result = {
            "task_id": task_id,
            "coordinator": "central_intelligence",
            "execution_mode": "sequential_mediated_agent_handoffs",
            "status": "completed" if completed == len(reports) else "partial",
            "client_request": request,
            "agent_count": len(selected),
            "agents_completed_or_partial": completed,
            "handoff_trace": trace,
            "reports": reports,
            "combined_findings": combined_findings,
            "evidence_review": evidence_review,
            "conflict_review": conflict_review,
            "requires_human_approval": any(
                item.get("requires_human_approval", False) for item in reports
            ),
            "limitations": [
                "Agents communicate through Central Intelligence; they do not establish unrestricted direct network connections.",
                "Prior findings are context, not independently verified facts.",
                "This flow is sequential and in-process; continuous or distributed execution is not enabled.",
                "External actions and submissions remain outside this flow and require separate owner approval.",
            ],
            "created_at": self._timestamp(),
        }
        publish("collaboration.evidence_reviewed", {
            "task_id": task_id,
            "items_reviewed": evidence_review["items_reviewed"],
            "verified": evidence_review["verified"],
            "conflict_count": conflict_review["conflict_count"],
        })
        audit("collaboration.evidence_reviewed", {
            "task_id": task_id,
            "items_reviewed": evidence_review["items_reviewed"],
            "verified": evidence_review["verified"],
            "conflict_count": conflict_review["conflict_count"],
        })
        publish("collaboration.completed", {
            "task_id": task_id, "status": result["status"], "agent_count": len(selected),
        })
        audit("collaboration.completed", {
            "task_id": task_id,
            "status": result["status"],
            "agent_count": len(selected),
            "agents_completed_or_partial": completed,
        })
        return result
