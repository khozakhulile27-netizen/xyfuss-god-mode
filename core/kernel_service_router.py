"""Read-only, privacy-conscious routing into existing XYFUSS services.

This layer inspects service health and aggregate counts only. It never calls
mutating methods, returns private task/memory contents, or executes actions.
"""

class KernelServiceRouter:
    """Select safe service summaries relevant to a person's request."""

    SERVICE_GROUPS = {
        "memory": ("memory",),
        "tasks": ("task_manager",),
        "opportunities": ("work_hunter", "opportunity_intelligence"),
        "funding": ("funding_opportunity_intelligence", "evidence_engine"),
        "employment": (
            "work_hunter", "job_seeker_registry", "job_opportunity_bridge",
            "no_matric_opportunity_engine",
        ),
        "commerce": ("shopify_commerce_channel",),
        "evidence": ("evidence_engine",),
        "projects": ("project_tracker", "project_understanding", "repository_intelligence"),
        "challenges": ("challenge_registry",),
        "delivery": ("work_lifecycle_coordinator", "work_delivery_verifier"),
        "security": ("guardian", "approval_service", "audit_log"),
        "system": ("system_integration_report", "stability_manager", "event_history"),
    }

    KEYWORDS = {
        "memory": ("remember", "memory", "recall", "forget", "learned"),
        "tasks": ("task", "todo", "to-do", "deadline", "progress", "work plan"),
        "opportunities": ("opportunity", "work", "freelance", "hiring"),
        "funding": (
            "funding", "grant", "bursary", "accelerator", "seed fund",
            "research funding", "investment",
        ),
        "employment": (
            "job", "employment", "job seeker", "jobseeker", "no matric",
            "without matric", "matric", "vacancy", "job application",
        ),
        "commerce": ("commerce", "shopify", "store", "product catalog", "orders"),
        "evidence": ("evidence", "verify", "verification", "proof", "source", "fact", "legitimate"),
        "projects": ("project", "repository", "repo", "code", "architecture", "module", "xyfuss"),
        "challenges": ("challenge", "competition", "hackathon", "submission"),
        "delivery": ("deliver", "delivery", "client", "execute", "execution"),
        "security": ("permission", "approval", "security", "owner", "audit", "authorize"),
        "system": ("system", "kernel", "connected", "health", "status", "foundation", "agent"),
    }

    def __init__(self, service_registry):
        if service_registry is None:
            raise ValueError("service_registry is required.")
        self.service_registry = service_registry

    def _get(self, name):
        getter = getattr(self.service_registry, "get", None)
        return getter(name) if callable(getter) else None

    @staticmethod
    def _status_fields(value, allowed):
        if not isinstance(value, dict):
            return {}
        return {key: value[key] for key in allowed if key in value}

    def _inspect_group(self, group):
        results = {}
        for service_name in self.SERVICE_GROUPS[group]:
            service = self._get(service_name)
            if service is None:
                results[service_name] = {"status": "unavailable"}
                continue
            try:
                if service_name == "memory":
                    records = getattr(service, "records", [])
                    results[service_name] = {
                        "status": getattr(service, "status_state", "available"),
                        "record_count": len(records) if isinstance(records, list) else 0,
                    }
                elif service_name == "task_manager":
                    tasks = getattr(service, "tasks", [])
                    if not isinstance(tasks, list):
                        tasks = []
                    counts = {}
                    for task in tasks:
                        state = str(task.get("status", "unknown"))
                        counts[state] = counts.get(state, 0) + 1
                    results[service_name] = {
                        "status": "available",
                        "total": len(tasks),
                        "by_status": counts,
                    }
                elif service_name == "challenge_registry":
                    records = service.list()
                    counts = {}
                    for record in records:
                        state = str(record.get("status", "unknown"))
                        counts[state] = counts.get(state, 0) + 1
                    results[service_name] = {
                        "status": "available",
                        "total": len(records),
                        "by_status": counts,
                    }
                elif service_name in {
                    "work_hunter", "opportunity_intelligence",
                    "funding_opportunity_intelligence", "job_seeker_registry",
                    "job_opportunity_bridge", "no_matric_opportunity_engine",
                    "shopify_commerce_channel", "evidence_engine", "project_understanding",
                    "repository_intelligence",
                }:
                    method = getattr(service, "status", None)
                    if not callable(method):
                        results[service_name] = {"status": "status_method_unavailable"}
                        continue
                    snapshot = method()
                    if service_name == "work_hunter":
                        results[service_name] = self._status_fields(
                            snapshot, ("version", "candidate_count", "last_candidate", "mode")
                        )
                    elif service_name == "opportunity_intelligence":
                        results[service_name] = self._status_fields(
                            snapshot, ("available", "total", "by_status")
                        )
                    elif service_name == "shopify_commerce_channel":
                        results[service_name] = self._status_fields(
                            snapshot, (
                                "version", "provider", "mode", "configured", "connected",
                                "api_version", "write_operations_enabled",
                                "protected_customer_data_required",
                                "protected_customer_data_level", "order_history_window_days",
                            )
                        )
                    elif service_name == "funding_opportunity_intelligence":
                        results[service_name] = self._status_fields(
                            snapshot, (
                                "version", "status", "mode", "discovery_enabled",
                                "source_verification_enabled",
                                "application_submission_enabled", "external_actions_enabled",
                            )
                        )
                    elif service_name == "job_seeker_registry":
                        results[service_name] = self._status_fields(
                            snapshot, (
                                "version", "status", "job_seeker_count",
                                "active_consent_count", "application_count",
                                "placement_count", "external_actions_enabled",
                            )
                        )
                    elif service_name == "job_opportunity_bridge":
                        results[service_name] = self._status_fields(
                            snapshot, (
                                "version", "status", "external_actions_enabled",
                                "vacancy_verification_claimed",
                                "no_matric_assessment_integrated",
                            )
                        )
                    elif service_name == "no_matric_opportunity_engine":
                        results[service_name] = self._status_fields(
                            snapshot, (
                                "version", "status", "purpose", "mode",
                                "work_hunter_integration_enabled", "external_actions_enabled",
                            )
                        )
                    elif service_name == "evidence_engine":
                        results[service_name] = self._status_fields(
                            snapshot, ("records", "verification_counts", "outcome_counts")
                        )
                    elif service_name == "project_understanding":
                        results[service_name] = self._status_fields(
                            snapshot, ("understood", "project", "components", "relationships", "signals")
                        )
                    else:
                        results[service_name] = self._status_fields(
                            snapshot, ("analyzed", "project", "internal_dependencies",
                                       "external_dependencies", "entry_points",
                                       "architecture_groups", "isolated_modules")
                        )
                elif service_name == "project_tracker":
                    project = getattr(service, "project", {})
                    results[service_name] = {
                        "status": "available",
                        "project_name": project.get("name") if isinstance(project, dict) else None,
                        "project_status": project.get("status") if isinstance(project, dict) else None,
                        "completed_count": len(project.get("completed", [])) if isinstance(project, dict) else 0,
                        "current_task_count": len(project.get("current_tasks", [])) if isinstance(project, dict) else 0,
                    }
                elif service_name == "work_lifecycle_coordinator":
                    results[service_name] = {"status": "registered"}
                elif service_name == "work_delivery_verifier":
                    results[service_name] = {"status": "registered"}
                elif service_name == "guardian":
                    results[service_name] = {"status": "registered"}
                elif service_name == "approval_service":
                    results[service_name] = {"status": "registered"}
                elif service_name == "audit_log":
                    results[service_name] = {"status": "registered"}
                elif service_name == "stability_manager":
                    results[service_name] = {"status": "registered"}
                elif service_name == "event_history":
                    results[service_name] = {"status": "registered"}
                elif service_name == "system_integration_report":
                    snapshot = service.generate()
                    results[service_name] = self._status_fields(
                        snapshot, ("status", "components", "layers", "services",
                                   "agents", "communication", "limitations")
                    )
            except Exception as exc:
                results[service_name] = {
                    "status": "inspection_failed",
                    "error_type": type(exc).__name__,
                }
        return results

    def inspect_request(self, request):
        """Return only aggregate/read-only context for relevant existing services."""
        if not isinstance(request, str) or not request.strip():
            return {"status": "skipped", "groups": {}, "limitations": []}
        lowered = request.lower()
        selected = [
            group for group, keywords in self.KEYWORDS.items()
            if any(keyword in lowered for keyword in keywords)
        ]
        if not selected:
            selected = ["system"]
        groups = {group: self._inspect_group(group) for group in selected}
        return {
            "status": "completed",
            "groups": groups,
            "limitations": [
                "Only read-only service status and aggregate counts were inspected.",
                "Private memory contents, task descriptions, customer records, credentials, and payment data were not exposed.",
                "No service mutation or external action was performed.",
            ],
        }
