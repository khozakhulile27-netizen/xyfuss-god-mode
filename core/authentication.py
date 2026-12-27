import hashlib
import hmac
import json
import os
import secrets
import tempfile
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
        return self.authenticate_session(self.session_id)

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
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        if self.is_configured():
            raise RuntimeError(
                "Authentication is already configured."
            )

        salt = secrets.token_bytes(16)
        password_hash = self._hash_password(
            password,
            salt,
        )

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

        self._audit(
            "authentication_identity_created",
            {
                "username": username,
            },
        )

        return True

    # -------------------------------------------------
    # LOCAL PASSWORD RECOVERY
    # -------------------------------------------------

    def reset_password(self, new_password):
        """Reset the local operator password during controlled recovery."""
        if not self.is_configured():
            raise RuntimeError(
                "Authentication is not configured."
            )

        if not new_password:
            raise ValueError("Password is required.")

        if len(new_password) < 8:
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        salt = secrets.token_bytes(16)
        password_hash = self._hash_password(
            new_password,
            salt,
        )

        self.data["salt"] = salt.hex()
        self.data["password_hash"] = password_hash.hex()
        self.data["updated"] = datetime.now().isoformat()
        self.data["failed_attempts"] = 0

        self.failed_attempts = 0
        self.authenticated = False
        self.session_id = None
        self.username = None

        self.save()

        self._audit(
            "authentication_password_reset",
            {
                "username": self.data.get("username"),
                "method": "local_operator_recovery",
            },
        )

        return True

    # -------------------------------------------------
    # LOGIN
    # -------------------------------------------------

    def login(self, username, password):
        username = str(username).strip()

        if not self.is_configured():
            raise RuntimeError(
                "Authentication is not configured."
            )

        if self.failed_attempts >= self.max_attempts:
            self._audit(
                "authentication_locked",
                {
                    "username": username,
                    "failed_attempts": self.failed_attempts,
                },
            )
            return False

        stored_username = self.data.get("username")

        if not hmac.compare_digest(
            username,
            str(stored_username),
        ):
            self.failed_attempts += 1
            self.data["failed_attempts"] = self.failed_attempts
            self.save()

            self._audit(
                "authentication_failed",
                {
                    "reason": "invalid_username",
                },
            )

            return False

        try:
            salt = bytes.fromhex(
                self.data["salt"]
            )
            expected_hash = bytes.fromhex(
                self.data["password_hash"]
            )
        except (KeyError, ValueError):
            self._audit(
                "authentication_failed",
                {
                    "reason": "invalid_credential_store",
                },
            )
            return False

        supplied_hash = self._hash_password(
            password,
            salt,
        )

        if not hmac.compare_digest(
            supplied_hash,
            expected_hash,
        ):
            self.failed_attempts += 1
            self.data["failed_attempts"] = self.failed_attempts
            self.save()

            self._audit(
                "authentication_failed",
                {
                    "reason": "invalid_password",
                },
            )

            return False

        self.failed_attempts = 0
        self.data["failed_attempts"] = 0
        self.save()

        self.authenticated = True
        self.username = stored_username
        self.session_id = secrets.token_urlsafe(32)
        self.session_expires_at = time.monotonic() + self.SESSION_TTL_SECONDS

        self._audit(
            "authentication_success",
            {},
        )

        return True

    # -------------------------------------------------
    # LOGOUT
    # -------------------------------------------------

    def logout(self):

        self.authenticated = False
        self.session_id = None
        self.session_expires_at = None
        self.username = None

        self._audit(
            "authentication_logout",
            {},
        )

    # -------------------------------------------------
    # SESSION
    # -------------------------------------------------

    def authenticate_session(self, session_id):
        """Validate an existing in-memory authentication session."""

        if not self.authenticated:
            return False

        if not isinstance(session_id, str) or not session_id:
            return False

        if self.session_id is None or self.session_expires_at is None:
            return False

        if time.monotonic() >= self.session_expires_at:
            self.logout()
            return False

        return hmac.compare_digest(
            session_id,
            self.session_id,
        )

    def session_identity(self, session_id):
        """Return the server-authenticated owner identity for a valid session."""
        if not self.authenticate_session(session_id):
            return None
        username = self.username
        if not isinstance(username, str) or not username:
            return None
        return {"username": username, "role": "owner"}

    def require_authentication(self):
        if not self.authenticate_session(self.session_id):
            raise PermissionError("Authentication required.")

        return True

    def status(self):
        active = self.is_authenticated()
        return {
            "configured": self.is_configured(),
            "authenticated": active,
            "username": self.username if active else None,
            "failed_attempts": self.failed_attempts,
            "session_active": active,
        }
