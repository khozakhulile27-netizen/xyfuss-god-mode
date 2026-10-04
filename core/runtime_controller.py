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
        approval_service=None,
        autonomous_work_orchestrator=None,
        autonomous_work_mission_runner=None,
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
        self.approval_service = approval_service
        self.autonomous_work_orchestrator = autonomous_work_orchestrator
        self.autonomous_work_mission_runner = autonomous_work_mission_runner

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

    def _request_candidate_approvals(self):
        """Create missing human approval requests for ready candidates."""
        if self.approval_service is None:
            return {
                "status": "not_ready",
                "reason": "Approval service is not connected.",
                "requested": [],
                "existing": [],
            }

        requested = []
        existing = []

        for candidate in getattr(self.work_hunter, "candidates", []):
            if candidate.get("status") != "candidate":
                continue

            if candidate.get("next_action") != "approval_required":
                continue

            candidate_id = str(
                candidate.get("candidate_id", "")
            ).strip()

            if not candidate_id:
                continue

            active = self.approval_service.find_active(
                "promote_work_candidate",
                candidate_id,
            )

            if active is not None:
                existing.append(candidate_id)
                continue

            promotion = self.work_hunter.request_candidate_promotion(
                candidate_id
            )
            requested.append(promotion)

        return {
            "status": "completed",
            "requested": requested,
            "existing": existing,
        }

    def _process_approved_work(self):
        """Register approved work and create its autonomous mission."""
        if self.approval_service is None:
            return {
                "status": "not_ready",
                "reason": "Approval service is not connected.",
                "registered": [],
                "missions": [],
            }

        if self.autonomous_work_orchestrator is None:
            return {
                "status": "not_ready",
                "reason": "Autonomous work orchestrator is not connected.",
                "registered": [],
                "missions": [],
            }

        registered = []
        missions = []

        for candidate in getattr(self.work_hunter, "candidates", []):
            if candidate.get("status") != "candidate":
                continue

            if candidate.get("next_action") != "approval_required":
                continue

            candidate_id = str(
                candidate.get("candidate_id", "")
            ).strip()

            if not candidate_id:
                continue

            approval = self.approval_service.find_approved(
                "promote_work_candidate",
                candidate_id,
            )

            if approval is None:
                continue

            approval_id = str(
                approval.get("approval_id", "")
            ).strip()

            if not approval_id:
                continue

            registration = self.work_hunter.register_opportunity(
                candidate_id,
                approval_id=approval_id,
            )

            if not isinstance(registration, dict):
                continue

            if registration.get("status") != "discovered":
                continue

            opportunity_id = str(
                registration.get("opportunity_id", "")
            ).strip()

            if not opportunity_id:
                continue

            registered.append(opportunity_id)

            existing_mission = (
                self.autonomous_work_orchestrator
                .get_mission_by_opportunity(opportunity_id)
            )

            if existing_mission is not None:
                missions.append(existing_mission)
                continue

            metadata = registration.get("metadata")
            metadata = metadata if isinstance(metadata, dict) else {}

            lane = str(
                metadata.get(
                    "work_hunter_lane",
                    candidate.get("lane", ""),
                )
                or ""
            ).strip()

            if not lane:
                continue

            mission = self.autonomous_work_orchestrator.create_mission(
                opportunity_id=opportunity_id,
                lane=lane,
                current_step="approved opportunity registered",
                next_action="investigate opportunity",
            )
            missions.append(mission)

        return {
            "status": "completed",
            "registered": registered,
            "missions": missions,
        }

    def _advance_autonomous_work_missions(self, missions):
        """Advance autonomous missions through controlled pre-execution states."""
        if self.autonomous_work_mission_runner is None:
            return {
                "status": "not_ready",
                "reason": "Autonomous work mission runner is not connected.",
                "processed": [],
            }

        if not isinstance(missions, list):
            return {
                "status": "not_ready",
                "reason": "Mission collection is invalid.",
                "processed": [],
            }

        processed = []

        for mission in missions:
            if not isinstance(mission, dict):
                continue

            mission_id = str(
                mission.get("mission_id", "")
            ).strip()

            if not mission_id:
                continue

            state = str(mission.get("state", "")).strip()

            if state == "APPROVAL_PENDING":
                authorization = (
                    self.autonomous_work_mission_runner.authorize_mission(
                        mission_id
                    )
                )
                processed.append(authorization)
                continue

            if state == "AUTHORIZED":
                processed.append({
                    "status": "already_authorized",
                    "mission_id": mission_id,
                    "mission": mission,
                })
                continue

            investigation = (
                self.autonomous_work_mission_runner.investigate(
                    mission_id
                )
            )
            processed.append(investigation)

            if not isinstance(investigation, dict):
                continue

            investigated_mission = investigation.get("mission")

            if not isinstance(investigated_mission, dict):
                continue

            investigated_state = str(
                investigated_mission.get("state", "")
            ).strip()

            if investigated_state == "QUALIFIED":
                prepared = (
                    self.autonomous_work_mission_runner.prepare_mission(
                        mission_id
                    )
                )
                processed.append(prepared)

                if not isinstance(prepared, dict):
                    continue

                prepared_mission = prepared.get("mission")

                if not isinstance(prepared_mission, dict):
                    continue

                prepared_state = str(
                    prepared_mission.get("state", "")
                ).strip()

                if prepared_state == "MISSION_PREPARED":
                    approval = (
                        self.autonomous_work_mission_runner.request_approval(
                            mission_id
                        )
                    )
                    processed.append(approval)

        return {
            "status": "completed",
            "processed": processed,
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

            approval_requests = self._request_candidate_approvals()
            approved_work = self._process_approved_work()
            mission_progress = self._advance_autonomous_work_missions(
                approved_work.get("missions", [])
            )

            result = {
                "status": "completed",
                "query": query,
                "discovery": discovery,
                "approval_requests": approval_requests,
                "approved_work": approved_work,
                "mission_progress": mission_progress,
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
