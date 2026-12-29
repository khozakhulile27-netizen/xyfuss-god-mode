import hashlib
import hmac
import json
import os
import secrets
import tempfile
import threading
import time
from datetime import datetime


class AuthenticationService:
    """
    Xyfuss authentication boundary.

    Responsibilities:
    - Create the initial local identity credential.
    - Store only a salted password hash.
    - Authenticate a user.
    - Maintain a simple authenticated session.
    - Track failed authentication attempts.
    - Never store plaintext passwords.
    """

    SESSION_TTL_SECONDS = 8 * 60 * 60

    def __init__(
        self,
        file_path=None,
        audit_log=None,
        max_attempts=5,
        session_ttl_seconds=None,
    ):
        if file_path is None:
            file_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data",
                "authentication.json",
            )

        self.file_path = file_path
        self.audit_log = audit_log
        self.max_attempts = max_attempts
        self.session_ttl_seconds = (
            self.SESSION_TTL_SECONDS
            if session_ttl_seconds is None
            else max(1, int(session_ttl_seconds))
        )
        self._lock = threading.RLock()
        self._sessions = {}

        # Compatibility aliases for callers that still use the latest session.
        self.authenticated = False
        self.session_id = None
        self.session_expires_at = None
        self.username = None
        self.failed_attempts = 0

        self.data = {
            "version": 1,
            "username": None,
            "salt": None,
            "password_hash": None,
            "created": None,
            "updated": None,
            "failed_attempts": 0,
        }

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):
        if not os.path.exists(self.file_path):
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            if isinstance(data, dict):
                self.data.update(data)

            self.failed_attempts = int(
                self.data.get("failed_attempts", 0)
            )

        except (OSError, json.JSONDecodeError, ValueError):
            self.data = {
                "version": 1,
                "username": None,
                "salt": None,
                "password_hash": None,
                "created": None,
                "updated": None,
                "failed_attempts": 0,
            }
            self.failed_attempts = 0

    def save(self):
        folder = os.path.dirname(self.file_path)

        if folder:
            os.makedirs(folder, exist_ok=True)

        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".authentication-",
            dir=folder or ".",
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=4)
                file.flush()
                os.fsync(file.fileno())
            if os.name == "posix":
                os.chmod(temporary_path, 0o600)
            os.replace(temporary_path, self.file_path)
            if os.name == "posix":
                os.chmod(self.file_path, 0o600)
        finally:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)

    # -------------------------------------------------
    # AUDIT
    # -------------------------------------------------

    def _audit(self, event, data=None):
        if self.audit_log is not None:
            self.audit_log.record(
                event,
                category="authentication",
                data=data,
            )

    # -------------------------------------------------
    # PASSWORD HASHING
    # -------------------------------------------------

    @staticmethod
    def _hash_password(password, salt):
        return hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=16384,
            r=8,
            p=1,
        )

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def is_configured(self):
        return bool(
            self.data.get("username")
            and self.data.get("salt")
            and self.data.get("password_hash")
        )

    def is_authenticated(self):
        with self._lock:
            self._purge_expired_sessions()
            self.authenticated = bool(self._sessions)
            return self.authenticated

    # -------------------------------------------------
    # INITIAL SETUP
    # -------------------------------------------------

    def setup(self, username, password):
        username = str(username).strip()

        if not username:
            raise ValueError("Username is required.")
        if not password:
            raise ValueError("Password is required.")
        if len(password) < 8:
            raise ValueError("Password must contain at least 8 characters.")
        if self.is_configured():
            raise RuntimeError("Authentication is already configured.")

        salt = secrets.token_bytes(16)
        password_hash = self._hash_password(password, salt)
        now = datetime.now().isoformat()
        self.data = {
            "version": 1,
            "username": username,
            "salt": salt.hex(),
            "password_hash": password_hash.hex(),
            "created": now,
            "updated": now,
            "failed_attempts": 0,
        }
        self.failed_attempts = 0
        self.save()
        self._audit("authentication_identity_created", {"username": username})
        return True

    # -------------------------------------------------
    # LOCAL PASSWORD RECOVERY
    # -------------------------------------------------

    def reset_password(self, new_password):
        """Reset the owner password and revoke every active session."""
        if not self.is_configured():
            raise RuntimeError("Authentication is not configured.")
        if not isinstance(new_password, str) or not new_password:
            raise ValueError("Password is required.")
        if len(new_password) < 8:
            raise ValueError("Password must contain at least 8 characters.")

        salt = secrets.token_bytes(16)
        password_hash = self._hash_password(new_password, salt)
        with self._lock:
            self.data["salt"] = salt.hex()
            self.data["password_hash"] = password_hash.hex()
            self.data["updated"] = datetime.now().isoformat()
            self.data["failed_attempts"] = 0
            self.failed_attempts = 0
            self._sessions.clear()
            self.authenticated = False
            self.session_id = None
            self.session_expires_at = None
            self.username = None
            self.save()

        self._audit("authentication_password_reset", {
            "username": self.data.get("username"),
            "method": "local_operator_recovery",
        })
        return True

    # -------------------------------------------------
    # LOGIN AND INDEPENDENT OWNER SESSIONS
    # -------------------------------------------------

    def login_session(self, username, password):
        """Issue a new owner session without invalidating other active sessions."""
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

            stored_username = str(self.data.get("username") or "")
            if not hmac.compare_digest(username, stored_username):
                self.failed_attempts += 1
                self.data["failed_attempts"] = self.failed_attempts
                self.save()
                self._audit("authentication_failed", {"reason": "invalid_username"})
                return None

            try:
                salt = bytes.fromhex(self.data["salt"])
                expected_hash = bytes.fromhex(self.data["password_hash"])
            except (KeyError, ValueError):
                self._audit("authentication_failed", {"reason": "invalid_credential_store"})
                return None

            supplied_hash = self._hash_password(password, salt)
            if not hmac.compare_digest(supplied_hash, expected_hash):
                self.failed_attempts += 1
                self.data["failed_attempts"] = self.failed_attempts
                self.save()
                self._audit("authentication_failed", {"reason": "invalid_password"})
                return None

            self.failed_attempts = 0
            self.data["failed_attempts"] = 0
            self.save()

            token = secrets.token_urlsafe(32)
            created_at = time.monotonic()
            expires_at = created_at + self.session_ttl_seconds
            self._sessions[token] = {
                "username": stored_username,
                "role": "owner",
                "created_at": created_at,
                "expires_at": expires_at,
            }
            self.session_id = token
            self.session_expires_at = expires_at
            self.username = stored_username
            self.authenticated = True

        self._audit("authentication_success", {"role": "owner"})
        return token

    def login(self, username, password):
        """Backward-compatible boolean login API."""
        return self.login_session(username, password) is not None

    def _purge_expired_sessions(self):
        now = time.monotonic()
        expired = [
            token for token, session in self._sessions.items()
            if session.get("expires_at", 0) <= now
        ]
        for token in expired:
            self._sessions.pop(token, None)

        if self.session_id not in self._sessions:
            replacement = next(iter(self._sessions), None)
            self.session_id = replacement
            current = self._sessions.get(replacement) if replacement else None
            self.session_expires_at = current.get("expires_at") if current else None

        if not self._sessions:
            self.username = None
        self.authenticated = bool(self._sessions)
        return len(expired)

    def logout(self, session_id=None):
        """Revoke one session; omit the token only for an intentional global logout."""
        with self._lock:
            if session_id is None:
                self._sessions.clear()
            else:
                self._sessions.pop(session_id, None)
            self._purge_expired_sessions()

        self._audit("authentication_logout", {
            "scope": "all_sessions" if session_id is None else "session"
        })

    # -------------------------------------------------
    # SESSION
    # -------------------------------------------------

    def authenticate_session(self, session_id, required_role="owner"):
        if not isinstance(session_id, str) or not session_id:
            return False
        with self._lock:
            self._purge_expired_sessions()
            session = self._sessions.get(session_id)
            return bool(session and session.get("role") == required_role)

    def session_identity(self, session_id):
        if not self.authenticate_session(session_id):
            return None
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            return {"username": session["username"], "role": session["role"]}

    def require_authentication(self):
        if not self.authenticate_session(self.session_id):
            raise PermissionError("Authentication required.")

        return True

    def status(self):
        with self._lock:
            self._purge_expired_sessions()
            active = bool(self._sessions)
            return {
                "configured": self.is_configured(),
                "authenticated": active,
                "username": self.username if active else None,
                "failed_attempts": self.failed_attempts,
                "session_active": active,
                "active_sessions": len(self._sessions),
                "session_role": "owner",
            }
