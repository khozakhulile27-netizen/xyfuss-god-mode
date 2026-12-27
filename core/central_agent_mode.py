"""Explicit operating-mode policy for the single central Xyfuss agent.

This service separates client assistance from owner development. It is a
policy/dispatch boundary, not a substitute for HTTP authentication: callers
must establish owner identity before setting owner_authenticated=True.
"""


class CentralAgentModeError(PermissionError):
    """Raised when an operation is outside the selected operating mode."""


class CentralAgentModeController:
    """Expose one central agent through two deliberately separate modes."""

    CLIENT_MODE = "client_assistance"
    OWNER_MODE = "owner_development"

    CLIENT_OPERATIONS = frozenset({
        "submit_help_request",
        "qualify_public_opportunities",
        "discover_public_services",
    })
    OWNER_OPERATIONS = frozenset({
        "inspect_repository",
        "prepare_change_proposal",
        "review_change_proposal",
        "approve_change_proposal",
        "apply_approved_change",
        "manage_system",
        "view_owner_dashboard",
    })

    def __init__(self, central_intelligence=None, audit_log=None):
        self.central_intelligence = central_intelligence
        self.audit_log = audit_log

    def _audit(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(
                event, category="central_agent_mode", data=data
            )

    @classmethod
    def describe_modes(cls):
        return {
            "agent_identity": "central_xyfuss_agent",
            "operating_modes": [
                {
                    "mode": cls.CLIENT_MODE,
                    "authentication": "no_owner_password",
                    "purpose": "Help clients and receive their own work requests.",
                    "owner_controls_access": False,
                    "allowed_operations": sorted(cls.CLIENT_OPERATIONS),
                    "owner_controls_accessible": False,
                },
                {
                    "mode": cls.OWNER_MODE,
                    "authentication": "owner_session_required",
                    "purpose": "Continue developing Xyfuss and manage protected operations.",
                    "allowed_operations": sorted(cls.OWNER_OPERATIONS),
                    "client_password_required": False,
                    "client_data_scope": "owner_only",
                },
            ],
            "shared_intelligence": True,
            "permissions_shared": False,
        }

    def authorize(self, mode, operation, owner_authenticated=False):
        """Return a decision record; fail closed for unknown modes/operations."""
        if not isinstance(mode, str) or not isinstance(operation, str):
            raise CentralAgentModeError("Mode and operation must be text.")
        mode = mode.strip().lower()
        operation = operation.strip().lower()

        if mode == self.CLIENT_MODE:
            allowed = operation in self.CLIENT_OPERATIONS
            reason = (
                "client_operation_allowed"
                if allowed else "client_mode_cannot_access_owner_or_unknown_operation"
            )
        elif mode == self.OWNER_MODE:
            allowed = (
                owner_authenticated is True
                and operation in self.OWNER_OPERATIONS
            )
            reason = (
                "owner_operation_allowed" if allowed
                else "owner_session_required_or_operation_not_allowed"
            )
        else:
            allowed = False
            reason = "unknown_mode"

        decision = {
            "allowed": allowed,
            "mode": mode,
            "operation": operation,
            "reason": reason,
            "owner_authenticated": owner_authenticated is True,
        }
        self._audit(
            "central_agent_mode_authorization",
            {key: value for key, value in decision.items()
             if key != "owner_authenticated"} | {
                 "owner_authenticated": owner_authenticated is True
             },
        )
        return decision

    def require(self, mode, operation, owner_authenticated=False):
        decision = self.authorize(
            mode, operation, owner_authenticated=owner_authenticated
        )
        if not decision["allowed"]:
            raise CentralAgentModeError(decision["reason"])
        return decision

    def status(self):
        return self.describe_modes()
