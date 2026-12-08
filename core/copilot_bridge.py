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
        authentication=None,
        guardian=None,
        audit_log=None,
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

        self.authentication = authentication
        self.guardian = guardian
        self.audit_log = audit_log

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
    # CUSTOMER INTELLIGENCE ADAPTER
    # =========================================================

    def _execute_customer_intelligence(
        self,
        capability,
        action="status",
        **kwargs
    ):
        """
        Execute controlled customer-intelligence operations through
        the existing CustomerIntelligence service.

        Existing customer storage and intelligence logic are preserved.
        """

        action = str(action or "status").strip().lower()

        allowed_actions = {
            "status",
            "list_customers",
            "get_customer",
            "register_customer",
            "add_history",
            "link_opportunity",
            "link_task",
            "link_project",
            "link_payment",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "customer_intelligence",
                "action": action,
                "message": (
                    "Unsupported customer-intelligence action."
                ),
            }

        customer_intelligence = self.service_registry.get(
            "customer_intelligence"
        )

        if customer_intelligence is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "customer_intelligence",
                "action": action,
                "service": "customer_intelligence",
            }

        if action == "status":
            result = customer_intelligence.status()

            return {
                "status": "SUCCESS",
                "capability_name": "customer_intelligence",
                "action": action,
                "service": "customer_intelligence",
                "result": result,
            }

        if action == "list_customers":
            result = customer_intelligence.list_customers()

            return {
                "status": "SUCCESS",
                "capability_name": "customer_intelligence",
                "action": action,
                "service": "customer_intelligence",
                "result": result,
            }

        if action == "get_customer":
            customer_id = kwargs.get("customer_id")

            if customer_id is None or not str(customer_id).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "customer_intelligence",
                    "action": action,
                    "error": "customer_id is required.",
                }

            result = customer_intelligence.get_customer(
                customer_id
            )

            return {
                "status": "SUCCESS" if result is not None else "NOT_FOUND",
                "capability_name": "customer_intelligence",
                "action": action,
                "service": "customer_intelligence",
                "customer_id": str(customer_id),
                "result": result,
            }

        if action == "register_customer":
            required = {
                "customer_id": kwargs.get("customer_id"),
                "name": kwargs.get("name"),
            }

            for field, value in required.items():
                if value is None or not str(value).strip():
                    return {
                        "status": "ERROR",
                        "capability_name": "customer_intelligence",
                        "action": action,
                        "error": f"{field} is required.",
                    }

            result = customer_intelligence.register_customer(
                customer_id=str(kwargs["customer_id"]).strip(),
                name=str(kwargs["name"]).strip(),
                company=kwargs.get("company", ""),
                email=kwargs.get("email", ""),
                phone=kwargs.get("phone", ""),
                customer_type=kwargs.get(
                    "customer_type",
                    "one_time"
                ),
                status=kwargs.get(
                    "status",
                    "prospect"
                ),
                notes=kwargs.get("notes", ""),
            )

            return {
                "status": "SUCCESS" if result else "ALREADY_EXISTS",
                "capability_name": "customer_intelligence",
                "action": action,
                "service": "customer_intelligence",
                "result": result,
            }

        if action == "add_history":
            customer_id = kwargs.get("customer_id")
            event = kwargs.get("event")

            if customer_id is None or not str(customer_id).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "customer_intelligence",
                    "action": action,
                    "error": "customer_id is required.",
                }

            if event is None or not str(event).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "customer_intelligence",
                    "action": action,
                    "error": "event is required.",
                }

            result = customer_intelligence.add_history(
                customer_id=customer_id,
                event=event,
                details=kwargs.get("details"),
            )

            return {
                "status": "SUCCESS" if result is not None else "NOT_FOUND",
                "capability_name": "customer_intelligence",
                "action": action,
                "service": "customer_intelligence",
                "result": result,
            }

        link_methods = {
            "link_opportunity": (
                "link_opportunity",
                "opportunity_id",
            ),
            "link_task": (
                "link_task",
                "task_reference",
            ),
            "link_project": (
                "link_project",
                "project_reference",
            ),
            "link_payment": (
                "link_payment",
                "transaction_id",
            ),
        }

        if action in link_methods:
            method_name, argument_name = link_methods[action]

            customer_id = kwargs.get("customer_id")
            reference = kwargs.get(argument_name)

            if customer_id is None or not str(customer_id).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "customer_intelligence",
                    "action": action,
                    "error": "customer_id is required.",
                }

            if reference is None or not str(reference).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "customer_intelligence",
                    "action": action,
                    "error": f"{argument_name} is required.",
                }

            method = getattr(
                customer_intelligence,
                method_name,
            )

            result = method(
                customer_id,
                reference,
            )

            return {
                "status": "SUCCESS" if result is not None else "NOT_FOUND",
                "capability_name": "customer_intelligence",
                "action": action,
                "service": "customer_intelligence",
                "result": result,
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

    def _execute_backup_recovery(
        self,
        capability,
        action="status",
        **kwargs
    ):
        """
        Execute controlled backup/recovery operations through the
        existing BackupManager and RecoveryManager services.
        """
        action = str(action or "status").strip().lower()

        allowed_actions = {
            "status",
            "backup",
            "snapshot",
            "verify",
            "readiness",
            "restore",
            "recovery",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "backup_recovery",
                "action": action,
                "message": (
                    "Supported backup-recovery actions are: "
                    "status, backup, snapshot, verify, readiness, "
                    "restore, recovery."
                ),
            }

        registry = self.service_registry

        backup_manager = registry.get("backup_manager")
        recovery_manager = registry.get("recovery_manager")

        if backup_manager is None or recovery_manager is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "backup_recovery",
                "action": action,
                "services": {
                    "backup_manager": (
                        "AVAILABLE"
                        if backup_manager is not None
                        else "UNAVAILABLE"
                    ),
                    "recovery_manager": (
                        "AVAILABLE"
                        if recovery_manager is not None
                        else "UNAVAILABLE"
                    ),
                },
                "message": (
                    "Existing backup/recovery services are not fully wired."
                ),
            }

        if action == "verify":
            verified = recovery_manager.verify_recovery_point()

            return {
                "status": "SUCCESS" if verified else "ERROR",
                "capability_name": "backup_recovery",
                "action": action,
                "service": "recovery_manager",
                "verified": bool(verified),
                "message": (
                    "Recovery point verification executed through the "
                    "existing Xyfuss RecoveryManager."
                ),
            }

        if action == "readiness":
            readiness = recovery_manager.recovery_readiness()

            return {
                "status": "SUCCESS",
                "capability_name": "backup_recovery",
                "action": action,
                "service": "recovery_manager",
                "recovery_readiness": readiness,
                "message": (
                    "Recovery readiness checked through the existing "
                    "Xyfuss RecoveryManager."
                ),
            }

        if action == "status":
            readiness = recovery_manager.recovery_readiness()

            return {
                "status": "SUCCESS",
                "capability_name": "backup_recovery",
                "action": action,
                "services": [
                    "backup_manager",
                    "recovery_manager",
                ],
                "backup_manager": {
                    "service": "backup_manager",
                    "status": "AVAILABLE",
                },
                "recovery_manager": {
                    "service": "recovery_manager",
                    "status": "AVAILABLE",
                },
                "recovery_readiness": readiness,
                "message": (
                    "Backup/recovery status retrieved through the "
                    "existing Xyfuss services."
                ),
            }

        if action == "backup":
            file_path = kwargs.get("file")

            if file_path is None:
                file_path = kwargs.get("file_path")

            if file_path is None or not str(file_path).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "backup_recovery",
                    "action": action,
                    "error": "file is required.",
                }

            file_path = str(file_path).strip()
            result = backup_manager.backup_file(file_path)

            return {
                "status": "SUCCESS" if result else "ERROR",
                "capability_name": "backup_recovery",
                "action": action,
                "service": "backup_manager",
                "file": file_path,
                "result": result,
                "message": (
                    "File backup executed through the existing "
                    "Xyfuss BackupManager."
                ),
            }

        if action == "snapshot":
            reason = kwargs.get(
                "reason",
                "copilot_snapshot"
            )

            result = backup_manager.create_snapshot(
                reason=reason
            )

            return {
                "status": "SUCCESS" if result else "ERROR",
                "capability_name": "backup_recovery",
                "action": action,
                "service": "backup_manager",
                "reason": reason,
                "snapshot": result,
                "message": (
                    "Project snapshot created through the existing "
                    "Xyfuss BackupManager."
                ),
            }

        if action == "recovery":
            reason = kwargs.get(
                "reason",
                "copilot_recovery_point"
            )

            result = recovery_manager.create_recovery_point(
                reason=reason
            )

            return {
                "status": "SUCCESS" if result else "ERROR",
                "capability_name": "backup_recovery",
                "action": action,
                "service": "recovery_manager",
                "reason": reason,
                "recovery_point": result,
                "message": (
                    "Recovery point created through the existing "
                    "Xyfuss RecoveryManager."
                ),
            }

        if action == "restore":
            snapshot = kwargs.get("snapshot")
            confirm = kwargs.get("confirm", False)

            if not confirm:
                return {
                    "status": "CONFIRMATION_REQUIRED",
                    "capability_name": "backup_recovery",
                    "action": action,
                    "snapshot": snapshot,
                    "message": (
                        "Restore requires explicit confirmation."
                    ),
                }

            result = recovery_manager.restore(
                snapshot=snapshot,
                confirm=True,
            )

            return {
                "status": "SUCCESS" if result else "ERROR",
                "capability_name": "backup_recovery",
                "action": action,
                "service": "recovery_manager",
                "snapshot": snapshot,
                "result": result,
                "message": (
                    "Restore executed through the existing "
                    "Xyfuss RecoveryManager."
                ),
            }

    def _execute_data_intelligence(
        self,
        capability,
        action="status",
        **kwargs
    ):
        """
        Execute controlled data-intelligence operations through the
        existing DataJobOrchestrator service.

        Existing data engines and orchestration are preserved.
        """
        action = str(action or "status").strip().lower()

        allowed_actions = {
            "status",
            "run",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "data_intelligence",
                "action": action,
                "message": (
                    "Supported data-intelligence actions are: "
                    "status, run."
                ),
            }

        orchestrator = self.service_registry.get(
            "data_job_orchestrator"
        )

        if orchestrator is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "data_intelligence",
                "action": action,
                "service": "data_job_orchestrator",
                "message": (
                    "The existing DataJobOrchestrator service "
                    "is not registered."
                ),
            }

        if action == "status":
            status_method = getattr(
                orchestrator,
                "status",
                None
            )

            if callable(status_method):
                result = status_method()

                return {
                    "status": "SUCCESS",
                    "capability_name": "data_intelligence",
                    "action": action,
                    "service": "data_job_orchestrator",
                    "result": result,
                    "message": (
                        "Data-intelligence status retrieved through "
                        "the existing DataJobOrchestrator."
                    ),
                }

            last_job = getattr(
                orchestrator,
                "last_job",
                None
            )

            return {
                "status": "SUCCESS",
                "capability_name": "data_intelligence",
                "action": action,
                "service": "data_job_orchestrator",
                "last_job": last_job,
                "message": (
                    "DataJobOrchestrator is registered. "
                    "No dedicated status method is available."
                ),
            }

        if action == "run":
            input_path = kwargs.get("input_path")

            if input_path is None or not str(input_path).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "data_intelligence",
                    "action": action,
                    "error": "input_path is required.",
                }

            input_path = str(input_path).strip()

            output_path = kwargs.get("output_path")
            report_path = kwargs.get("report_path")

            result = orchestrator.run(
                input_path,
                output_path=output_path,
                report_path=report_path,
            )

            return {
                "status": "SUCCESS",
                "capability_name": "data_intelligence",
                "action": action,
                "service": "data_job_orchestrator",
                "input_path": input_path,
                "output_path": result.get("output_path"),
                "report_path": result.get("report_path"),
                "summary": result.get("summary"),
                "result": result,
                "message": (
                    "Data-intelligence job executed through the "
                    "existing DataJobOrchestrator."
                ),
            }

    def _execute_security_integrity(
        self,
        capability,
        action="status",
        **kwargs
    ):
        """
        Execute controlled security/integrity operations through the
        existing Kernel Guardian and IntegrityChecker services.
        """
        action = str(action or "status").strip().lower()

        allowed_actions = {
            "status",
            "protect",
            "integrity",
            "audit",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "security_integrity",
                "action": action,
                "message": (
                    "Supported security-integrity actions are: "
                    "status, protect, integrity, audit."
                ),
            }

        guardian = self.guardian

        if guardian is None:
            return {
                "status": "SECURITY_NOT_CONFIGURED",
                "capability_name": "security_integrity",
                "action": action,
                "message": "Guardian security service is not wired.",
            }

        if action == "status":
            integrity = getattr(guardian, "integrity", None)

            return {
                "status": "SUCCESS",
                "capability_name": "security_integrity",
                "action": action,
                "services": [
                    "guardian",
                    "integrity_checker",
                ],
                "guardian": {
                    "service": "guardian",
                    "status": "AVAILABLE",
                },
                "integrity_checker": {
                    "service": "integrity_checker",
                    "status": (
                        "AVAILABLE"
                        if integrity is not None
                        else "UNAVAILABLE"
                    ),
                },
                "message": (
                    "Security-integrity status retrieved through "
                    "existing Xyfuss services."
                ),
            }

        if action == "protect":
            file = kwargs.get("file")

            if file is None or not str(file).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "security_integrity",
                    "action": action,
                    "error": "file is required.",
                }

            file = str(file).strip()
            result = guardian.protect_file(file)

            return {
                "status": "SUCCESS" if result else "ERROR",
                "capability_name": "security_integrity",
                "action": action,
                "service": "guardian",
                "file": file,
                "result": result,
                "message": (
                    "File protection executed through the existing "
                    "Xyfuss Guardian."
                ),
            }

        if action == "integrity":
            file = kwargs.get("file")

            if file is None or not str(file).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "security_integrity",
                    "action": action,
                    "error": "file is required.",
                }

            file = str(file).strip()
            result = guardian.check_file(file)

            return {
                "status": "SUCCESS" if result else "ERROR",
                "capability_name": "security_integrity",
                "action": action,
                "service": "guardian",
                "file": file,
                "result": result,
                "message": (
                    "File integrity check executed through the existing "
                    "Xyfuss Guardian."
                ),
            }

        if action == "audit":
            audit = self.audit_log

            if audit is None:
                return {
                    "status": "SECURITY_NOT_CONFIGURED",
                    "capability_name": "security_integrity",
                    "action": action,
                    "message": "AuditLog service is not wired.",
                }

            logs = getattr(audit, "logs", [])

            return {
                "status": "SUCCESS",
                "capability_name": "security_integrity",
                "action": action,
                "service": "audit_log",
                "count": len(logs),
                "logs": logs[-20:],
                "message": (
                    "Recent security audit events retrieved through "
                    "the existing Xyfuss AuditLog service."
                ),
            }

    def _security_check(self, capability_name, action=None):
        """
        Enforce the Copilot security boundary.

        The Kernel supplies the existing Authentication, Guardian,
        and AuditLog services. The bridge never creates duplicates.
        """

        capability_name = str(capability_name or "").strip()
        action = str(action or "").strip()

        # Fail closed if the bridge was created without Kernel security.
        if self.authentication is None:
            return {
                "status": "SECURITY_NOT_CONFIGURED",
                "capability_name": capability_name,
                "action": action,
                "message": (
                    "Copilot execution requires the Kernel security "
                    "services to be wired."
                ),
            }

        if not self.authentication.is_authenticated():
            if self.audit_log is not None:
                self.audit_log.record(
                    "copilot_execution_denied",
                    category="security",
                    data={
                        "reason": "authentication_required",
                        "capability_name": capability_name,
                        "action": action,
                    },
                )

            return {
                "status": "AUTHENTICATION_REQUIRED",
                "capability_name": capability_name,
                "action": action,
                "message": "Authentication is required before Copilot execution.",
            }

        if self.audit_log is not None:
            self.audit_log.record(
                "copilot_execution_authorized",
                category="security",
                data={
                    "username": self.authentication.username,
                    "capability_name": capability_name,
                    "action": action,
                },
            )

        return None

    def _execute_problem_investigation(
        self,
        capability,
        action="investigate",
        **kwargs
    ):
        """
        Execute the existing analysis-only problem investigation workflow.

        Investigation does not solve problems, modify files, execute repairs,
        or bypass the existing approval/security boundaries.
        """
        action = str(action or "investigate").strip().lower()

        if action != "investigate":
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "problem_investigation",
                "action": action,
                "message": (
                    "Only the investigate action is supported by the "
                    "problem investigation capability."
                ),
            }

        problem = str(kwargs.get("problem") or "").strip()

        if not problem:
            return {
                "status": "INVALID_REQUEST",
                "capability_name": "problem_investigation",
                "action": action,
                "message": "A problem description is required.",
            }

        service = self.service_registry.get(
            "intelligence_orchestrator"
        )

        if service is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "problem_investigation",
                "action": action,
                "service": "intelligence_orchestrator",
                "message": (
                    "The existing IntelligenceOrchestrator service "
                    "is not registered."
                ),
            }

        result = service.investigate(problem)

        return {
            "status": "SUCCESS",
            "capability_name": "problem_investigation",
            "action": action,
            "service": "intelligence_orchestrator",
            "problem": problem,
            "investigation": result,
        }

    def _execute_coding_work(self, capability, action="plan", **kwargs):
        """
        Prepare a coding-work plan through the existing controlled executor.

        This adapter deliberately exposes planning only. It never forwards
        caller-supplied approval data, so this entry point cannot modify a
        project. A separate, verified approval workflow is required before
        any repair can be executed.
        """
        action = str(action or "plan").strip().lower()

        if action != "plan":
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "coding_work",
                "action": action,
                "message": "Only non-mutating coding plan preparation is enabled.",
            }

        problem = str(kwargs.get("problem") or "").strip()
        project_path = kwargs.get("project_path")

        if not problem:
            return {
                "status": "INVALID_REQUEST",
                "capability_name": "coding_work",
                "action": action,
                "message": "A coding problem is required.",
            }

        if not project_path or not str(project_path).strip():
            return {
                "status": "INVALID_REQUEST",
                "capability_name": "coding_work",
                "action": action,
                "message": "A runtime-workspace project_path is required.",
            }

        executor = self.service_registry.get("coding_work_executor")
        if executor is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "coding_work",
                "action": action,
                "service": "coding_work_executor",
            }

        try:
            result = executor.run(
                problem=problem,
                project_path=project_path,
            )
        except (TypeError, ValueError) as error:
            return {
                "status": "INVALID_REQUEST",
                "capability_name": "coding_work",
                "action": action,
                "message": str(error),
            }

        executor_status = (
            str(result.get("status") or "UNKNOWN").strip().upper()
            if isinstance(result, dict)
            else "UNKNOWN"
        )

        return {
            "status": executor_status,
            "capability_name": "coding_work",
            "action": action,
            "service": "coding_work_executor",
            "result": result,
            "execution_allowed": False,
            "message": (
                "Coding work status is reported from the controlled executor. "
                "This Copilot action is planning-only; project modification "
                "remains unavailable through this route."
            ),
        }

    def _execute_work_discovery(
        self,
        capability,
        action="discover",
        **kwargs
    ):
        """
        Execute the existing work-discovery pipeline.

        Discovery searches and investigates opportunities through the existing
        WorkOpportunityDiscoveryCoordinator. It does not accept work,
        commit financially, or bypass existing approval boundaries.
        """
        action = str(action or "discover").strip().lower()

        if action != "discover":
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "work_discovery",
                "action": action,
                "message": (
                    "Only the discover action is supported by the "
                    "work discovery capability."
                ),
            }

        query = str(kwargs.get("query") or "").strip()

        if not query:
            return {
                "status": "INVALID_REQUEST",
                "capability_name": "work_discovery",
                "action": action,
                "message": "A search query is required.",
            }

        service = self.service_registry.get(
            "work_opportunity_discovery_coordinator"
        )

        if service is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "work_discovery",
                "action": action,
                "service": "work_opportunity_discovery_coordinator",
                "message": (
                    "The existing WorkOpportunityDiscoveryCoordinator "
                    "service is not registered."
                ),
            }

        discovery_kwargs = dict(kwargs)
        discovery_kwargs.pop("query", None)
        discovery_kwargs.pop("action", None)

        result = service.discover(
            query,
            **discovery_kwargs
        )

        discovery_status = (
            str(result.get("status") or "UNKNOWN").strip().upper()
            if isinstance(result, dict)
            else "UNKNOWN"
        )

        return {
            "status": discovery_status,
            "capability_name": "work_discovery",
            "action": action,
            "service": "work_opportunity_discovery_coordinator",
            "query": query,
            "result": result,
        }

    def _execute_opportunity_intelligence(
        self,
        capability,
        action="status",
        **kwargs
    ):
        """
        Execute controlled, read-only opportunity-intelligence operations
        through the existing OpportunityIntelligence service.

        Acceptance, payment recording, and other consequential mutations
        remain outside this adapter until explicit approval controls are
        wired.
        """
        action = str(action or "status").strip().lower()

        allowed_actions = {
            "status",
            "list_opportunities",
            "find_opportunities",
            "deadline_opportunities",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "opportunity_intelligence",
                "action": action,
                "message": (
                    "Supported opportunity-intelligence actions are: "
                    "status, list_opportunities, find_opportunities, "
                    "deadline_opportunities."
                ),
            }

        service = self.service_registry.get(
            "opportunity_intelligence"
        )

        if service is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "opportunity_intelligence",
                "action": action,
                "service": "opportunity_intelligence",
                "message": (
                    "The existing OpportunityIntelligence service "
                    "is not registered."
                ),
            }

        if action == "status":
            result = service.status()

        elif action == "list_opportunities":
            result = service.list_opportunities(
                status=kwargs.get("status")
            )

        elif action == "find_opportunities":
            result = service.find_opportunities(
                status=kwargs.get("status"),
                category=kwargs.get("category"),
                source=kwargs.get("source"),
                skill=kwargs.get("skill"),
                project=kwargs.get("project"),
            )

        else:
            include_without_deadline = kwargs.get(
                "include_without_deadline",
                False,
            )

            if isinstance(include_without_deadline, str):
                include_without_deadline = (
                    include_without_deadline.lower()
                    in {"1", "true", "yes", "on"}
                )

            result = service.deadline_opportunities(
                include_without_deadline=bool(
                    include_without_deadline
                )
            )

        return {
            "status": "SUCCESS",
            "capability_name": "opportunity_intelligence",
            "action": action,
            "service": "opportunity_intelligence",
            "result": result,
            "message": (
                "Opportunity-intelligence operation executed "
                "through the existing OpportunityIntelligence service."
            ),
        }

    def _execute_business_management(self, capability, action="status", **kwargs):
        """
        Execute controlled business-management operations through
        existing Xyfuss business services.

        Read-only operations are enabled first. Financial and
        externally consequential operations remain outside this
        adapter until their approval controls are explicitly wired.
        """
        action = str(action or "status").strip().lower()
        registry = self.service_registry

        allowed_actions = {
            "status",
            "customer_status",
            "list_customers",
            "get_customer",
            "list_leads",
            "get_lead",
            "lead_status",
            "list_opportunities",
            "find_opportunities",
            "deadline_opportunities",
            "opportunity_status",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "business_management",
                "action": action,
                "message": (
                    "Only controlled business-management actions are "
                    "currently enabled."
                ),
            }

        customer_intelligence = registry.get("customer_intelligence")
        lead_generation = registry.get("lead_generation")
        opportunity_intelligence = registry.get(
            "opportunity_intelligence"
        )

        services = {
            "customer_intelligence": customer_intelligence,
            "lead_generation": lead_generation,
            "opportunity_intelligence": opportunity_intelligence,
        }

        if action in {
            "customer_status",
            "list_customers",
            "get_customer",
        } and customer_intelligence is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "business_management",
                "action": action,
                "service": "customer_intelligence",
            }

        if action in {
            "list_leads",
            "get_lead",
            "lead_status",
        } and lead_generation is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "business_management",
                "action": action,
                "service": "lead_generation",
            }

        if action in {
            "list_opportunities",
            "find_opportunities",
            "deadline_opportunities",
            "opportunity_status",
        } and opportunity_intelligence is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "business_management",
                "action": action,
                "service": "opportunity_intelligence",
            }

        if action == "status":
            result = {}

            if customer_intelligence is not None:
                result["customers"] = customer_intelligence.status()

            if lead_generation is not None:
                result["leads"] = lead_generation.status()

            if opportunity_intelligence is not None:
                result["opportunities"] = (
                    opportunity_intelligence.status()
                )

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "services": [
                    name
                    for name, service in services.items()
                    if service is not None
                ],
                "result": result,
                "message": (
                    "Business intelligence status retrieved through "
                    "existing Xyfuss services."
                ),
            }

        if action == "customer_status":
            result = customer_intelligence.status()

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "customer_intelligence",
                "result": result,
            }

        if action == "list_customers":
            result = customer_intelligence.list_customers()

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "customer_intelligence",
                "result": result,
            }

        if action == "get_customer":
            customer_id = kwargs.get("customer_id")

            if customer_id is None or not str(customer_id).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "business_management",
                    "action": action,
                    "error": "customer_id is required.",
                }

            result = customer_intelligence.get_customer(
                customer_id
            )

            return {
                "status": "SUCCESS" if result is not None else "NOT_FOUND",
                "capability_name": "business_management",
                "action": action,
                "service": "customer_intelligence",
                "customer_id": str(customer_id),
                "result": result,
            }

        if action == "list_leads":
            result = lead_generation.list_leads(
                status=kwargs.get("status")
            )

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "lead_generation",
                "result": result,
            }

        if action == "get_lead":
            lead_id = kwargs.get("lead_id")

            if lead_id is None or not str(lead_id).strip():
                return {
                    "status": "ERROR",
                    "capability_name": "business_management",
                    "action": action,
                    "error": "lead_id is required.",
                }

            result = lead_generation.get(lead_id)

            return {
                "status": "SUCCESS" if result is not None else "NOT_FOUND",
                "capability_name": "business_management",
                "action": action,
                "service": "lead_generation",
                "lead_id": str(lead_id),
                "result": result,
            }

        if action == "lead_status":
            result = lead_generation.status()

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "lead_generation",
                "result": result,
            }

        if action == "list_opportunities":
            result = opportunity_intelligence.list_opportunities(
                status=kwargs.get("status")
            )

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "opportunity_intelligence",
                "result": result,
            }

        if action == "find_opportunities":
            result = opportunity_intelligence.find_opportunities(
                status=kwargs.get("status"),
                category=kwargs.get("category"),
                source=kwargs.get("source"),
                skill=kwargs.get("skill"),
                project=kwargs.get("project"),
            )

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "opportunity_intelligence",
                "result": result,
            }

        if action == "deadline_opportunities":
            include_without_deadline = kwargs.get(
                "include_without_deadline",
                False,
            )

            if isinstance(include_without_deadline, str):
                include_without_deadline = (
                    include_without_deadline.lower()
                    in {"1", "true", "yes", "on"}
                )

            result = opportunity_intelligence.deadline_opportunities(
                include_without_deadline=bool(
                    include_without_deadline
                )
            )

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "opportunity_intelligence",
                "result": result,
            }

        if action == "opportunity_status":
            result = opportunity_intelligence.status()

            return {
                "status": "SUCCESS",
                "capability_name": "business_management",
                "action": action,
                "service": "opportunity_intelligence",
                "result": result,
            }

        return {
            "status": "ERROR",
            "capability_name": "business_management",
            "action": action,
            "error": "Business action was not handled.",
        }

    def _execute_payment_management(
        self,
        capability,
        action="status",
        **kwargs
    ):
        """
        Execute controlled payment-management operations through
        the existing PaymentGateway service.

        Payment confirmation and webhook processing remain outside
        Copilot execution. A real payment can only become verified
        revenue through the Stripe webhook verification path.
        """
        action = str(action or "status").strip().lower()

        allowed_actions = {
            "status",
            "create_order",
            "create_checkout",
        }

        if action not in allowed_actions:
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "payment_management",
                "action": action,
                "message": (
                    "Only controlled payment actions are currently "
                    "enabled: status, create_order, create_checkout."
                ),
            }

        payment_gateway = self.service_registry.get(
            "payment_gateway"
        )

        if payment_gateway is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "payment_management",
                "action": action,
                "service": "payment_gateway",
                "message": (
                    "The existing PaymentGateway service "
                    "is not registered."
                ),
            }

        try:
            if action == "status":
                result = payment_gateway.status()

            elif action == "create_order":
                title = kwargs.get("title")
                amount = kwargs.get("amount")

                if title is None or not str(title).strip():
                    return {
                        "status": "ERROR",
                        "capability_name": "payment_management",
                        "action": action,
                        "error": "title is required.",
                    }

                if amount is None:
                    return {
                        "status": "ERROR",
                        "capability_name": "payment_management",
                        "action": action,
                        "error": "amount is required.",
                    }

                result = payment_gateway.create_order(
                    title=title,
                    amount=amount,
                    customer_reference=kwargs.get(
                        "customer_reference"
                    ),
                    metadata=kwargs.get("metadata"),
                )

            else:
                order = kwargs.get("order")
                success_url = kwargs.get("success_url")
                cancel_url = kwargs.get("cancel_url")

                if not isinstance(order, dict):
                    return {
                        "status": "ERROR",
                        "capability_name": "payment_management",
                        "action": action,
                        "error": "order must be an object.",
                    }

                if success_url is None or not str(success_url).strip():
                    return {
                        "status": "ERROR",
                        "capability_name": "payment_management",
                        "action": action,
                        "error": "success_url is required.",
                    }

                if cancel_url is None or not str(cancel_url).strip():
                    return {
                        "status": "ERROR",
                        "capability_name": "payment_management",
                        "action": action,
                        "error": "cancel_url is required.",
                    }

                result = payment_gateway.create_checkout_session(
                    order=order,
                    success_url=success_url,
                    cancel_url=cancel_url,
                )

            operation_status = {
                "status": "STATUS_RETRIEVED",
                "create_order": "ORDER_CREATED",
                "create_checkout": "CHECKOUT_CREATED",
            }[action]

            message = {
                "status": (
                    "Payment gateway status retrieved. "
                    "This does not indicate that a payment was received."
                ),
                "create_order": (
                    "Order created. No payment has been confirmed."
                ),
                "create_checkout": (
                    "Checkout session created. Payment remains unconfirmed "
                    "until a valid provider webhook verifies it."
                ),
            }[action]

            return {
                "status": "SUCCESS",
                "operation_status": operation_status,
                "capability_name": "payment_management",
                "action": action,
                "service": "payment_gateway",
                "result": result,
                "message": message,
            }

        except (ValueError, RuntimeError, TypeError) as exc:
            return {
                "status": "ERROR",
                "capability_name": "payment_management",
                "action": action,
                "service": "payment_gateway",
                "error": str(exc),
            }

    def _execute_runtime_controller(
        self,
        capability,
        action="run_cycle",
        **kwargs
    ):
        """
        Execute one controlled RuntimeController cycle.

        This uses the existing runtime orchestration and does not start
        continuous runtime or bypass existing safety and approval boundaries.
        """
        action = str(action or "run_cycle").strip().lower()

        if action != "run_cycle":
            return {
                "status": "UNSUPPORTED_ACTION",
                "capability_name": "runtime_controller",
                "action": action,
                "message": (
                    "Only the run_cycle action is supported by the "
                    "runtime controller capability."
                ),
            }

        service = self.service_registry.get(
            "runtime_controller"
        )

        if service is None:
            return {
                "status": "SERVICE_UNAVAILABLE",
                "capability_name": "runtime_controller",
                "action": action,
                "service": "runtime_controller",
                "message": (
                    "The existing RuntimeController service "
                    "is not registered."
                ),
            }

        query = kwargs.get("query")

        result = service.run_cycle(
            query=query
        )

        return {
            "status": "SUCCESS",
            "capability_name": "runtime_controller",
            "action": action,
            "service": "runtime_controller",
            "query": query,
            "result": result,
        }

    def execute(self, capability_name, **kwargs):
        """
        Controlled execution entry point.

        Resolve the registered capability and route it to its
        controlled execution adapter when one is available.
        """

        action = kwargs.get("action")

        # Delegate authorization to the Kernel's existing Guardian.
        if self.guardian is None:
            return {
                "status": "SECURITY_NOT_CONFIGURED",
                "capability_name": capability_name,
                "action": action,
                "message": (
                    "Copilot execution requires the Kernel Guardian "
                    "security service to be wired."
                ),
            }

        authorization = self.guardian.authorize(
            capability=capability_name,
            action=action,
        )

        if not authorization.get("authorized", False):
            return {
                "status": authorization.get(
                    "status",
                    "AUTHORIZATION_DENIED",
                ),
                "capability_name": capability_name,
                "action": action,
                "message": authorization.get(
                    "reason",
                    "Guardian authorization denied execution.",
                ),
            }

        result = self.get_capability(capability_name)

        if result["status"] != "SUCCESS":
            return result

        capability = result["capability"]
        name = str(capability.get("name", capability_name)).strip().lower()

        if name == "customer_intelligence":
            return self._execute_customer_intelligence(
                capability,
                **kwargs
            )

        if name == "business_management":
            return self._execute_business_management(
                capability,
                **kwargs
            )

        if name == "project_management":
            return self._execute_project_management(
                capability,
                **kwargs
            )

        if name == "security_integrity":
            return self._execute_security_integrity(
                capability,
                **kwargs
            )

        if name == "backup_recovery":
            return self._execute_backup_recovery(
                capability,
                **kwargs
            )

        if name == "data_intelligence":
            return self._execute_data_intelligence(
                capability,
                **kwargs
            )

        if name == "problem_investigation":
            return self._execute_problem_investigation(
                capability,
                **kwargs
            )

        if name == "opportunity_intelligence":
            return self._execute_opportunity_intelligence(
                capability,
                **kwargs
            )

        if name == "coding_work":
            return self._execute_coding_work(
                capability,
                **kwargs
            )

        if name == "work_discovery":
            return self._execute_work_discovery(
                capability,
                **kwargs
            )

        if name == "runtime_controller":
            return self._execute_runtime_controller(
                capability,
                **kwargs
            )

        if name == "payment_management":
            return self._execute_payment_management(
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
