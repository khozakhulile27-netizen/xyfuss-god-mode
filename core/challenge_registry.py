"""Persistent challenge register for owner-controlled XYFUSS challenge tracking.

This module stores challenge metadata and review state only. It does not join,
submit, publish, or perform any external action.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any


CHALLENGE_STATUSES = {
    "discovered",
    "under_review",
    "approved_to_join",
    "joined",
    "researching",
    "building",
    "testing",
    "ready_for_owner_review",
    "submitted",
    "awaiting_judging",
    "judged",
    "withdrawn",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ChallengeRegistry:
    """SQLite-backed challenge register with explicit status validation."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        self._lock = RLock()
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS challenges (
                    challenge_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_url TEXT NOT NULL DEFAULT '',
                    organiser TEXT NOT NULL DEFAULT '',
                    deadline TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL,
                    summary TEXT NOT NULL DEFAULT '',
                    requirements_json TEXT NOT NULL DEFAULT '[]',
                    deliverables_json TEXT NOT NULL DEFAULT '[]',
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        for field in ("requirements", "deliverables", "evidence"):
            item[field] = json.loads(item.pop(field + "_json"))
        return item

    def create(self, title: str, *, source_url: str = "",
               organiser: str = "", deadline: str = "",
               summary: str = "", status: str = "discovered") -> dict[str, Any]:
        title = str(title).strip()
        if not title or len(title) > 200:
            raise ValueError("title must contain 1 to 200 characters")
        if status not in CHALLENGE_STATUSES:
            raise ValueError("unsupported challenge status")
        if len(source_url) > 2000 or len(organiser) > 200:
            raise ValueError("source_url or organiser is too long")
        if len(deadline) > 100 or len(summary) > 8000:
            raise ValueError("deadline or summary is too long")

        challenge_id = "ch_" + uuid.uuid4().hex
        now = _now()
        with self._lock, self._connect() as connection:
            connection.execute(
                """INSERT INTO challenges
                (challenge_id,title,source_url,organiser,deadline,status,summary,
                 created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (challenge_id, title, source_url.strip(), organiser.strip(),
                 deadline.strip(), status, summary.strip(), now, now),
            )
        return self.get(challenge_id)

    def list(self, *, status: str | None = None) -> list[dict[str, Any]]:
        if status is not None and status not in CHALLENGE_STATUSES:
            raise ValueError("unsupported challenge status")
        with self._lock, self._connect() as connection:
            if status:
                rows = connection.execute(
                    "SELECT * FROM challenges WHERE status=? ORDER BY updated_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM challenges ORDER BY updated_at DESC"
                ).fetchall()
        return [self._decode(row) for row in rows]

    def get(self, challenge_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM challenges WHERE challenge_id=?",
                (challenge_id,),
            ).fetchone()
        if row is None:
            raise KeyError("challenge not found")
        return self._decode(row)

    def update(self, challenge_id: str, **changes: Any) -> dict[str, Any]:
        allowed = {
            "title", "source_url", "organiser", "deadline", "status",
            "summary", "requirements", "deliverables", "evidence",
        }
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError("unsupported fields: " + ", ".join(sorted(unknown)))
        if not changes:
            return self.get(challenge_id)
        if "title" in changes:
            title = str(changes["title"]).strip()
            if not title or len(title) > 200:
                raise ValueError("title must contain 1 to 200 characters")
            changes["title"] = title
        if "status" in changes and changes["status"] not in CHALLENGE_STATUSES:
            raise ValueError("unsupported challenge status")

        columns = []
        values: list[Any] = []
        for key, value in changes.items():
            if key in {"requirements", "deliverables", "evidence"}:
                if not isinstance(value, list):
                    raise ValueError(key + " must be a list")
                column = key + "_json"
                value = json.dumps(value, ensure_ascii=False)
            else:
                column = key
                value = str(value).strip()
            columns.append(column + "=?")
            values.append(value)
        columns.append("updated_at=?")
        values.append(_now())
        values.append(challenge_id)

        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "UPDATE challenges SET " + ", ".join(columns) +
                " WHERE challenge_id=?",
                values,
            )
            if cursor.rowcount != 1:
                raise KeyError("challenge not found")
        return self.get(challenge_id)
