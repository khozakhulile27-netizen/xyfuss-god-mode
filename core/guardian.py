from core.ownership import Ownership
from core.audit_log import AuditLog
from core.integrity import IntegrityChecker


class Guardian:

    def __init__(
        self,
        audit_log=None,
        integrity=None,
        ownership=None,
        authentication=None
    ):

        self.ownership = (
            ownership
            if ownership is not None
            else Ownership()
        )

        self.audit = (
            audit_log
            if audit_log is not None
            else AuditLog()
        )

        self.integrity = (
            integrity
            if integrity is not None
            else IntegrityChecker()
        )

        self.authentication = authentication

    def status(self):

        print(
            "\n===== XYFUSS GUARDIAN STATUS ====="
        )

        print(
            "✓ Ownership System Active"
        )

        print(
            "✓ Audit Log Active"
        )

        print(
            "✓ Integrity Checker Active"
        )

    def authorize(self, capability=None, action=None):
        """
        Authorize an operation through the Guardian security boundary.

        Authentication establishes the operator session.
        Guardian authorization decides whether that session may proceed.
        """

        capability = str(capability or "").strip()
        action = str(action or "").strip()

        # Fail closed if authentication was not wired.
        if self.authentication is None:
            self.audit.record(
                "guardian_authorization_denied",
                category="security",
                data={
                    "reason": "authentication_service_not_configured",
                    "capability": capability,
                    "action": action,
                },
            )

            return {
                "authorized": False,
                "status": "SECURITY_NOT_CONFIGURED",
                "capability": capability,
                "action": action,
                "reason": "Authentication service is not configured.",
            }

        # Require an active authenticated session.
        if not self.authentication.is_authenticated():
            self.audit.record(
                "guardian_authorization_denied",
                category="security",
                data={
                    "reason": "authentication_required",
                    "capability": capability,
                    "action": action,
                },
            )

            return {
                "authorized": False,
                "status": "AUTHENTICATION_REQUIRED",
                "capability": capability,
                "action": action,
                "reason": "Authentication is required.",
            }

        # Current authenticated operator is authorized.
        username = self.authentication.username

        self.audit.record(
            "guardian_authorization_granted",
            category="security",
            data={
                "username": username,
                "capability": capability,
                "action": action,
            },
        )

        return {
            "authorized": True,
            "status": "AUTHORIZED",
            "username": username,
            "capability": capability,
            "action": action,
        }

    def identity(self):

        self.ownership.show_identity()

    def history(self):

        self.audit.show_logs()

    def protect_file(self, file):

        result = self.integrity.track_file(
            file
        )

        self.audit.record(
            f"Protected file: {file}",
            "security",
            {
                "file": file,
                "success": result
            }
        )

        return result

    def check_file(self, file):

        result = self.integrity.check_file(
            file
        )

        self.audit.record(
            f"Checked file: {file}",
            "security",
            {
                "file": file,
                "passed": result
            }
        )

        return result
