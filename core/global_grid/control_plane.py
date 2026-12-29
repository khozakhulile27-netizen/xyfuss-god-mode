"""Persistent foundation for the XYFUSS GLOBAL GRID control plane.

This module stores node identities, heartbeats, tasks and append-only audit
events. It does not execute tasks or expose a network listener. Dispatch is
disabled unless an operator explicitly enables it in a future deployment.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

ALLOWED_ACTIONS = frozenset({
    "work.discover",
    "data.profile",
    "kaggle.inspect",
})
TASK_STATES = frozenset({
    "awaiting_approval", "queued", "leased", "succeeded",
    "failed", "cancelled", "expired",
})


class GlobalGridError(ValueError):
    """Raised when a Global Grid operation violates its contract."""


class GlobalGridControlPlane:
    """SQLite-backed registry and task ledger; never runs task code."""

    def __init__(self, database_path: str | Path, *, dispatch_enabled: bool = False, approval_service=None, audit_log=None):
        self.database_path = str(database_path)
        self.dispatch_enabled = bool(dispatch_enabled)
        self.approval_service = approval_service
        self.audit_log = audit_log
        self._lock = threading.RLock()
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS grid_nodes (
                    node_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    token_hash TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'offline',
                    created_at REAL NOT NULL,
                    last_seen REAL
                );
                CREATE TABLE IF NOT EXISTS grid_tasks (
                    task_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    state TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    approved_at REAL,
                    approved_node_id TEXT,
                    leased_by TEXT,
                    lease_until REAL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 3,
                    result_json TEXT,
                    UNIQUE(project_id, idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS idx_grid_tasks_dispatch
                    ON grid_tasks(state, expires_at, created_at);
                CREATE TABLE IF NOT EXISTS grid_audit (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event TEXT NOT NULL,
                    subject_id TEXT NOT NULL,
                    occurred_at REAL NOT NULL,
                    data_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS grid_audit_outbox (
                    sequence INTEGER PRIMARY KEY,
                    mirrored_at REAL,
                    last_error TEXT,
                    FOREIGN KEY(sequence) REFERENCES grid_audit(sequence)
                );
            """)
            task_columns = {row["name"] for row in db.execute("PRAGMA table_info(grid_tasks)")}
            if "approved_node_id" not in task_columns:
                db.execute("ALTER TABLE grid_tasks ADD COLUMN approved_node_id TEXT")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    @staticmethod
    def _audit(db: sqlite3.Connection, event: str, subject_id: str,
               data: dict[str, Any] | None = None) -> None:
        cursor = db.execute(
            "INSERT INTO grid_audit(event, subject_id, occurred_at, data_json) "
            "VALUES (?, ?, ?, ?)",
            (event, subject_id, time.time(),
             json.dumps(data or {}, sort_keys=True, separators=(",", ":"))),
        )
        db.execute(
            "INSERT INTO grid_audit_outbox(sequence) VALUES (?)",
            (cursor.lastrowid,),
        )

    def flush_audit_outbox(self, audit_log=None, *, limit: int = 100) -> dict[str, int]:
        """Replay committed Grid events into AuditLog; safe to retry after a crash."""
        target = audit_log or self.audit_log
        if target is None:
            raise GlobalGridError("Xyfuss AuditLog is not configured")
        if not 1 <= limit <= 500:
            raise GlobalGridError("Audit outbox limit must be between 1 and 500")
        with self._lock, self._connect() as db:
            rows = db.execute(
                """SELECT a.sequence,a.event,a.subject_id,a.occurred_at,a.data_json
                FROM grid_audit a JOIN grid_audit_outbox o USING(sequence)
                WHERE o.mirrored_at IS NULL ORDER BY a.sequence LIMIT ?""",
                (limit,),
            ).fetchall()
        mirrored = 0
        for row in rows:
            event_id = "global_grid:" + str(row["sequence"])
            existing = any(
                isinstance(item, dict)
                and isinstance(item.get("data"), dict)
                and item["data"].get("grid_event_id") == event_id
                for item in getattr(target, "logs", [])
            )
            try:
                if not existing:
                    payload = json.loads(row["data_json"])
                    payload["grid_event_id"] = event_id
                    payload["grid_subject_id"] = row["subject_id"]
                    payload["grid_occurred_at"] = row["occurred_at"]
                    target.record(
                        "global_grid." + row["event"],
                        category="global_grid",
                        data=payload,
                    )
            except Exception as exc:
                # Preserve the event for retry and retain a bounded diagnostic.
                with self._lock, self._connect() as db:
                    db.execute(
                        "UPDATE grid_audit_outbox SET last_error=? WHERE sequence=?",
                        (str(exc)[:500], row["sequence"]),
                    )
                raise
            with self._lock, self._connect() as db:
                db.execute(
                    "UPDATE grid_audit_outbox SET mirrored_at=?, last_error=NULL "
                    "WHERE sequence=? AND mirrored_at IS NULL",
                    (time.time(), row["sequence"]),
                )
            mirrored += 1
        with self._connect() as db:
            pending = db.execute(
                "SELECT COUNT(*) FROM grid_audit_outbox WHERE mirrored_at IS NULL"
            ).fetchone()[0]
        return {"mirrored": mirrored, "pending": pending}

    @staticmethod
    def _token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def register_node(self, name: str) -> dict[str, str]:
        name = str(name).strip()
        if not name or len(name) > 80:
            raise GlobalGridError("Node name must contain 1-80 characters")
        node_id = "node_" + uuid.uuid4().hex
        token = secrets.token_urlsafe(36)
        now = time.time()
        with self._lock, self._connect() as db:
            db.execute(
                "INSERT INTO grid_nodes(node_id,name,token_hash,created_at) "
                "VALUES(?,?,?,?)",
                (node_id, name, self._token_hash(token), now),
            )
            self._audit(db, "node.registered", node_id, {"name": name})
        # The raw token is returned exactly once and is never stored.
        return {"node_id": node_id, "token": token}

    def authenticate_node(self, node_id: str, token: str) -> bool:
        if not isinstance(token, str) or not token:
            return False
        with self._connect() as db:
            row = db.execute(
                "SELECT token_hash,status FROM grid_nodes WHERE node_id=?", (node_id,)
            ).fetchone()
        return bool(row and row["status"] != "revoked" and hmac.compare_digest(
            row["token_hash"], self._token_hash(token)
        ))

    def _authenticate_node_in_transaction(
        self, db: sqlite3.Connection, node_id: str, token: str
    ) -> bool:
        """Check node trust while the caller holds a write transaction."""
        if not isinstance(token, str) or not token:
            return False
        row = db.execute(
            "SELECT token_hash,status FROM grid_nodes WHERE node_id=?", (node_id,)
        ).fetchone()
        return bool(
            row
            and row["status"] != "revoked"
            and hmac.compare_digest(row["token_hash"], self._token_hash(token))
        )

    def heartbeat(self, node_id: str, token: str) -> dict[str, Any]:
        now = time.time()
        with self._lock, self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not self._authenticate_node_in_transaction(db, node_id, token):
                raise GlobalGridError("Node authentication failed")
            db.execute(
                "UPDATE grid_nodes SET status='online', last_seen=? WHERE node_id=?",
                (now, node_id),
            )
            self._audit(db, "node.heartbeat", node_id)
        return {"node_id": node_id, "status": "online", "last_seen": now}

    def revoke_node(self, node_id: str) -> None:
        with self._lock, self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute(
                "UPDATE grid_nodes SET status='revoked' WHERE node_id=?",
                (node_id,),
            ).rowcount
            if not changed:
                raise GlobalGridError("Unknown node")
            self._audit(db, "node.revoked", node_id)
            active_tasks = db.execute(
                "SELECT task_id FROM grid_tasks WHERE state='leased' AND leased_by=?",
                (node_id,),
            ).fetchall()
            for task in active_tasks:
                db.execute(
                    "UPDATE grid_tasks SET state='cancelled', leased_by=NULL, lease_until=NULL "
                    "WHERE task_id=? AND state='leased' AND leased_by=?",
                    (task["task_id"], node_id),
                )
                self._audit(db, "task.cancelled", task["task_id"], {
                    "reason": "receiving_node_revoked",
                    "node_id": node_id,
                })

    def create_task(
        self, *, project_id: str, action: str, payload: dict[str, Any],
        idempotency_key: str, ttl_seconds: int = 3600,
        max_attempts: int = 3,
    ) -> dict[str, Any]:
        project_id = str(project_id).strip()
        idempotency_key = str(idempotency_key).strip()
        if not project_id or len(project_id) > 100:
            raise GlobalGridError("A valid project_id is required")
        if action not in ALLOWED_ACTIONS:
            raise GlobalGridError("Action is not in the Global Grid allowlist")
        if not isinstance(payload, dict):
            raise GlobalGridError("Task payload must be a JSON object")
        if not idempotency_key or len(idempotency_key) > 128:
            raise GlobalGridError("A valid idempotency_key is required")
        if isinstance(ttl_seconds, bool) or not 30 <= ttl_seconds <= 86400:
            raise GlobalGridError("Task TTL must be between 30 and 86400 seconds")
        if isinstance(max_attempts, bool) or not 1 <= max_attempts <= 5:
            raise GlobalGridError("max_attempts must be between 1 and 5")
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        if len(encoded.encode("utf-8")) > 16384:
            raise GlobalGridError("Task payload exceeds 16 KiB")
        now = time.time()
        task_id = "task_" + uuid.uuid4().hex
        with self._lock, self._connect() as db:
            existing = db.execute(
                "SELECT * FROM grid_tasks WHERE project_id=? AND idempotency_key=?",
                (project_id, idempotency_key),
            ).fetchone()
            if existing:
                same_request = (
                    existing["action"] == action
                    and existing["payload_json"] == encoded
                    and existing["max_attempts"] == max_attempts
                    and abs((existing["expires_at"] - existing["created_at"]) - ttl_seconds) < 1e-6
                )
                if not same_request:
                    raise GlobalGridError(
                        "Idempotency key was already used for a different task request"
                    )
                return self._task_dict(existing)
            db.execute(
                """INSERT INTO grid_tasks
                (task_id,project_id,action,payload_json,idempotency_key,state,
                 created_at,expires_at,max_attempts)
                VALUES(?,?,?,?,?,'awaiting_approval',?,?,?)""",
                (task_id, project_id, action, encoded, idempotency_key,
                 now, now + ttl_seconds, max_attempts),
            )
            self._audit(db, "task.created", task_id, {
                "project_id": project_id, "action": action,
                "state": "awaiting_approval",
            })
            row = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        return self._task_dict(row)

    @staticmethod
    def _task_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "task_id": row["task_id"], "project_id": row["project_id"],
            "action": row["action"], "payload": json.loads(row["payload_json"]),
            "state": row["state"], "created_at": row["created_at"],
            "expires_at": row["expires_at"], "attempts": row["attempts"],
            "max_attempts": row["max_attempts"],
            "approved_node_id": row["approved_node_id"],
            "leased_by": row["leased_by"], "lease_until": row["lease_until"],
            "result": json.loads(row["result_json"]) if row["result_json"] else None,
        }

    def approve_task(self, task_id: str, *, approved: bool) -> dict[str, Any]:
        """Approve directly only in standalone test/development mode.

        A kernel-connected control plane must consume an ApprovalService
        decision; callers cannot bypass the human approval boundary.
        """
        if self.approval_service is not None:
            raise GlobalGridError(
                "ApprovalService is configured; use approve_task_with_service"
            )
        return self._approve_task(task_id, approved=approved)

    def _approve_task(self, task_id: str, *, approved: bool, approved_node_id: str | None = None) -> dict[str, Any]:
        if approved is not True:
            raise GlobalGridError("Use cancel_task to reject or withdraw a task")
        expired = False
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None or row["state"] != "awaiting_approval":
                raise GlobalGridError("Task is not awaiting approval")
            if row["expires_at"] <= time.time():
                db.execute("UPDATE grid_tasks SET state='expired' WHERE task_id=?",
                           (task_id,))
                self._audit(db, "task.expired", task_id)
                expired = True
            else:
                now = time.time()
                db.execute(
                    "UPDATE grid_tasks SET state='queued', approved_at=?, approved_node_id=? WHERE task_id=?",
                    (now, approved_node_id, task_id),
                )
                self._audit(db, "task.approved", task_id)
                row = db.execute(
                    "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
                ).fetchone()
        if expired:
            raise GlobalGridError("Task has expired")
        return self._task_dict(row)

    def request_task_approval(self, task_id: str, *, node_id: str) -> dict[str, Any]:
        """Create approval bound to this task and one registered receiving node."""
        if self.approval_service is None:
            raise GlobalGridError("Xyfuss ApprovalService is not configured")
        node_id = str(node_id or "").strip()
        if not node_id:
            raise GlobalGridError("A receiving node_id is required for approval")
        with self._connect() as db:
            node = db.execute("SELECT status FROM grid_nodes WHERE node_id=?", (node_id,)).fetchone()
            row = db.execute("SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)).fetchone()
        if node is None or node["status"] == "revoked":
            raise GlobalGridError("Receiving node is unknown or revoked")
        if row is None or row["state"] != "awaiting_approval":
            raise GlobalGridError("Task is not awaiting approval")
        scope = hashlib.sha256(
            (row["project_id"] + "|" + row["action"] + "|" + row["payload_json"] + "|" + node_id).encode("utf-8")
        ).hexdigest()
        request = self.approval_service.create_request(
            action="global_grid.dispatch", scope=scope,
            reason="Approve this exact XYFUSS Global Grid task envelope for one receiving node.",
            risk="remote_task_dispatch", opportunity_id=task_id,
            metadata={"task_id": task_id, "action": row["action"], "project_id": row["project_id"], "node_id": node_id},
        )
        return {"approval_id": request["approval_id"], "token": request["token"], "expires_at": request["expires_at"], "node_id": node_id}

    def approve_task_with_service(self, task_id: str, approval_id: str) -> dict[str, Any]:
        """Consume a matching, unexpired Xyfuss approval before queueing a task."""
        if self.approval_service is None:
            raise GlobalGridError("Xyfuss ApprovalService is not configured")
        with self._connect() as db:
            row = db.execute("SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)).fetchone()
        if row is None or row["state"] != "awaiting_approval":
            raise GlobalGridError("Task is not awaiting approval")
        approval = self.approval_service.get(approval_id)
        metadata = approval.get("metadata", {}) if isinstance(approval, dict) else {}
        node_id = str(metadata.get("node_id", "")).strip()
        if not node_id:
            raise GlobalGridError("Approval is not bound to a receiving node")
        with self._connect() as db:
            node = db.execute("SELECT status FROM grid_nodes WHERE node_id=?", (node_id,)).fetchone()
        if node is None or node["status"] == "revoked":
            raise GlobalGridError("Approved receiving node is unknown or revoked")
        expected_scope = hashlib.sha256(
            (row["project_id"] + "|" + row["action"] + "|" + row["payload_json"] + "|" + node_id).encode("utf-8")
        ).hexdigest()
        if not approval or approval.get("scope") != expected_scope:
            raise GlobalGridError("Approval does not match this task and receiving node")
        validation = self.approval_service.validate(approval_id, "global_grid.dispatch", task_id)
        if not validation.get("valid"):
            raise GlobalGridError("Xyfuss approval is invalid or expired")
        consumed = self.approval_service.consume(approval_id, "global_grid.dispatch", task_id)
        if not consumed.get("consumed"):
            raise GlobalGridError("Xyfuss approval could not be consumed")
        return self._approve_task(task_id, approved=True, approved_node_id=node_id)

    def cancel_task(self, task_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None:
                raise GlobalGridError("Unknown task")
            if row["state"] in {"succeeded", "failed", "cancelled", "expired"}:
                raise GlobalGridError("Task is already terminal")
            db.execute(
                "UPDATE grid_tasks SET state='cancelled', leased_by=NULL, lease_until=NULL "
                "WHERE task_id=?", (task_id,),
            )
            self._audit(db, "task.cancelled", task_id)
            row = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        return self._task_dict(row)

    def claim_task(self, node_id: str, token: str, *, lease_seconds: int = 60):
        """Lease an approved task only when dispatch has been explicitly enabled.

        This method returns task metadata; it never executes the action.
        """
        if not self.dispatch_enabled:
            raise GlobalGridError("Task dispatch is disabled")
        if isinstance(lease_seconds, bool) or not 15 <= lease_seconds <= 300:
            raise GlobalGridError("Lease must be between 15 and 300 seconds")
        now = time.time()
        with self._lock, self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not self._authenticate_node_in_transaction(db, node_id, token):
                raise GlobalGridError("Node authentication failed")
            exhausted = db.execute(
                """SELECT task_id FROM grid_tasks
                WHERE state='leased' AND lease_until<=? AND attempts>=max_attempts""",
                (now,),
            ).fetchall()
            for item in exhausted:
                db.execute(
                    "UPDATE grid_tasks SET state='failed', leased_by=NULL, lease_until=NULL "
                    "WHERE task_id=?",
                    (item["task_id"],),
                )
                self._audit(db, "task.failed", item["task_id"], {
                    "reason": "lease_attempts_exhausted"
                })
            retryable = db.execute(
                "SELECT task_id FROM grid_tasks WHERE state='leased' AND lease_until<=? "
                "AND attempts<max_attempts", (now,),
            ).fetchall()
            for item in retryable:
                db.execute(
                    "UPDATE grid_tasks SET state='queued', leased_by=NULL, lease_until=NULL "
                    "WHERE task_id=?", (item["task_id"],),
                )
                self._audit(db, "task.lease_expired", item["task_id"], {
                    "reason": "lease_elapsed_retry_available"
                })
            expired_tasks = db.execute(
                "SELECT task_id FROM grid_tasks WHERE state IN ('awaiting_approval','queued') "
                "AND expires_at<=?", (now,),
            ).fetchall()
            for item in expired_tasks:
                db.execute(
                    "UPDATE grid_tasks SET state='expired' WHERE task_id=?",
                    (item["task_id"],),
                )
                self._audit(db, "task.expired", item["task_id"], {
                    "reason": "task_ttl_elapsed"
                })
            row = db.execute(
                """SELECT * FROM grid_tasks WHERE state='queued' AND expires_at>?
                AND attempts<max_attempts AND (approved_node_id IS NULL OR approved_node_id=?)
                ORDER BY created_at LIMIT 1""",
                (now, node_id),
            ).fetchone()
            if row is None:
                return None
            until = min(now + lease_seconds, row["expires_at"])
            db.execute(
                """UPDATE grid_tasks SET state='leased', leased_by=?, lease_until=?,
                attempts=attempts+1 WHERE task_id=? AND state='queued'""",
                (node_id, until, row["task_id"]),
            )
            self._audit(db, "task.leased", row["task_id"], {"node_id": node_id, "approved_node_id": row["approved_node_id"]})
            claimed = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (row["task_id"],)
            ).fetchone()
        return self._task_dict(claimed)

    def renew_task_lease(self, node_id: str, token: str, task_id: str, *,
                         lease_seconds: int = 60) -> dict[str, Any]:
        """Extend only the caller's still-live lease on a non-expired task."""
        if not self.dispatch_enabled:
            raise GlobalGridError("Task dispatch is disabled")
        if isinstance(lease_seconds, bool) or not 15 <= lease_seconds <= 300:
            raise GlobalGridError("Lease must be between 15 and 300 seconds")
        now = time.time()
        expired = False
        updated = None
        with self._lock, self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not self._authenticate_node_in_transaction(db, node_id, token):
                raise GlobalGridError("Node authentication failed")
            row = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None or row["state"] != "leased":
                raise GlobalGridError("Task has no active lease")
            if row["leased_by"] != node_id:
                raise GlobalGridError("Task lease belongs to another node")
            if row["lease_until"] is None or row["lease_until"] <= now:
                raise GlobalGridError("Task lease has expired")
            if row["expires_at"] <= now:
                db.execute(
                    "UPDATE grid_tasks SET state='expired', leased_by=NULL, lease_until=NULL "
                    "WHERE task_id=?", (task_id,),
                )
                self._audit(db, "task.expired", task_id, {"reason": "task_ttl_elapsed"})
                expired = True
            else:
                until = min(now + lease_seconds, row["expires_at"])
                db.execute(
                    "UPDATE grid_tasks SET lease_until=? WHERE task_id=? AND state='leased' "
                    "AND leased_by=?", (until, task_id, node_id),
                )
                self._audit(db, "task.lease_renewed", task_id, {"node_id": node_id})
                updated = db.execute(
                    "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
                ).fetchone()
        if expired:
            raise GlobalGridError("Task has expired")
        return self._task_dict(updated)
    def acknowledge_task(self, node_id: str, token: str, task_id: str, *,
                         succeeded: bool, result: dict[str, Any] | None = None):
        """Accept a bounded result from the node holding the active lease.

        This records a worker's report; it does not verify or execute the work.
        """
        if not isinstance(succeeded, bool):
            raise GlobalGridError("succeeded must be a boolean")
        if result is not None and not isinstance(result, dict):
            raise GlobalGridError("Task result must be a JSON object")
        encoded = json.dumps(result or {}, sort_keys=True, separators=(",", ":"))
        if len(encoded.encode("utf-8")) > 16384:
            raise GlobalGridError("Task result exceeds 16 KiB")
        now = time.time()
        with self._lock, self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not self._authenticate_node_in_transaction(db, node_id, token):
                raise GlobalGridError("Node authentication failed")
            row = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None or row["state"] != "leased":
                raise GlobalGridError("Task has no active lease")
            if row["leased_by"] != node_id:
                raise GlobalGridError("Task lease belongs to another node")
            if row["lease_until"] is None or row["lease_until"] <= now:
                raise GlobalGridError("Task lease has expired")
            if row["expires_at"] <= now:
                state = "expired"
                self._audit(db, "task.expired", task_id, {"reason": "task_ttl_elapsed"})
            else:
                state = "succeeded" if succeeded else "failed"
                self._audit(db, "task." + state, task_id, {"node_id": node_id})
            db.execute(
                "UPDATE grid_tasks SET state=?, result_json=?, leased_by=NULL, "
                "lease_until=NULL WHERE task_id=?",
                (state, encoded, task_id),
            )
            updated = db.execute(
                "SELECT * FROM grid_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        return self._task_dict(updated)
    def audit_events(self, *, after_sequence: int = 0, limit: int = 100):
        if not 1 <= limit <= 500:
            raise GlobalGridError("Audit limit must be between 1 and 500")
        with self._connect() as db:
            rows = db.execute(
                """SELECT sequence,event,subject_id,occurred_at,data_json
                FROM grid_audit WHERE sequence>? ORDER BY sequence LIMIT ?""",
                (after_sequence, limit),
            ).fetchall()
        return [{
            "sequence": row["sequence"], "event": row["event"],
            "subject_id": row["subject_id"], "occurred_at": row["occurred_at"],
            "data": json.loads(row["data_json"]),
        } for row in rows]

    def _pending_audit_count(self) -> int:
        with self._connect() as db:
            return int(db.execute(
                "SELECT COUNT(*) FROM grid_audit_outbox WHERE mirrored_at IS NULL"
            ).fetchone()[0])

    def status(self) -> dict[str, Any]:
        with self._connect() as db:
            nodes = db.execute(
                "SELECT status,COUNT(*) AS count FROM grid_nodes GROUP BY status"
            ).fetchall()
            tasks = db.execute(
                "SELECT state,COUNT(*) AS count FROM grid_tasks GROUP BY state"
            ).fetchall()
        return {
            "component": "xyfuss_global_grid_control_plane",
            "dispatch_enabled": self.dispatch_enabled,
            "nodes": {row["status"]: row["count"] for row in nodes},
            "tasks": {row["state"]: row["count"] for row in tasks},
            "execution": "not_performed_by_control_plane",
            "audit_outbox_pending": self._pending_audit_count(),
        }
