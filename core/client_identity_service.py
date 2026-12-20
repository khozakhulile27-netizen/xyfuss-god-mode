import hashlib
import hmac
import json
import os
import secrets
import threading
import uuid
from datetime import datetime, timedelta, timezone


class ClientIdentityService:
    """Separate, owner-approved identity boundary for business clients.

    Registration is deliberately pending until an authenticated owner workflow
    approves the account. This service does not reuse operator credentials.
    Session tokens are returned once and only their hashes are persisted.
    """

    VERSION = 1
    SESSION_HOURS = 12

    def __init__(self, file_path=None, audit_log=None, session_hours=SESSION_HOURS):
        if file_path is None:
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            file_path = os.path.join(root, "data", "client_identities.json")
        self.file_path = file_path
        self.audit_log = audit_log
        self.session_hours = int(session_hours)
        self._lock = threading.RLock()
        self.data = {"version": self.VERSION, "clients": {}, "sessions": {}}
        self._load()

    def _load(self):
        if not os.path.exists(self.file_path):
            return
        with open(self.file_path, "r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if not isinstance(loaded, dict) or not isinstance(loaded.get("clients"), dict) or not isinstance(loaded.get("sessions"), dict):
            raise ValueError("Client identity store has an invalid structure.")
        self.data = loaded

    def _save(self):
        folder = os.path.dirname(self.file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        temporary = self.file_path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, self.file_path)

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

    def register_client(self, email, password, customer_id, tenant_id):
        email = self._normalise_email(email)
        if not isinstance(password, str) or len(password) < 12:
            raise ValueError("Password must contain at least 12 characters.")
        if not isinstance(customer_id, str) or not customer_id.strip():
            raise ValueError("Customer ID is required.")
        if not isinstance(tenant_id, str) or not tenant_id.strip():
            raise ValueError("Tenant ID is required.")
        with self._lock:
            if any(item["email"] == email for item in self.data["clients"].values()):
                raise ValueError("An account with this email already exists.")
            salt = secrets.token_bytes(16)
            client_id = "CLI-" + uuid.uuid4().hex
            client = {
                "client_id": client_id,
                "tenant_id": tenant_id.strip(),
                "customer_id": customer_id.strip(),
                "email": email,
                "salt": salt.hex(),
                "password_hash": self._password_hash(password, salt),
                "status": "pending_owner_approval",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "approved_at": None,
            }
            self.data["clients"][client_id] = client
            self._save()
            self._audit("client_registration_pending", {
                "client_id": client_id,
                "tenant_id": client["tenant_id"],
                "customer_id": client["customer_id"],
            })
            return self._public_identity(client)

    def approve_client(self, client_id):
        """Approve only from a separately authenticated owner-only route."""
        with self._lock:
            client = self.data["clients"].get(str(client_id))
            if client is None:
                raise KeyError("Client account was not found.")
            if client["status"] != "pending_owner_approval":
                raise ValueError("Only pending client accounts can be approved.")
            client["status"] = "active"
            client["approved_at"] = datetime.now(timezone.utc).isoformat()
            self._save()
            self._audit("client_account_approved", {
                "client_id": client["client_id"],
                "tenant_id": client["tenant_id"],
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
            salt = bytes.fromhex(client["salt"])
            supplied = self._password_hash(password, salt)
            if not hmac.compare_digest(supplied, client["password_hash"]):
                self._audit("client_login_failed", {"client_id": client["client_id"]})
                return None
            if client["status"] != "active":
                self._audit("client_login_blocked", {
                    "client_id": client["client_id"],
                    "status": client["status"],
                })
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
