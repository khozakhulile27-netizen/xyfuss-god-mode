"""Persistent, fail-closed mission coordination for autonomous Xyfuss work."""

import json
import os
import secrets
import tempfile
import threading
from datetime import datetime, timezone


class AutonomousWorkOrchestrator:
    """Own mission state; execution remains delegated to existing services.

    Mission records are idempotent by opportunity, persisted atomically, and
    guarded within a process. Consequential stages require evidence and the
    existing human approval boundary remains in the mission runner/lifecycle.
    """

    CONTRACT_VERSION = "1.0"
    LANES = {"coding", "commerce", "xyfuss_capability"}
    PAYMENT_STATUSES = {
        "expected", "due", "pending", "received", "failed", "disputed"
    }

    STATES = {
        "DISCOVERED", "INVESTIGATING", "QUALIFIED", "MISSION_PREPARED",
        "APPROVAL_PENDING", "AUTHORIZED", "EXECUTING", "VERIFYING",
        "DELIVERED", "ACCEPTANCE_PENDING", "PAYMENT_DUE",
        "PAYMENT_PENDING", "PAYMENT_RECEIVED", "PAYMENT_FAILED",
        "PAYMENT_DISPUTED", "RECONCILING", "COMPLETED", "LEARNED",
        "PAUSED", "BLOCKED", "RECOVERING", "FAILED", "CANCELLED",
    }

    TRANSITIONS = {
        "DISCOVERED": {"INVESTIGATING", "CANCELLED"},
        "INVESTIGATING": {"QUALIFIED", "BLOCKED", "FAILED", "PAUSED", "CANCELLED"},
        "QUALIFIED": {"MISSION_PREPARED", "BLOCKED", "CANCELLED"},
        "MISSION_PREPARED": {"APPROVAL_PENDING", "BLOCKED", "PAUSED", "CANCELLED"},
        "APPROVAL_PENDING": {"AUTHORIZED", "BLOCKED", "PAUSED", "CANCELLED"},
        "AUTHORIZED": {"EXECUTING", "BLOCKED", "PAUSED", "CANCELLED"},
        "EXECUTING": {"VERIFYING", "RECOVERING", "BLOCKED", "PAUSED", "FAILED"},
        "VERIFYING": {"DELIVERED", "RECOVERING", "BLOCKED", "PAUSED", "FAILED"},
        "DELIVERED": {"ACCEPTANCE_PENDING", "PAYMENT_DUE"},
        "ACCEPTANCE_PENDING": {"PAYMENT_DUE", "BLOCKED", "FAILED"},
        "PAYMENT_DUE": {"PAYMENT_PENDING", "PAYMENT_RECEIVED", "PAYMENT_FAILED", "PAYMENT_DISPUTED"},
        "PAYMENT_PENDING": {"PAYMENT_RECEIVED", "PAYMENT_FAILED", "PAYMENT_DISPUTED", "PAUSED"},
        "PAYMENT_FAILED": {"PAYMENT_PENDING", "PAYMENT_DISPUTED", "PAUSED"},
        "PAYMENT_DISPUTED": {"PAYMENT_PENDING", "PAYMENT_RECEIVED", "PAUSED"},
        "PAYMENT_RECEIVED": {"RECONCILING"},
        "RECONCILING": {"COMPLETED", "RECOVERING", "FAILED"},
        "COMPLETED": {"LEARNED"},
        "LEARNED": set(),
        "PAUSED": {"INVESTIGATING", "EXECUTING", "VERIFYING", "PAYMENT_PENDING", "CANCELLED"},
        "BLOCKED": {"INVESTIGATING", "MISSION_PREPARED", "APPROVAL_PENDING", "AUTHORIZED", "EXECUTING", "PAYMENT_PENDING", "CANCELLED"},
        "RECOVERING": {"EXECUTING", "VERIFYING", "BLOCKED", "FAILED"},
        "FAILED": {"RECOVERING", "INVESTIGATING", "CANCELLED"},
        "CANCELLED": set(),
    }
    TERMINAL_STATES = {"LEARNED", "CANCELLED"}

    def __init__(self, file_path="data/autonomous_work_missions.json", audit_log=None, max_attempts=3):
        self.file_path = file_path
        self.audit_log = audit_log
        self.max_attempts = max(1, int(max_attempts))
        self.missions = []
        self._lock = threading.RLock()
        self.load()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _mission_id():
        return "mission_" + secrets.token_hex(12)

    def _audit(self, event, mission, details=None):
        if self.audit_log is None:
            return
        self.audit_log.record(event, category="work_mission", data={
            "mission_id": mission.get("mission_id"),
            "opportunity_id": mission.get("opportunity_id"),
            "state": mission.get("state"),
            "details": details or {},
        })

    def load(self):
        with self._lock:
            if not os.path.exists(self.file_path):
                self.missions = []
                return
            try:
                with open(self.file_path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
            except (OSError, json.JSONDecodeError):
                self.missions = []
                return
            if not isinstance(data, list):
                self.missions = []
                return
            valid = []
            seen_ids, seen_opportunities = set(), set()
            for mission in data:
                try:
                    self.validate_mission(mission)
                except (TypeError, ValueError):
                    continue
                if mission["mission_id"] in seen_ids or mission["opportunity_id"] in seen_opportunities:
                    continue
                seen_ids.add(mission["mission_id"])
                seen_opportunities.add(mission["opportunity_id"])
                # A process restart during execution cannot prove whether the
                # executor's side effects completed. Stop for explicit recovery.
                if mission["state"] in {"EXECUTING", "VERIFYING"}:
                    mission["interrupted_state"] = mission["state"]
                    mission["state"] = "RECOVERING"
                    mission["last_error"] = "Process restarted during an in-flight execution; inspect result evidence before retrying."
                    mission["updated_at"] = self._now()
                valid.append(mission)
            self.missions = valid
            if any(item.get("interrupted_state") for item in valid):
                self.save()

    def save(self):
        """Atomically replace mission storage so a crash cannot truncate JSON."""
        with self._lock:
            folder = os.path.dirname(os.path.abspath(self.file_path))
            os.makedirs(folder, exist_ok=True)
            fd, temporary = tempfile.mkstemp(prefix=".missions-", suffix=".tmp", dir=folder)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(self.missions, handle, indent=4, ensure_ascii=False)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary, self.file_path)
            except Exception:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
                raise

    def validate_mission(self, mission):
        if not isinstance(mission, dict):
            raise ValueError("Mission must be a dictionary.")
        required = {"contract_version", "mission_id", "opportunity_id", "lane", "state", "current_step", "next_action", "approval_id", "attempt_count", "last_error", "blocker", "created_at", "updated_at", "completed_at"}
        missing = required - set(mission)
        if missing:
            raise ValueError("Mission is missing fields: " + ", ".join(sorted(missing)))
        if mission["contract_version"] != self.CONTRACT_VERSION:
            raise ValueError("Unsupported mission contract version.")
        if not str(mission["mission_id"]).strip() or not str(mission["opportunity_id"]).strip():
            raise ValueError("mission_id and opportunity_id are required.")
        if mission["lane"] not in self.LANES:
            raise ValueError("Invalid mission lane.")
        if mission["state"] not in self.STATES:
            raise ValueError("Invalid mission state.")
        if not isinstance(mission["attempt_count"], int) or mission["attempt_count"] < 0:
            raise ValueError("attempt_count must be a non-negative integer.")
        return True

    def create_mission(self, opportunity_id, lane, current_step="", next_action="investigate"):
        opportunity_id, lane = str(opportunity_id or "").strip(), str(lane or "").strip()
        if not opportunity_id:
            raise ValueError("opportunity_id is required.")
        if lane not in self.LANES:
            raise ValueError("Invalid mission lane.")
        with self._lock:
            existing = self.get_mission_by_opportunity(opportunity_id)
            if existing is not None:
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
                "history": [{"state": "DISCOVERED", "at": now}],
                "payment": {"status": "expected", "expected_amount": None, "actual_amount": None, "currency": None, "source": None, "due_at": None, "received_at": None, "evidence": []},
            }
            self.validate_mission(mission)
            self.missions.append(mission)
            self.save()
            self._audit("mission_created", mission)
            return mission

    def get_mission_by_opportunity(self, opportunity_id):
        opportunity_id = str(opportunity_id or "").strip()
        if not opportunity_id:
            return None
        return next((m for m in self.missions if str(m.get("opportunity_id", "")).strip() == opportunity_id), None)

    def get_mission(self, mission_id):
        mission_id = str(mission_id or "").strip()
        return next((m for m in self.missions if m.get("mission_id") == mission_id), None)

    def update_mission(self, mission_id, **fields):
        """Persist execution/delivery evidence without changing state."""
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            protected = {"mission_id", "opportunity_id", "contract_version", "state", "lane"}
            if protected.intersection(fields):
                raise ValueError("Mission identity and state must use orchestrator APIs.")
            mission.update(fields)
            mission["updated_at"] = self._now()
            self.validate_mission(mission)
            self.save()
            return mission

    def transition(self, mission_id, new_state, current_step=None, next_action=None, evidence=None):
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            new_state = str(new_state or "").strip()
            if new_state not in self.STATES:
                raise ValueError("Invalid mission state.")
            old_state = mission["state"]
            if new_state not in self.TRANSITIONS[old_state]:
                raise ValueError(f"Illegal mission transition: {old_state} -> {new_state}")
            if new_state == "DELIVERED" and not self._has_delivery_evidence(mission, evidence):
                raise ValueError("Verified delivery evidence is required before DELIVERED.")
            if new_state == "RECONCILING" and not self._has_payment_confirmation(mission, evidence):
                raise ValueError("Confirmed payment evidence and reconciliation evidence are required before RECONCILING.")
            if new_state == "COMPLETED" and not self._has_payment_confirmation(mission, evidence):
                raise ValueError("Confirmed payment evidence is required before COMPLETED.")
            if new_state == "LEARNED" and not mission.get("learning_evidence"):
                raise ValueError("Recorded learning evidence is required before LEARNED.")
            now = self._now()
            mission["state"] = new_state
            if current_step is not None:
                mission["current_step"] = str(current_step).strip()
            if next_action is not None:
                mission["next_action"] = str(next_action).strip()
            if evidence is not None:
                mission.setdefault("evidence", []).append({"state": new_state, "at": now, "record": evidence})
            mission.setdefault("history", []).append({"state": new_state, "at": now})
            mission["updated_at"] = now
            if new_state in self.TERMINAL_STATES:
                mission["completed_at"] = now
            self.validate_mission(mission)
            self.save()
            self._audit("mission_transition", mission, {"from": old_state, "to": new_state})
            return mission

    @staticmethod
    def _has_delivery_evidence(mission, evidence):
        if isinstance(evidence, dict) and evidence.get("verified") is True and evidence.get("deliverables"):
            return True
        return any(isinstance(item, dict) and item.get("verified") is True and item.get("deliverables") for item in mission.get("evidence", []))

    @staticmethod
    def _has_payment_confirmation(mission, evidence):
        payment = mission.get("payment")
        if not isinstance(payment, dict) or payment.get("status") != "received":
            return False
        if not payment.get("transaction_id") or payment.get("actual_amount") is None:
            return False
        if not payment.get("currency") or not payment.get("source"):
            return False
        recorded = payment.get("evidence")
        if not isinstance(recorded, list):
            return False
        has_verified_receipt = any(
            isinstance(item, dict)
            and isinstance(item.get("record"), dict)
            and item["record"].get("verified") is True
            and any(
                item["record"].get(key)
                for key in ("receipt", "provider_receipt", "transaction_id", "evidence")
            )
            for item in recorded
        )
        candidate = evidence if isinstance(evidence, dict) else {}
        return (
            has_verified_receipt
            and candidate.get("verified") is True
            and bool(candidate.get("evidence"))
        )

    def record_payment(self, mission_id, status, *, expected_amount=None, actual_amount=None, currency=None, source=None, due_at=None, received_at=None, evidence=None, transaction_id=None):
        """Track quoted or evidenced payments; never assert receipt without proof."""
        status = str(status or "").strip().lower()
        if status not in self.PAYMENT_STATUSES:
            raise ValueError("Unsupported payment status.")
        if status == "received":
            if (
                not isinstance(evidence, dict)
                or evidence.get("verified") is not True
                or not any(evidence.get(key) for key in ("receipt", "provider_receipt", "transaction_id", "evidence"))
            ):
                raise ValueError("Payment evidence must be verified to record receipt.")
            if actual_amount is None or not currency or not source or not transaction_id:
                raise ValueError("Received payment requires actual amount, currency, source, and transaction_id.")
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            state_for = {"due": "PAYMENT_DUE", "pending": "PAYMENT_PENDING", "received": "PAYMENT_RECEIVED", "failed": "PAYMENT_FAILED", "disputed": "PAYMENT_DISPUTED"}
            desired = state_for.get(status)
            if desired and desired != mission["state"] and desired not in self.TRANSITIONS[mission["state"]]:
                raise ValueError(f"Payment status {status} cannot be recorded from mission state {mission['state']}.")
            payment = mission.setdefault("payment", {})
            payment.update({"status": status})
            for key, value in (("expected_amount", expected_amount), ("actual_amount", actual_amount), ("currency", currency), ("source", source), ("due_at", due_at), ("received_at", received_at), ("transaction_id", transaction_id)):
                if value is not None:
                    payment[key] = value
            if evidence:
                payment.setdefault("evidence", []).append({"at": self._now(), "record": evidence})
            mission["updated_at"] = self._now()
            if desired and desired != mission["state"]:
                old_state = mission["state"]
                mission["state"] = desired
                mission.setdefault("history", []).append({"state": desired, "at": mission["updated_at"]})
                self._audit("mission_transition", mission, {"from": old_state, "to": desired})
            self.save()
            self._audit("payment_status_recorded", mission, {"status": status, "transaction_id": transaction_id})
            return mission

    def record_customer_acceptance(self, mission_id, *, accepted, evidence):
        if not isinstance(evidence, (dict, list, str)) or not evidence:
            raise ValueError("Customer acceptance evidence is required.")
        mission = self.get_mission(mission_id)
        if mission is None:
            raise ValueError("Mission not found.")
        if mission["state"] == "DELIVERED":
            mission = self.transition(mission_id, "ACCEPTANCE_PENDING", current_step="await customer acceptance", next_action="record acceptance decision", evidence={"delivery_verified": True})
        if mission["state"] != "ACCEPTANCE_PENDING":
            raise ValueError("Customer acceptance can only be recorded after verified delivery.")
        if accepted is not True:
            self.update_mission(mission_id, customer_acceptance={"accepted": False, "at": self._now(), "evidence": evidence})
            return self.get_mission(mission_id)
        self.update_mission(mission_id, customer_acceptance={"accepted": True, "at": self._now(), "evidence": evidence})
        return self.record_payment(mission_id, "due")

    def record_learning(self, mission_id, evidence):
        if not evidence:
            raise ValueError("Learning evidence is required.")
        mission = self.get_mission(mission_id)
        if mission is None:
            raise ValueError("Mission not found.")
        mission = self.update_mission(mission_id, learning_evidence=evidence)
        if mission["state"] == "COMPLETED":
            return self.transition(mission_id, "LEARNED", current_step="learning recorded", next_action="complete", evidence=evidence)
        return mission

    def recover_interrupted(self, mission_id, *, retry=False):
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            if mission["state"] not in {"RECOVERING", "FAILED"}:
                raise ValueError("Mission is not eligible for recovery.")
            if not retry:
                return {"status": "inspection_required", "mission": mission}
            if mission["attempt_count"] >= self.max_attempts:
                return {"status": "retry_limit_reached", "mission": mission}
            if mission["state"] == "FAILED":
                self.transition(mission_id, "RECOVERING", current_step="recovery requested", next_action="inspect execution evidence")
            mission = self.get_mission(mission_id)
            resume_state = mission.pop("interrupted_state", "EXECUTING")
            target = "VERIFYING" if resume_state == "VERIFYING" else "EXECUTING"
            mission["attempt_count"] += 1
            mission["last_error"] = None
            self.save()
            return {"status": "retry_ready", "mission": self.transition(mission_id, target, current_step="retry authorized", next_action="execute through lifecycle coordinator")}

    def increment_attempt(self, mission_id):
        with self._lock:
            mission = self.get_mission(mission_id)
            if mission is None:
                raise ValueError("Mission not found.")
            mission["attempt_count"] += 1
            mission["updated_at"] = self._now()
            self.validate_mission(mission)
            self.save()
            return mission
