import hashlib
import hmac
import json
import os
import secrets
import threading
import tempfile
import uuid
from datetime import datetime, timedelta, timezone


class ClientIdentityService:
    """Client identities bound to owner-issued, single-use business invitations."""

    VERSION = 1
    SESSION_HOURS = 12
    INVITATION_HOURS = 72

    def __init__(self, file_path=None, audit_log=None, session_hours=SESSION_HOURS):
        if file_path is None:
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            file_path = os.path.join(root, "data", "client_identities.json")
        self.file_path = file_path
        self.audit_log = audit_log
        self.session_hours = int(session_hours)
        self._lock = threading.RLock()
        self.data = {"version": self.VERSION, "clients": {}, "sessions": {}, "invitations": {}}
        self._load()

    def _load(self):
        if not os.path.exists(self.file_path):
            return
        if os.name == "posix":
            os.chmod(self.file_path, 0o600)
        with open(self.file_path, "r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        required = ("clients", "sessions", "invitations")
        if not isinstance(loaded, dict) or any(not isinstance(loaded.get(key), dict) for key in required):
            raise ValueError("Client identity store has an invalid structure.")
        self.data = loaded

    def _save(self):
        folder = os.path.dirname(self.file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        # Identity records contain password hashes and live session-token hashes.
        # Restrict both the temporary file and final store to the local owner.
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=folder or ".",
            prefix=".client-identities-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = handle.name
            os.chmod(temporary, 0o600)
            json.dump(self.data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.replace(temporary, self.file_path)
            os.chmod(self.file_path, 0o600)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def _audit(self, event, data=None):
        if self.audit_log is not None:
            self.audit_log.record(event, category="client_identity", data=data or {})

    @staticmethod
    def _normalise_email(email):
        if not isinstance(email, str):
            raise ValueError("A valid email address is required.")
        value = email.strip().lower()
        if len(value) > 254 or value.count("@") != 1 or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("A valid email address is required.")
        return value

    @staticmethod
    def _password_hash(password, salt):
        return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1).hex()

    @staticmethod
    def _public_identity(client):
        return {
            "client_id": client["client_id"],
            "tenant_id": client["tenant_id"],
            "customer_id": client["customer_id"],
            "email": client["email"],
            "status": client["status"],
        }

    def create_invitation(self, email, customer_id, tenant_id):
        """Owner-only operation: caller must authorize with operator auth first."""
        email = self._normalise_email(email)
        if not isinstance(customer_id, str) or not customer_id.strip():
            raise ValueError("Customer ID is required.")
        if not isinstance(tenant_id, str) or not tenant_id.strip():
            raise ValueError("Tenant ID is required.")
        with self._lock:
            if any(item["email"] == email for item in self.data["clients"].values()):
                raise ValueError("An account with this email already exists.")
            now = datetime.now(timezone.utc)
            for invitation in self.data["invitations"].values():
                if invitation.get("used"):
                    continue
                if invitation.get("email") != email:
                    continue
                try:
                    expires_at = datetime.fromisoformat(invitation["expires_at"])
                except (KeyError, TypeError, ValueError):
                    # Fail closed: malformed pending invitations reserve the address
                    # until an owner explicitly repairs the identity store.
                    raise ValueError("A pending invitation already exists for this email.")
                if expires_at > now:
                    raise ValueError("A pending invitation already exists for this email.")
            token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            expires = datetime.now(timezone.utc) + timedelta(hours=self.INVITATION_HOURS)
            invitation_id = "INV-" + uuid.uuid4().hex
            self.data["invitations"][token_hash] = {
                "invitation_id": invitation_id,
                "email": email,
                "customer_id": customer_id.strip(),
                "tenant_id": tenant_id.strip(),
                "expires_at": expires.isoformat(),
                "used": False,
            }
            self._save()
            self._audit("client_invitation_created", {
                "invitation_id": invitation_id,
                "tenant_id": tenant_id.strip(),
                "customer_id": customer_id.strip(),
            })
            return {"invitation_token": token, "expires_at": expires.isoformat(), "invitation_id": invitation_id}

    def accept_invitation(self, invitation_token, password):
        if not isinstance(invitation_token, str) or not invitation_token:
            raise ValueError("A valid invitation is required.")
        if not isinstance(password, str) or len(password) < 12:
            raise ValueError("Password must contain at least 12 characters.")
        token_hash = hashlib.sha256(invitation_token.encode("utf-8")).hexdigest()
        with self._lock:
            invitation = self.data["invitations"].get(token_hash)
            if invitation is None or invitation.get("used"):
                raise ValueError("Invitation is invalid or has already been used.")
            if datetime.fromisoformat(invitation["expires_at"]) <= datetime.now(timezone.utc):
                self.data["invitations"].pop(token_hash, None)
                self._save()
                raise ValueError("Invitation has expired.")
            if any(item["email"] == invitation["email"] for item in self.data["clients"].values()):
                raise ValueError("An account with this email already exists.")
            salt = secrets.token_bytes(16)
            client_id = "CLI-" + uuid.uuid4().hex
            client = {
                "client_id": client_id,
                "tenant_id": invitation["tenant_id"],
                "customer_id": invitation["customer_id"],
                "email": invitation["email"],
                "salt": salt.hex(),
                "password_hash": self._password_hash(password, salt),
                "status": "active",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "approved_at": datetime.now(timezone.utc).isoformat(),
            }
            invitation["used"] = True
            self.data["clients"][client_id] = client
            self._save()
            self._audit("client_invitation_accepted", {
                "client_id": client_id,
                "tenant_id": client["tenant_id"],
                "customer_id": client["customer_id"],
            })
            return self._public_identity(client)

    def login(self, email, password):
        email = self._normalise_email(email)
        if not isinstance(password, str) or not password:
            return None
        with self._lock:
            client = next((item for item in self.data["clients"].values() if item["email"] == email), None)
            if client is None:
                return None
            supplied = self._password_hash(password, bytes.fromhex(client["salt"]))
            if not hmac.compare_digest(supplied, client["password_hash"]):
                self._audit("client_login_failed", {"client_id": client["client_id"]})
                return None
            if client["status"] != "active":
                return None
            token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            expires = datetime.now(timezone.utc) + timedelta(hours=self.session_hours)
            self.data["sessions"][token_hash] = {
                "client_id": client["client_id"],
                "tenant_id": client["tenant_id"],
                "expires_at": expires.isoformat(),
            }
            self._save()
            self._audit("client_login_success", {"client_id": client["client_id"]})
            return {"session_token": token, "expires_at": expires.isoformat(), "identity": self._public_identity(client)}

    def authenticate_session(self, token):
        if not isinstance(token, str) or not token:
            return None
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with self._lock:
            session = self.data["sessions"].get(token_hash)
            if session is None:
                return None
            try:
                expires = datetime.fromisoformat(session["expires_at"])
            except (KeyError, TypeError, ValueError):
                self.data["sessions"].pop(token_hash, None)
                self._save()
                return None
            if expires <= datetime.now(timezone.utc):
                self.data["sessions"].pop(token_hash, None)
                self._save()
                return None
            client = self.data["clients"].get(session["client_id"])
            if client is None or client["status"] != "active" or client["tenant_id"] != session["tenant_id"]:
                self.data["sessions"].pop(token_hash, None)
                self._save()
                return None
            return self._public_identity(client)

    def logout(self, token):
        if not isinstance(token, str) or not token:
            return False
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with self._lock:
            removed = self.data["sessions"].pop(token_hash, None) is not None
            if removed:
                self._save()
            return removed
