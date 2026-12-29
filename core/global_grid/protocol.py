"""Ed25519-signed task envelopes for the XYFUSS GLOBAL GRID.

This module verifies task authorization data only. It does not claim leases,
execute actions, or communicate over a network.
"""
from __future__ import annotations

import base64
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)

from .control_plane import ALLOWED_ACTIONS, GlobalGridError

PROTOCOL_VERSION = 1
MAX_ENVELOPE_BYTES = 16 * 1024
MAX_CLOCK_SKEW_SECONDS = 60


def _canonical_json(value: Mapping[str, Any]) -> bytes:
    try:
        encoded = json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise GlobalGridError("Envelope is not canonical JSON data") from exc
    if len(encoded) > MAX_ENVELOPE_BYTES:
        raise GlobalGridError("Envelope exceeds size limit")
    return encoded


def public_key_b64(key: Ed25519PublicKey) -> str:
    raw = key.public_bytes(Encoding.Raw, PublicFormat.Raw)
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def load_public_key_b64(value: str) -> Ed25519PublicKey:
    if not isinstance(value, str) or len(value) > 128:
        raise GlobalGridError("Invalid public key")
    try:
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        return Ed25519PublicKey.from_public_bytes(raw)
    except (ValueError, TypeError) as exc:
        raise GlobalGridError("Invalid public key") from exc


class TaskEnvelopeSigner:
    """Signs bounded task envelopes with a control-plane Ed25519 key."""

    def __init__(self, private_key: Ed25519PrivateKey, *, key_id: str, issuer: str):
        if not isinstance(private_key, Ed25519PrivateKey):
            raise GlobalGridError("An Ed25519 private key is required")
        if not key_id or len(key_id) > 128 or not issuer or len(issuer) > 256:
            raise GlobalGridError("Invalid signing identity")
        self._private_key = private_key
        self.key_id = key_id
        self.issuer = issuer

    def sign_task(self, *, task_id: str, attempt_id: str, node_id: str,
                  action: str, payload: Mapping[str, Any],
                  issued_at: int | None = None, expires_at: int,
                  nonce: str) -> dict[str, Any]:
        if not isinstance(action, str) or action not in ALLOWED_ACTIONS:
            raise GlobalGridError("Action is not allowlisted")
        if not all(isinstance(v, str) and 0 < len(v) <= 256
                   for v in (task_id, attempt_id, node_id, nonce)):
            raise GlobalGridError("Task, attempt, node and nonce identifiers are required")
        if not isinstance(payload, Mapping):
            raise GlobalGridError("Task payload must be an object")
        issued = int(time.time()) if issued_at is None else issued_at
        if isinstance(issued, bool) or not isinstance(issued, int):
            raise GlobalGridError("Invalid issue time")
        if isinstance(expires_at, bool) or not isinstance(expires_at, int) or expires_at <= issued:
            raise GlobalGridError("Invalid task expiry")
        body = {
            "version": PROTOCOL_VERSION, "issuer": self.issuer, "key_id": self.key_id,
            "task_id": task_id, "attempt_id": attempt_id, "node_id": node_id,
            "action": action, "payload": dict(payload), "issued_at": issued,
            "expires_at": expires_at, "nonce": nonce,
        }
        signature = self._private_key.sign(_canonical_json(body))
        return {"body": body, "signature": base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")}


class SQLiteReplayStore:
    """Durably records accepted envelope nonces to prevent replay after restart."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        with sqlite3.connect(self.database_path) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS grid_seen_envelopes (
                issuer TEXT NOT NULL, key_id TEXT NOT NULL, nonce TEXT NOT NULL,
                seen_at INTEGER NOT NULL, PRIMARY KEY (issuer, key_id, nonce))""")

    def consume(self, issuer: str, key_id: str, nonce: str, now: int) -> None:
        try:
            with sqlite3.connect(self.database_path, timeout=10) as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute(
                    "INSERT INTO grid_seen_envelopes(issuer,key_id,nonce,seen_at) VALUES(?,?,?,?)",
                    (issuer, key_id, nonce, now),
                )
        except sqlite3.IntegrityError as exc:
            raise GlobalGridError("Task envelope replay detected") from exc


class TaskEnvelopeVerifier:
    """Verifies signatures, node binding, time bounds and durable replay state."""

    def __init__(self, *, trusted_keys: Mapping[str, Ed25519PublicKey],
                 replay_store: SQLiteReplayStore, node_id: str,
                 clock_skew_seconds: int = MAX_CLOCK_SKEW_SECONDS):
        if not node_id or not 0 <= clock_skew_seconds <= 300:
            raise GlobalGridError("Invalid verifier configuration")
        self.trusted_keys = dict(trusted_keys)
        self.replay_store = replay_store
        self.node_id = node_id
        self.clock_skew_seconds = clock_skew_seconds

    def verify_and_consume(self, envelope: Mapping[str, Any], *,
                           now: int | None = None) -> dict[str, Any]:
        if not isinstance(envelope, Mapping) or set(envelope) != {"body", "signature"}:
            raise GlobalGridError("Malformed task envelope")
        body = envelope["body"]
        if not isinstance(body, Mapping):
            raise GlobalGridError("Malformed task envelope body")
        required = {"version", "issuer", "key_id", "task_id", "attempt_id",
                    "node_id", "action", "payload", "issued_at", "expires_at", "nonce"}
        if set(body) != required:
            raise GlobalGridError("Malformed task envelope fields")
        key_id = body["key_id"]
        key = self.trusted_keys.get(key_id) if isinstance(key_id, str) else None
        if key is None:
            raise GlobalGridError("Untrusted signing key")
        try:
            signature = base64.urlsafe_b64decode(envelope["signature"] + "=" * (-len(envelope["signature"]) % 4))
            key.verify(signature, _canonical_json(body))
        except (InvalidSignature, ValueError, TypeError, AttributeError) as exc:
            raise GlobalGridError("Invalid task envelope signature") from exc
        if (isinstance(body["version"], bool) or
            not isinstance(body["version"], int) or
            body["version"] != PROTOCOL_VERSION):
            raise GlobalGridError("Unsupported task protocol version")
        if body["node_id"] != self.node_id:
            raise GlobalGridError("Task envelope is bound to another node")
        if not isinstance(body["action"], str) or body["action"] not in ALLOWED_ACTIONS:
            raise GlobalGridError("Action is not allowlisted")
        if not isinstance(body["payload"], dict):
            raise GlobalGridError("Task payload must be an object")
        for field in ("issuer", "task_id", "attempt_id", "nonce"):
            if not isinstance(body[field], str) or not 0 < len(body[field]) <= 256:
                raise GlobalGridError("Invalid task envelope identifier")
        issued, expires = body["issued_at"], body["expires_at"]
        if (isinstance(issued, bool) or not isinstance(issued, int) or
            isinstance(expires, bool) or not isinstance(expires, int) or expires <= issued):
            raise GlobalGridError("Invalid task envelope time bounds")
        current = int(time.time()) if now is None else now
        if isinstance(current, bool) or not isinstance(current, int):
            raise GlobalGridError("Invalid verification time")
        if current + self.clock_skew_seconds < issued:
            raise GlobalGridError("Task envelope is not yet valid")
        if current >= expires:
            raise GlobalGridError("Task envelope has expired")
        self.replay_store.consume(body["issuer"], key_id, body["nonce"], current)
        return dict(body)


__all__ = [
    "SQLiteReplayStore", "TaskEnvelopeSigner", "TaskEnvelopeVerifier",
    "load_public_key_b64", "public_key_b64",
]
