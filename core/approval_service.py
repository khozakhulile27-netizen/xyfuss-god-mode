"""Scoped human approval service for Xyfuss consequential actions."""

import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta, timezone


class ApprovalService:
    """Create, notify, and validate scoped human approval requests."""

    VERSION = "1.0"

    def __init__(
        self,
        notification_service=None,
        audit_log=None,
        file_path="data/approvals.json",
        expiry_minutes=30,
    ):
        self.notification_service = notification_service
        self.audit_log = audit_log
        self.file_path = file_path
        self.expiry_minutes = int(expiry_minutes)
        self.approvals = []
        self.load()

    def _now(self):
        return datetime.now(timezone.utc)

    def _timestamp(self, value=None):
        if value is None:
            value = self._now()
        return value.isoformat()

    def load(self):
        if not os.path.exists(self.file_path):
            self.approvals = []
            return

        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            self.approvals = data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            self.approvals = []

    def save(self):
        folder = os.path.dirname(self.file_path)

        if folder:
            os.makedirs(folder, exist_ok=True)

        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(
                self.approvals,
                file,
                indent=4,
                ensure_ascii=False,
            )

    def _token_hash(self, token):
        return hashlib.sha256(
            str(token).encode("utf-8")
        ).hexdigest()

    def _audit(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(
                event,
                category="approval",
                data=data,
            )

    def create_request(
        self,
        action,
        scope,
        reason="",
        risk="",
        opportunity_id="",
        metadata=None,
    ):
        action = str(action or "").strip()
        scope = str(scope or "").strip()

        if not action:
            raise ValueError("action is required")

        if not scope:
            raise ValueError("scope is required")

        approval_id = "approval_" + secrets.token_hex(12)
        token = secrets.token_urlsafe(32)

        created_at = self._now()
        expires_at = created_at + timedelta(
            minutes=self.expiry_minutes
        )

        record = {
            "approval_id": approval_id,
            "token_hash": self._token_hash(token),
            "action": action,
            "scope": scope,
            "reason": str(reason or "").strip(),
            "risk": str(risk or "").strip(),
            "opportunity_id": str(opportunity_id or "").strip(),
            "status": "awaiting_approval",
            "approved": False,
            "created_at": self._timestamp(created_at),
            "expires_at": self._timestamp(expires_at),
            "responded_at": None,
            "metadata": metadata if isinstance(metadata, dict) else {},
        }

        self.approvals.append(record)
        self.save()

        self._audit(
            "approval_request_created",
            {
                "approval_id": approval_id,
                "action": action,
                "scope": scope,
                "opportunity_id": opportunity_id,
                "expires_at": record["expires_at"],
            },
        )

        response = dict(record)
        response["token"] = token
        return response

    def get(self, approval_id):
        approval_id = str(approval_id or "").strip()

        for approval in self.approvals:
            if approval.get("approval_id") == approval_id:
                return approval

        return None

    def find_active(self, action, opportunity_id=""):
        """Return an active approval matching the exact action and opportunity."""
        action = str(action or "").strip()
        opportunity_id = str(opportunity_id or "").strip()

        for approval in self.approvals:
            if approval.get("status") != "awaiting_approval":
                continue

            if str(approval.get("action", "")).strip() != action:
                continue

            if str(approval.get("opportunity_id", "")).strip() != opportunity_id:
                continue

            if self._is_expired(approval):
                continue

            return approval

        return None

    def find_approved(self, action, opportunity_id=""):
        """Return an approved, unexpired approval matching the exact scope."""
        action = str(action or "").strip()
        opportunity_id = str(opportunity_id or "").strip()

        for approval in self.approvals:
            if approval.get("status") != "approved":
                continue

            if approval.get("approved") is not True:
                continue

            if str(approval.get("action", "")).strip() != action:
                continue

            if (
                opportunity_id
                and str(approval.get("opportunity_id", "")).strip()
                != opportunity_id
            ):
                continue

            if self._is_expired(approval):
                continue

            return approval

        return None

    def _find_by_token(self, token):
        token = str(token or "").strip()

        if not token:
            return None

        token_hash = self._token_hash(token)

        for approval in self.approvals:
            stored_hash = str(
                approval.get("token_hash", "")
            )

            if stored_hash and secrets.compare_digest(
                stored_hash,
                token_hash,
            ):
                return approval

        return None

    def _is_expired(self, approval):
        expires_at = approval.get("expires_at")

        if not expires_at:
            return True

        try:
            expiry = datetime.fromisoformat(expires_at)
        except ValueError:
            return True

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        return self._now() >= expiry

    def respond(self, token, decision):
        approval = self._find_by_token(token)

        if approval is None:
            return {
                "status": "invalid",
                "approved": False,
                "reason": "Approval token is invalid.",
            }

        if approval.get("status") != "awaiting_approval":
            return {
                "status": "already_resolved",
                "approved": approval.get("approved") is True,
                "approval_id": approval.get("approval_id"),
                "reason": "Approval request has already been resolved.",
            }

        if self._is_expired(approval):
            approval["status"] = "expired"
            approval["approved"] = False
            self.save()

            self._audit(
                "approval_expired",
                {
                    "approval_id": approval.get("approval_id"),
                    "action": approval.get("action"),
                    "opportunity_id": approval.get("opportunity_id"),
                },
            )

            return {
                "status": "expired",
                "approved": False,
                "approval_id": approval.get("approval_id"),
                "reason": "Approval request has expired.",
            }

        decision = str(decision or "").strip().lower()

        if decision not in {"accept", "decline"}:
            raise ValueError("decision must be 'accept' or 'decline'")

        approved = decision == "accept"

        approval["status"] = "approved" if approved else "declined"
        approval["approved"] = approved
        approval["responded_at"] = self._timestamp()

        self.save()

        self._audit(
            "approval_decision_recorded",
            {
                "approval_id": approval.get("approval_id"),
                "action": approval.get("action"),
                "scope": approval.get("scope"),
                "opportunity_id": approval.get("opportunity_id"),
                "decision": decision,
            },
        )

        return {
            "status": approval["status"],
            "approved": approved,
            "approval_id": approval.get("approval_id"),
            "action": approval.get("action"),
            "scope": approval.get("scope"),
            "opportunity_id": approval.get("opportunity_id"),
        }

    def validate(
        self,
        approval_id,
        action,
        opportunity_id="",
    ):
        approval = self.get(approval_id)

        if approval is None:
            return {
                "valid": False,
                "reason": "Approval request was not found.",
            }

        if approval.get("status") != "approved":
            return {
                "valid": False,
                "reason": "Approval has not been granted.",
                "approval_id": approval_id,
            }

        if approval.get("approved") is not True:
            return {
                "valid": False,
                "reason": "Approval record is not marked approved.",
                "approval_id": approval_id,
            }

        if self._is_expired(approval):
            approval["status"] = "expired"
            approval["approved"] = False
            self.save()

            self._audit(
                "approved_request_expired",
                {
                    "approval_id": approval_id,
                    "action": approval.get("action"),
                    "opportunity_id": approval.get("opportunity_id"),
                },
            )

            return {
                "valid": False,
                "reason": "Approval has expired.",
                "approval_id": approval_id,
            }

        if str(approval.get("action", "")).strip() != str(
            action or ""
        ).strip():
            return {
                "valid": False,
                "reason": "Approval action does not match.",
                "approval_id": approval_id,
            }

        requested_opportunity = str(opportunity_id or "").strip()
        approved_opportunity = str(
            approval.get("opportunity_id", "")
        ).strip()

        if requested_opportunity != approved_opportunity:
            return {
                "valid": False,
                "reason": "Approval opportunity scope does not match.",
                "approval_id": approval_id,
            }

        return {
            "valid": True,
            "approval_id": approval_id,
            "action": approval.get("action"),
            "scope": approval.get("scope"),
            "opportunity_id": approved_opportunity,
        }

    def consume(self, approval_id, action, opportunity_id=""):
        approval = self.get(approval_id)

        if approval is None:
            return {
                "consumed": False,
                "reason": "Approval request was not found.",
            }

        if approval.get("status") == "consumed":
            return {
                "consumed": False,
                "reason": "Approval has already been consumed.",
                "approval_id": approval_id,
            }

        validation = self.validate(
            approval_id,
            action,
            opportunity_id,
        )

        if not validation.get("valid"):
            return {
                "consumed": False,
                "reason": validation.get("reason"),
                "approval_id": approval_id,
            }

        approval["status"] = "consumed"
        approval["consumed_at"] = self._timestamp()
        approval["approved"] = True
        self.save()

        self._audit(
            "approval_consumed",
            {
                "approval_id": approval_id,
                "action": approval.get("action"),
                "scope": approval.get("scope"),
                "opportunity_id": approval.get("opportunity_id"),
            },
        )

        return {
            "consumed": True,
            "approval_id": approval_id,
            "action": approval.get("action"),
            "scope": approval.get("scope"),
            "opportunity_id": approval.get("opportunity_id"),
        }

    def notify_request(self, approval):
        if not isinstance(approval, dict):
            raise ValueError("approval must be a dictionary")

        if self.notification_service is None:
            return False

        approval_id = approval.get("approval_id", "")
        action = approval.get("action", "")
        scope = approval.get("scope", "")
        reason = approval.get("reason", "")
        risk = approval.get("risk", "")
        opportunity_id = approval.get("opportunity_id", "")
        expires_at = approval.get("expires_at", "")
        token = approval.get("token", "")

        message = (
            "Xyfuss requires human approval.\n\n"
            f"Approval ID: {approval_id}\n"
            f"Opportunity: {opportunity_id}\n"
            f"Action: {action}\n"
            f"Scope: {scope}\n"
            f"Reason: {reason}\n"
            f"Risk: {risk}\n"
            f"Expires: {expires_at}\n\n"
            "Approval token:\n"
            f"{token}\n\n"
            "Decision endpoints will use this token. "
            "The token authorizes only this specific approval request."
        )

        sent = self.notification_service.send_email(
            "Human approval required",
            message,
        )

        self._audit(
            "approval_notification_sent",
            {
                "approval_id": approval_id,
                "notification_sent": bool(sent),
            },
        )

        return bool(sent)
