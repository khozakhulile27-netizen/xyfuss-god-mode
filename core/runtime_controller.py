from datetime import datetime


class RuntimeController:
    """
    Thin orchestration layer for controlled continuous Xyfuss operation.

    This component coordinates existing services. It does not:
    - approve work
    - execute consequential work
    - spend money
    - contact customers
    - restore backups automatically
    """

    VERSION = "1.0"

    def __init__(
        self,
        configuration,
        maintenance_monitor,
        recovery_manager,
        work_opportunity_discovery_coordinator=None,
        work_hunter=None,
    ):
        if configuration is None:
            raise ValueError("configuration is required.")

        if maintenance_monitor is None:
            raise ValueError("maintenance_monitor is required.")

        if recovery_manager is None:
            raise ValueError("recovery_manager is required.")

        self.configuration = configuration
        self.maintenance_monitor = maintenance_monitor
        self.recovery_manager = recovery_manager
        self.work_opportunity_discovery_coordinator = (
            work_opportunity_discovery_coordinator
        )
        self.work_hunter = work_hunter

        self.cycles = []
        self.last_cycle = None

    def is_enabled(self):
        """Return whether continuous runtime is enabled."""
        return bool(
            self.configuration.get(
                "continuous_runtime_enabled"
            )
        )

    def interval_seconds(self):
        """Return the configured runtime cycle interval."""
        return self.configuration.get(
            "runtime_cycle_interval_seconds"
        )

    def _safety_check(self):
        """Check existing maintenance and recovery readiness."""
        maintenance = self.maintenance_monitor.inspect()

        services = maintenance.get("services", {})
        stability = maintenance.get("stability", {})
        data = maintenance.get("data", {})

        if not (
            services.get("healthy", False)
            and stability.get("healthy", False)
            and data.get("healthy", False)
        ):
            return {
                "safe": False,
                "reason": "Maintenance health check failed.",
                "maintenance": maintenance,
            }

        recovery = self.recovery_manager.recovery_readiness()

        if not recovery.get("ready", False):
            return {
                "safe": False,
                "reason": "Recovery readiness check failed.",
                "maintenance": maintenance,
                "recovery": recovery,
            }

        return {
            "safe": True,
            "maintenance": maintenance,
            "recovery": recovery,
        }

    def run_cycle(self, query=None):
        """
        Run one controlled runtime cycle.

        A cycle may perform discovery/investigation, but it stops before
        consequential execution unless an existing human approval boundary
        is explicitly satisfied elsewhere.
        """
        started_at = datetime.now().isoformat()

        if not self.is_enabled():
            result = {
                "status": "disabled",
                "started_at": started_at,
                "completed_at": datetime.now().isoformat(),
            }
            self.cycles.append(result)
            self.last_cycle = result
            return result

        safety = self._safety_check()

        if not safety.get("safe"):
            result = {
                "status": "held",
                "reason": safety.get("reason"),
                "safety": safety,
                "started_at": started_at,
                "completed_at": datetime.now().isoformat(),
            }
            self.cycles.append(result)
            self.last_cycle = result
            return result

        if (
            self.work_opportunity_discovery_coordinator is None
            or self.work_hunter is None
        ):
            result = {
                "status": "not_ready",
                "reason": "Runtime discovery services are not connected.",
                "safety": safety,
                "started_at": started_at,
                "completed_at": datetime.now().isoformat(),
            }
            self.cycles.append(result)
            self.last_cycle = result
            return result

        if not query:
            result = {
                "status": "awaiting_query",
                "reason": "No discovery query was supplied.",
                "safety": safety,
                "started_at": started_at,
                "completed_at": datetime.now().isoformat(),
            }
            self.cycles.append(result)
            self.last_cycle = result
            return result

        try:
            discovery = (
                self.work_opportunity_discovery_coordinator.discover(
                    query
                )
            )

            result = {
                "status": "completed",
                "query": query,
                "discovery": discovery,
                "safety": safety,
                "started_at": started_at,
                "completed_at": datetime.now().isoformat(),
            }
        except Exception as exc:
            result = {
                "status": "error",
                "query": query,
                "error": str(exc),
                "safety": safety,
                "started_at": started_at,
                "completed_at": datetime.now().isoformat(),
            }

        self.cycles.append(result)
        self.last_cycle = result
        return result

    def status(self):
        """Return runtime controller status."""
        return {
            "version": self.VERSION,
            "enabled": self.is_enabled(),
            "interval_seconds": self.interval_seconds(),
            "cycles": len(self.cycles),
            "has_last_cycle": self.last_cycle is not None,
        }
