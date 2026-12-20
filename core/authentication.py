import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from datetime import datetime


class AuthenticationService:
    """Owner authentication with independent, expiring owner sessions.

    The public client-assistance route does not use this service.  Every
    session is an owner-role session and is validated independently.
    """

    SESSION_TTL_SECONDS = 8 * 60 * 60

    def __init__(self, file_path=None, audit_log=None, max_attempts=5,
                 session_ttl_seconds=None):
        if file_path is None:
            file_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data", "authentication.json",
            )
        self.file_path = file_path
        self.audit_log = audit_log
        self.max_attempts = max_attempts
        self.session_ttl_seconds = (
            self.SESSION_TTL_SECONDS if session_ttl_seconds is None
            else max(1, int(session_ttl_seconds))
        )
        self._lock = threading.RLock()
        self._sessions = {}
        self.session_id = None  # compatibility: most recently issued session
        self.username = None
        self.failed_attempts = 0
        self.data = {
            "version": 1, "username": None, "salt": None,
            "password_hash": None, "created": None, "updated": None,
            "failed_attempts": 0,
        }
        self.load()

    def load(self):
        if not os.path.exists(self.file_path):
            return
        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, dict):
                self.data.update(data)
            self.failed_attempts = int(self.data.get("failed_attempts", 0))
        except (OSError, json.JSONDecodeError, ValueError):
            self.failed_attempts = 0

    def save(self):
        folder = os.path.dirname(self.file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        temporary_path = self.file_path + ".tmp"
        with open(temporary_path, "w", encoding="utf-8") as file:
            json.dump(self.data, file, indent=4)
        os.replace(temporary_path, self.file_path)

    def _audit(self, event, data=None):
        if self.audit_log is not None:
            self.audit_log.record(event, category="authentication", data=data)

    @staticmethod
    def _hash_password(password, salt):
        return hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=16384, r=8, p=1
        )

    def is_configured(self):
        return bool(
            self.data.get("username") and self.data.get("salt")
            and self.data.get("password_hash")
        )

    def is_authenticated(self):
        with self._lock:
            self._purge_expired_sessions()
            return bool(self._sessions)

    def setup(self, username, password):
        username = str(username).strip()
        if not username:
            raise ValueError("Username is required.")
        if not password:
            raise ValueError("Password is required.")
        if len(password) < 8:
            raise ValueError("Password must contain at least 8 characters.")
        with self._lock:
            if self.is_configured():
                raise RuntimeError("Authentication is already configured.")
            salt = secrets.token_bytes(16)
            password_hash = self._hash_password(password, salt)
            now = datetime.now().isoformat()
            self.data = {
                "version": 1, "username": username, "salt": salt.hex(),
                "password_hash": password_hash.hex(), "created": now,
                "updated": now, "failed_attempts": 0,
            }
            self.failed_attempts = 0
            self.save()
        self._audit("authentication_identity_created", {"username": username})
        return True

    def reset_password(self, new_password):
        if not self.is_configured():
            raise RuntimeError("Authentication is not configured.")
        if not new_password:
            raise ValueError("Password is required.")
        if len(new_password) < 8:
            raise ValueError("Password must contain at least 8 characters.")
        with self._lock:
            salt = secrets.token_bytes(16)
            password_hash = self._hash_password(new_password, salt)
            self.data["salt"] = salt.hex()
            self.data["password_hash"] = password_hash.hex()
            self.data["updated"] = datetime.now().isoformat()
            self.data["failed_attempts"] = 0
            self.failed_attempts = 0
            self._sessions.clear()
            self.session_id = None
            self.username = None
            self.save()
        self._audit("authentication_password_reset", {
            "username": self.data.get("username"),
            "method": "local_operator_recovery",
        })
        return True

    def login_session(self, username, password):
        """Return a new owner session token, or None when credentials fail."""
        username = str(username).strip()
        with self._lock:
            if not self.is_configured():
                raise RuntimeError("Authentication is not configured.")
            if self.failed_attempts >= self.max_attempts:
                self._audit("authentication_locked", {
                    "username": username,
                    "failed_attempts": self.failed_attempts,
                })
                return None
            stored_username = str(self.data.get("username"))
            valid_username = hmac.compare_digest(username, stored_username)
            try:
                salt = bytes.fromhex(self.data["salt"])
                expected_hash = bytes.fromhex(self.data["password_hash"])
            except (KeyError, ValueError):
                self._audit("authentication_failed", {
                    "reason": "invalid_credential_store"
                })
                return None
            supplied_hash = self._hash_password(password, salt)
            valid_password = hmac.compare_digest(supplied_hash, expected_hash)
            if not (valid_username and valid_password):
                self.failed_attempts += 1
                self.data["failed_attempts"] = self.failed_attempts
                self.save()
                self._audit("authentication_failed", {
                    "reason": "invalid_credentials"
                })
                return None
            self.failed_attempts = 0
            self.data["failed_attempts"] = 0
            self.save()
            token = secrets.token_urlsafe(32)
            now = time.monotonic()
            self._sessions[token] = {
                "username": stored_username, "role": "owner",
                "created_at": now, "expires_at": now + self.session_ttl_seconds,
            }
            self.session_id = token
            self.username = stored_username
        self._audit("authentication_success", {"role": "owner"})
        return token

    def login(self, username, password):
        """Backward-compatible boolean login API."""
        return self.login_session(username, password) is not None

    def _purge_expired_sessions(self):
        now = time.monotonic()
        expired = [
            token for token, session in self._sessions.items()
            if session["expires_at"] <= now
        ]
        for token in expired:
            self._sessions.pop(token, None)
            if self.session_id == token:
                self.session_id = None
        return len(expired)

    def authenticate_session(self, session_id, required_role="owner"):
        if not isinstance(session_id, str) or not session_id:
            return False
        with self._lock:
            self._purge_expired_sessions()
            session = self._sessions.get(session_id)
            if session is None or session.get("role") != required_role:
                return False
            return True

    def session_identity(self, session_id):
        if not self.authenticate_session(session_id):
            return None
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            return {"username": session["username"], "role": session["role"]}

    def logout(self, session_id=None):
        """Revoke only the supplied session; no token means revoke all."""
        with self._lock:
            if session_id:
                self._sessions.pop(session_id, None)
                if self.session_id == session_id:
                    self.session_id = None
            else:
                self._sessions.clear()
                self.session_id = None
                self.username = None
        self._audit("authentication_logout", {
            "scope": "session" if session_id else "all_sessions"
        })

    def require_authentication(self):
        if not self.is_authenticated():
            raise PermissionError("Authentication required.")
        return True

    def status(self):
        with self._lock:
            self._purge_expired_sessions()
            return {
                "configured": self.is_configured(),
                "authenticated": bool(self._sessions),
                "username": self.username,
                "failed_attempts": self.failed_attempts,
                "session_active": bool(self._sessions),
                "active_sessions": len(self._sessions),
                "session_role": "owner",
            }
