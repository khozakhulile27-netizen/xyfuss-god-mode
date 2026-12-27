"""Durable, task-scoped activity events for XYFUSS client operations.

This first storage adapter is intended for the current single-process web server.
It persists events before they are published to EventBus. A multi-worker or
multi-host deployment should replace the JSONL backend with a transactional
database while preserving this interface.
"""

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock


class TaskActivityError(ValueError):
    """Raised when a task activity event is invalid."""


class TaskActivityStore:
    SCHEMA_VERSION = "1.0"
    ACTOR_TYPES = {
        "representative",
        "specialist_agent",
        "source_adapter",
        "policy_engine",
        "human",
        "system",
    }
    STATUSES = {
        "started",
        "progress",
        "completed",
        "blocked",
        "failed",
        "skipped",
    }
    VISIBILITIES = {"client", "tenant_admin", "owner_only"}
    IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")

    def __init__(self, filename="data/task_activity.jsonl"):
        self.path = Path(filename)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        if not self.path.exists():
            descriptor = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
        if os.name == "posix":
            os.chmod(self.path, 0o600)

    @staticmethod
    def _utc_now():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    @classmethod
    def _identifier(cls, value, field):
        if not isinstance(value, str) or not cls.IDENTIFIER.fullmatch(value):
            raise TaskActivityError(f"{field} must be a valid non-empty identifier.")
        return value

    @staticmethod
    def _read_timestamp(value):
        if not isinstance(value, str) or not value.strip():
            raise TaskActivityError("occurred_at must be a UTC ISO 8601 timestamp.")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise TaskActivityError("occurred_at must be a UTC ISO 8601 timestamp.") from exc
        if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            raise TaskActivityError("occurred_at must include a UTC timezone.")
        return value

    def _read_all(self):
        records = []
        try:
            with self.path.open("r", encoding="utf-8") as handle:
                for line_number, line in enumerate(handle, start=1):
                    if not line.strip():
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise RuntimeError(
                            f"Task activity storage is malformed at line {line_number}."
                        ) from exc
                    if not isinstance(record, dict):
                        raise RuntimeError(
                            f"Task activity record at line {line_number} is not an object."
                        )
                    records.append(record)
        except OSError as exc:
            raise RuntimeError("Unable to read task activity storage.") from exc
        return records

    def append_event(
        self,
        *,
        event_id,
        task_id,
        tenant_id,
        event_type,
        actor_type,
        actor_id,
        stage,
        status,
        public_summary,
        correlation_id,
        visibility="client",
        evidence_refs=None,
        details_ref=None,
        occurred_at=None,
    ):
        """Validate and durably append one event; duplicate IDs are idempotent."""
        event_id = self._identifier(event_id, "event_id")
        task_id = self._identifier(task_id, "task_id")
        tenant_id = self._identifier(tenant_id, "tenant_id")
        correlation_id = self._identifier(correlation_id, "correlation_id")

        for field, value in (
            ("event_type", event_type),
            ("actor_id", actor_id),
            ("stage", stage),
            ("public_summary", public_summary),
        ):
            if not isinstance(value, str) or not value.strip():
                raise TaskActivityError(f"{field} must be a non-empty string.")

        if not isinstance(actor_type, str) or actor_type not in self.ACTOR_TYPES:
            raise TaskActivityError("actor_type is not supported.")
        if not isinstance(status, str) or status not in self.STATUSES:
            raise TaskActivityError("status is not supported.")
        if not isinstance(visibility, str) or visibility not in self.VISIBILITIES:
            raise TaskActivityError("visibility is not supported.")

        if evidence_refs is None:
            evidence_refs = []
        if not isinstance(evidence_refs, list) or any(
            not isinstance(item, str) or not item.strip()
            for item in evidence_refs
        ):
            raise TaskActivityError("evidence_refs must be a list of non-empty strings.")

        if details_ref is not None and (
            not isinstance(details_ref, str) or not details_ref.strip()
        ):
            raise TaskActivityError("details_ref must be null or a non-empty string.")

        timestamp = self._read_timestamp(occurred_at or self._utc_now())
        summary = public_summary.strip()
        if len(summary) > 1000:
            raise TaskActivityError("public_summary cannot exceed 1000 characters.")

        with self._lock:
            existing = self._read_all()
            for record in existing:
                if record.get("event_id") == event_id:
                    candidate = {
                        "schema_version": self.SCHEMA_VERSION,
                        "event_id": event_id,
                        "task_id": task_id,
                        "tenant_id": tenant_id,
                        "event_type": event_type.strip(),
                        "occurred_at": timestamp,
                        "actor_type": actor_type,
                        "actor_id": actor_id.strip(),
                        "stage": stage.strip(),
                        "status": status,
                        "public_summary": summary,
                        "details_ref": details_ref,
                        "evidence_refs": list(evidence_refs),
                        "correlation_id": correlation_id,
                        "visibility": visibility,
                    }
                    # When callers omit occurred_at, the store assigns it.
                    # A retry of the same event must therefore remain idempotent
                    # even though a fresh wall-clock timestamp would differ.
                    comparison = dict(candidate)
                    existing_comparison = dict(record)
                    if occurred_at is None:
                        comparison.pop("occurred_at", None)
                        existing_comparison.pop("occurred_at", None)
                    if all(
                        existing_comparison.get(key) == value
                        for key, value in comparison.items()
                    ):
                        return dict(record)
                    raise TaskActivityError("event_id already exists with different content.")

            sequence = 1 + max(
                (
                    record.get("sequence", 0)
                    for record in existing
                    if record.get("task_id") == task_id
                    and record.get("tenant_id") == tenant_id
                    and isinstance(record.get("sequence"), int)
                ),
                default=0,
            )
            record = {
                "schema_version": self.SCHEMA_VERSION,
                "event_id": event_id,
                "task_id": task_id,
                "tenant_id": tenant_id,
                "sequence": sequence,
                "event_type": event_type.strip(),
                "occurred_at": timestamp,
                "actor_type": actor_type,
                "actor_id": actor_id.strip(),
                "stage": stage.strip(),
                "status": status,
                "public_summary": summary,
                "details_ref": details_ref,
                "evidence_refs": list(evidence_refs),
                "correlation_id": correlation_id,
                "visibility": visibility,
            }
            try:
                with self.path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                    handle.flush()
                    os.fsync(handle.fileno())
            except OSError as exc:
                raise RuntimeError("Unable to persist task activity event.") from exc
            return dict(record)

    def list_events(
        self,
        *,
        task_id,
        tenant_id,
        after_sequence=0,
        allowed_visibility=("client",),
    ):
        """Return ordered events only for the exact tenant/task pair."""
        task_id = self._identifier(task_id, "task_id")
        tenant_id = self._identifier(tenant_id, "tenant_id")
        if (
            not isinstance(after_sequence, int)
            or isinstance(after_sequence, bool)
            or after_sequence < 0
        ):
            raise TaskActivityError("after_sequence must be a non-negative integer.")
        if isinstance(allowed_visibility, str):
            raise TaskActivityError("allowed_visibility must be an iterable of visibility values.")
        try:
            allowed = set(allowed_visibility)
        except TypeError as exc:
            raise TaskActivityError("allowed_visibility must be iterable.") from exc
        if not allowed.issubset(self.VISIBILITIES):
            raise TaskActivityError("allowed_visibility contains an unsupported value.")

        with self._lock:
            records = self._read_all()
        selected = [
            dict(record)
            for record in records
            if record.get("task_id") == task_id
            and record.get("tenant_id") == tenant_id
            and record.get("sequence", 0) > after_sequence
            and record.get("visibility") in allowed
        ]
        return sorted(selected, key=lambda item: item["sequence"])
