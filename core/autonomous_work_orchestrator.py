"""Persistent mission-state foundation for autonomous Xyfuss work."""

import json
import os
import secrets
import tempfile
import threading
from pathlib import Path
from datetime import datetime, timezone


class AutonomousWorkOrchestrator:
    """Own persistent mission coordination state without executing work."""

    CONTRACT_VERSION = "1.0"

    LANES = {
        "coding",
        "commerce",
        "xyfuss_capability",
    }

    STATES = {
        "DISCOVERED",
        "INVESTIGATING",
        "QUALIFIED",
        "MISSION_PREPARED",
        "APPROVAL_PENDING",
        "AUTHORIZED",
        "EXECUTING",
        "VERIFYING",
        "DELIVERED",
        "ACCEPTANCE_PENDING",
        "PAYMENT_DUE",
        "PAYMENT_PENDING",
        "PAYMENT_RECEIVED",
        "RECONCILING",
        "COMPLETED",
        "LEARNED",
        "PAUSED",
        "BLOCKED",
        "RECOVERING",
        "FAILED",
        "CANCELLED",
    }

    TRANSITIONS = {
        "DISCOVERED": {
            "INVESTIGATING",
            "CANCELLED",
        },
        "INVESTIGATING": {
            "QUALIFIED",
            "BLOCKED",
            "FAILED",
            "PAUSED",
            "CANCELLED",
        },
        "QUALIFIED": {
            "MISSION_PREPARED",
            "BLOCKED",
            "CANCELLED",
        },
        "MISSION_PREPARED": {
            "APPROVAL_PENDING",
            "BLOCKED",
            "PAUSED",
            "CANCELLED",
        },
        "APPROVAL_PENDING": {
            "AUTHORIZED",
            "BLOCKED",
            "PAUSED",
            "CANCELLED",
        },
        "AUTHORIZED": {
            "EXECUTING",
            "BLOCKED",
            "PAUSED",
            "CANCELLED",
        },
        "EXECUTING": {
            "VERIFYING",
            "RECOVERING",
            "BLOCKED",
            "PAUSED",
            "FAILED",
        },
        "VERIFYING": {
            "DELIVERED",
            "RECOVERING",
            "BLOCKED",
            "PAUSED",
            "FAILED",
        },
        "DELIVERED": {
            "ACCEPTANCE_PENDING",
            "PAYMENT_DUE",
            "COMPLETED",
        },
        "ACCEPTANCE_PENDING": {
            "PAYMENT_DUE",
            "BLOCKED",
            "FAILED",
        },
        "PAYMENT_DUE": {
            "PAYMENT_PENDING",
        },
        "PAYMENT_PENDING": {
            "PAYMENT_RECEIVED",
            "BLOCKED",
            "PAUSED",
            "FAILED",
        },
        "PAYMENT_RECEIVED": {
            "RECONCILING",
        },
        "RECONCILING": {
            "COMPLETED",
            "RECOVERING",
            "FAILED",
        },
        "COMPLETED": {
            "LEARNED",
        },
        "LEARNED": set(),
        "PAUSED": {
            "INVESTIGATING",
            "EXECUTING",
            "VERIFYING",
            "PAYMENT_PENDING",
            "CANCELLED",
        },
        "BLOCKED": {
            "INVESTIGATING",
            "MISSION_PREPARED",
            "APPROVAL_PENDING",
            "AUTHORIZED",
            "EXECUTING",
            "PAYMENT_PENDING",
            "CANCELLED",
        },
        "RECOVERING": {
            "EXECUTING",
            "VERIFYING",
            "BLOCKED",
            "FAILED",
        },
        "FAILED": {
            "RECOVERING",
            "INVESTIGATING",
            "CANCELLED",
        },
        "CANCELLED": set(),
    }

    TERMINAL_STATES = {
        "LEARNED",
        "CANCELLED",
    }

    def __init__(
        self,
        file_path="data/autonomous_work_missions.json",
    ):
        self.file_path = str(file_path)
        self.missions = []
        self.load_error = None
        self._lock = threading.RLock()
        self.load()

    # -------------------------------------------------
    # TIME / IDENTIFIERS
    # -------------------------------------------------

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _mission_id():
        return "mission_" + secrets.token_hex(12)

    # -------------------------------------------------
    # PERSISTENCE
    # -------------------------------------------------

    def _storage_has_symlink(self):
        path = Path(self.file_path).absolute()
        return any(item.is_symlink() for item in (path, *path.parents))

    def load(self):
        with self._lock:
            self.load_error = None
            self.missions = []
            if self._storage_has_symlink():
                self.load_error = ValueError(
                    "Mission storage cannot use a symbolic link."
                )
                return
            if not os.path.exists(self.file_path):
                return

            try:
                with open(self.file_path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if not isinstance(data, list):
                    raise ValueError("Mission storage must contain a JSON list.")

                seen_mission_ids = set()
                seen_opportunity_ids = set()
                for mission in data:
                    self.validate_mission(mission)
                    mission_id = mission["mission_id"]
                    opportunity_id = mission["opportunity_id"]
                    if mission_id in seen_mission_ids or opportunity_id in seen_opportunity_ids:
                        raise ValueError("Mission storage contains duplicate mission or opportunity identities.")
                    seen_mission_ids.add(mission_id)
                    seen_opportunity_ids.add(opportunity_id)
            except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
                # Preserve the original file. Never silently replace damaged
                # mission history with an empty list on the next write.
                self.load_error = exc
                return

            self.missions = data
            interrupted = False
            for mission in self.missions:
                interrupted_state = mission["state"]
                if interrupted_state in {"EXECUTING", "VERIFYING", "RECONCILING"}:
                    mission["interrupted_state"] = interrupted_state
                    mission["state"] = "RECOVERING"
                    if interrupted_state == "RECONCILING":
                        mission["last_error"] = (
                            "Process restarted during payment reconciliation; "
                            "recheck trusted provider evidence before recording an outcome."
                        )
                        mission["blocker"] = "payment_reconciliation_requires_provider_review"
                        mission["next_action"] = (
                            "verify payment status with the trusted provider before recording an outcome"
                        )
                    else:
                        mission["last_error"] = (
                            "Process restarted during an in-flight execution; "
                            "inspect execution and delivery evidence before retrying."
                        )
                        mission["blocker"] = "process_restart_requires_recovery_review"
                        mission["next_action"] = "inspect execution evidence before any retry"
                    mission["updated_at"] = self._now()
                    interrupted = True
            if interrupted:
                try:
                    self.save()
                except Exception as exc:
                    self.load_error = exc

    def save(self):
        with self._lock:
            if self.load_error is not None:
                detail = (
                    "cannot use a symbolic link"
                    if "symbolic link" in str(self.load_error).lower()
                    else "could not be loaded safely"
                )
                raise RuntimeError(
                    f"Mission storage {detail}; refusing to overwrite it."
                ) from self.load_error
            if self._storage_has_symlink():
                raise RuntimeError("Mission storage cannot use a symbolic link.")

            folder = os.path.dirname(os.path.abspath(self.file_path))
            os.makedirs(folder, exist_ok=True)
            if self._storage_has_symlink():
                raise RuntimeError("Mission storage cannot use a symbolic link.")

            descriptor, temporary_path = tempfile.mkstemp(
                prefix=".autonomous-work-missions-",
                suffix=".tmp",
                dir=folder,
            )
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                    json.dump(
                        self.missions,
                        handle,
                        indent=4,
                        ensure_ascii=False,
                    )
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary_path, self.file_path)
                if os.name == "posix":
                    directory_fd = os.open(folder, os.O_RDONLY)
                    try:
                        os.fsync(directory_fd)
                    finally:
                        os.close(directory_fd)
            finally:
                if os.path.exists(temporary_path):
                    os.unlink(temporary_path)

    # -------------------------------------------------
    # VALIDATION
    # -------------------------------------------------

    def validate_mission(self, mission):
        if not isinstance(mission, dict):
            raise ValueError("Mission must be a dictionary.")

        required_fields = {
            "contract_version",
            "mission_id",
            "opportunity_id",
            "lane",
            "state",
            "current_step",
            "next_action",
            "approval_id",
            "attempt_count",
            "last_error",
            "blocker",
            "created_at",
            "updated_at",
            "completed_at",
        }

        missing = required_fields - set(mission)

        if missing:
            raise ValueError(
                "Mission is missing fields: "
                + ", ".join(sorted(missing))
            )

        if mission["contract_version"] != self.CONTRACT_VERSION:
            raise ValueError(
                "Unsupported mission contract version."
            )

        if not str(mission["mission_id"]).strip():
            raise ValueError("mission_id is required.")

        if not str(mission["opportunity_id"]).strip():
            raise ValueError("opportunity_id is required.")

        if mission["lane"] not in self.LANES:
            raise ValueError("Invalid mission lane.")

        if mission["state"] not in self.STATES:
            raise ValueError("Invalid mission state.")

        if not isinstance(mission["attempt_count"], int):
            raise ValueError(
                "attempt_count must be an integer."
            )

        if mission["attempt_count"] < 0:
            raise ValueError(
                "attempt_count cannot be negative."
            )

        return True

    # -------------------------------------------------
    # MISSION MANAGEMENT
    # -------------------------------------------------

    def create_mission(
        self,
        opportunity_id,
        lane,
        current_step="",
        next_action="investigate",
    ):
        opportunity_id = str(opportunity_id or "").strip()
        lane = str(lane or "").strip()

        if not opportunity_id:
            raise ValueError(
                "opportunity_id is required."
            )

        if lane not in self.LANES:
            raise ValueError(
                "Invalid mission lane."
            )

        with self._lock:
            existing = self.get_mission_by_opportunity(opportunity_id)
            if existing is not None:
                if existing.get("lane") != lane:
                    raise ValueError(
                        "Opportunity already has a mission in a different lane."
                    )
                return existing

            now = self._now()
            mission = {
                "contract_version": self.CONTRACT_VERSION,
                "mission_id": self._mission_id(),
                "opportunity_id": opportunity_id,
                "lane": lane,
                "state": "DISCOVERED",
                "current_step": str(current_step or "").strip(),
                "next_action": str(next_action or "").strip(),
                "approval_id": "",
                "attempt_count": 0,
                "last_error": None,
                "blocker": None,
                "created_at": now,
                "updated_at": now,
                "completed_at": None,
            }
            self.validate_mission(mission)
            self.missions.append(mission)
            try:
                self.save()
            except Exception:
                self.missions.pop()
                raise
            return mission

    def get_mission_by_opportunity(self, opportunity_id):
        """Return the mission matching an opportunity, if one exists."""
        opportunity_id = str(opportunity_id or "").strip()

        if not opportunity_id:
            return None

        with self._lock:
            for mission in self.missions:
                if str(mission.get("opportunity_id", "")).strip() == opportunity_id:
                    return mission
            return None

    def get_mission(self, mission_id):
        mission_id = str(mission_id or "").strip()
        with self._lock:
            for mission in self.missions:
                if mission.get("mission_id") == mission_id:
                    return mission
            return None

    def update_mission(self, mission_id, **updates):
        """Persist a small allow-listed set of execution outcome fields."""
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            allowed = {"last_error", "blocker", "evidence", "mission_plan", "approval_id"}
            unknown = set(updates) - allowed
            if unknown:
                raise ValueError("Unsupported mission update fields: " + ", ".join(sorted(unknown)))
            if "mission_plan" in updates and not isinstance(updates["mission_plan"], dict):
                raise ValueError("mission_plan must be a dictionary.")
            if "approval_id" in updates and not isinstance(updates["approval_id"], str):
                raise ValueError("approval_id must be a string.")
            previous = dict(mission)
            for key, value in updates.items():
                mission[key] = value
            mission["updated_at"] = self._now()
            self.validate_mission(mission)
            try:
                self.save()
            except Exception:
                mission.clear()
                mission.update(previous)
                raise
            return mission

    def transition(
        self,
        mission_id,
        new_state,
        current_step=None,
        next_action=None,
        evidence=None,
    ):
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            new_state = str(new_state or "").strip()
            if new_state not in self.STATES:
                raise ValueError("Invalid mission state.")
            current_state = mission["state"]
            if new_state not in self.TRANSITIONS[current_state]:
                raise ValueError(
                    f"Illegal mission transition: {current_state} -> {new_state}"
                )

            previous = dict(mission)
            mission["state"] = new_state
            if current_step is not None:
                mission["current_step"] = str(current_step).strip()
            if next_action is not None:
                mission["next_action"] = str(next_action).strip()
            if evidence is not None:
                mission["evidence"] = evidence
            mission["updated_at"] = self._now()
            if new_state in self.TERMINAL_STATES:
                mission["completed_at"] = mission["updated_at"]

            self.validate_mission(mission)
            try:
                self.save()
            except Exception:
                mission.clear()
                mission.update(previous)
                raise
            return mission

    def increment_attempt(self, mission_id):
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            previous = dict(mission)
            mission["attempt_count"] += 1
            mission["updated_at"] = self._now()
            self.validate_mission(mission)
            try:
                self.save()
            except Exception:
                mission.clear()
                mission.update(previous)
                raise
            return mission
