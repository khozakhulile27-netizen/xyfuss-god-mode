from datetime import datetime
from threading import Event, Lock, Thread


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
        work_discovery_policy=None,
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
        self.work_discovery_policy = work_discovery_policy

        self.cycles = []
        self.last_cycle = None
        self.work_discovery_query_index = 0
        self._continuous_runtime_stop = Event()
        self._continuous_runtime_lock = Lock()
        self._continuous_runtime_thread = None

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

            metadata = candidate.get("metadata")
            promotion_approval = (
                metadata.get("promotion_approval")
                if isinstance(metadata, dict)
                else None
            )
            if isinstance(promotion_approval, dict) and promotion_approval.get(
                "approval_id"
            ):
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
                execution = (
                    self.autonomous_work_mission_runner
                    .execute_authorized_mission(
                        mission_id
                    )
                )
                processed.append(execution)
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

        selected_query = False

        if not query:
            if self.work_discovery_policy is None:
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

            selection = self.work_discovery_policy.select_query(
                index=self.work_discovery_query_index
            )

            if not isinstance(selection, dict):
                result = {
                    "status": "held",
                    "reason": "Work discovery policy returned an invalid selection.",
                    "safety": safety,
                    "started_at": started_at,
                    "completed_at": datetime.now().isoformat(),
                }
                self.cycles.append(result)
                self.last_cycle = result
                return result

            if selection.get("status") != "selected":
                result = {
                    "status": "held",
                    "reason": selection.get(
                        "reason",
                        "Work discovery policy did not select a query.",
                    ),
                    "safety": safety,
                    "started_at": started_at,
                    "completed_at": datetime.now().isoformat(),
                }
                self.cycles.append(result)
                self.last_cycle = result
                return result

            query = str(selection.get("query", "")).strip()

            if not query:
                result = {
                    "status": "held",
                    "reason": "Work discovery policy selected an empty query.",
                    "safety": safety,
                    "started_at": started_at,
                    "completed_at": datetime.now().isoformat(),
                }
                self.cycles.append(result)
                self.last_cycle = result
                return result

            query_count = selection.get("query_count")

            try:
                query_count = int(query_count)
            except (TypeError, ValueError):
                query_count = 0

            if query_count > 0:
                self.work_discovery_query_index = (
                    (self.work_discovery_query_index + 1)
                    % query_count
                )

            selected_query = True


        if self.configuration.get("freelancer_enabled"):
            provider_name = "freelancer"
        elif self.configuration.get("searxng_enabled"):
            provider_name = "searxng"
        elif self.configuration.get("himalayas_enabled"):
            provider_name = "himalayas"
        else:
            provider_name = "arbeitnow"

        try:
            discovery = (
                self.work_opportunity_discovery_coordinator.discover(
                    query,
                    provider=provider_name,
                )
            )

            approval_requests = self._request_candidate_approvals()
            approved_work = self._process_approved_work()
            mission_progress = self._advance_autonomous_work_missions(
                approved_work.get("missions", [])
            )

            discovery_status = (
                discovery.get("status", "unknown")
                if isinstance(discovery, dict)
                else "unknown"
            )
            cycle_status = (
                discovery_status
                if discovery_status in {"partial", "failed"}
                else "completed"
            )

            result = {
                "status": cycle_status,
                "discovery_status": discovery_status,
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

    def _continuous_runtime_loop(self):
        """Run autonomous work cycles until continuous runtime is stopped."""
        while not self._continuous_runtime_stop.is_set():
            if not self.is_enabled():
                break

            self.run_cycle()

            interval = self.interval_seconds()
            try:
                interval = float(interval)
            except (TypeError, ValueError):
                interval = 300.0

            if interval < 1:
                interval = 1.0

            if self._continuous_runtime_stop.wait(interval):
                break

    def start_continuous_runtime(self):
        """Start the background autonomous runtime worker."""
        with self._continuous_runtime_lock:
            if not self.is_enabled():
                return {
                    "status": "disabled",
                    "reason": "Continuous runtime is disabled.",
                }

            if (
                self._continuous_runtime_thread is not None
                and self._continuous_runtime_thread.is_alive()
            ):
                return {
                    "status": "already_running",
                }

            self._continuous_runtime_stop.clear()

            thread = Thread(
                target=self._continuous_runtime_loop,
                name="xyfuss-continuous-runtime",
                daemon=True,
            )

            self._continuous_runtime_thread = thread
            thread.start()

            return {
                "status": "started",
                "interval_seconds": self.interval_seconds(),
            }

    def stop_continuous_runtime(self):
        """Stop the background autonomous runtime worker."""
        with self._continuous_runtime_lock:
            thread = self._continuous_runtime_thread
            self._continuous_runtime_stop.set()

        if thread is not None and thread.is_alive():
            thread.join(timeout=5)

        with self._continuous_runtime_lock:
            still_running = (
                self._continuous_runtime_thread is not None
                and self._continuous_runtime_thread.is_alive()
            )

            if not still_running:
                self._continuous_runtime_thread = None

        if still_running:
            return {
                "status": "stop_timeout",
                "reason": "Continuous runtime worker did not stop within 5 seconds.",
            }

        return {
            "status": "stopped",
        }

    def status(self):
        """Return runtime controller status."""
        return {
            "version": self.VERSION,
            "enabled": self.is_enabled(),
            "interval_seconds": self.interval_seconds(),
            "continuous_runtime_running": (
                self._continuous_runtime_thread is not None
                and self._continuous_runtime_thread.is_alive()
            ),
            "cycles": len(self.cycles),
            "has_last_cycle": self.last_cycle is not None,
        }
