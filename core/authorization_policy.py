"""Deny-by-default authorization policy for XYFUSS dashboard boundaries.

Principals passed to this service must be constructed by trusted server-side
authentication/session adapters. Never build a principal from browser-supplied
role, owner_id, tenant_id, or permission fields.
"""

from datetime import datetime, timezone


class AuthorizationError(PermissionError):
    """Raised when a requested operation is not authorized."""


class AuthorizationPolicy:
    ROLES = {"public", "owner", "client", "tenant_admin", "share_link", "system_agent"}
    OWNER_ONLY_RESOURCES = {
        "owner_dashboard", "my_development", "owner_participation",
        "owner_participation_requirements", "owner_submission",
        "owner_private_file", "owner_credentials",
    }
    PUBLIC_OPPORTUNITY_ACTIONS = {"read_public"}
    SHARE_VIEW_ACTIONS = {"read_shared_view"}

    def __init__(self, audit_log=None):
        self.audit_log = audit_log

    def _audit(self, principal, resource, action, allowed, reason):
        if self.audit_log is None:
            return
        self.audit_log.record(
            "authorization_allowed" if allowed else "authorization_denied",
            category="authorization",
            data={
                "principal_id": principal.get("principal_id", "anonymous"),
                "role": principal.get("role", "public"),
                "resource_type": resource.get("resource_type", "unknown"),
                "resource_id": resource.get("resource_id"),
                "action": action,
                "reason": reason,
            },
        )

    @staticmethod
    def _valid_expiry(value):
        if not isinstance(value, str):
            return False
        try:
            expiry = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return False
        if expiry.tzinfo is None:
            return False
        return expiry > datetime.now(timezone.utc)

    def authorize(self, principal, action, resource, *, share_grant=None):
        """Authorize using a trusted principal and server-resolved share grant.

        The share_grant must be loaded by a server-side repository after the
        presented token has been hashed and looked up. Never pass browser
        supplied permission claims into this parameter.
        """
        if not isinstance(principal, dict) or not isinstance(resource, dict):
            return False
        role = principal.get("role")
        resource_type = resource.get("resource_type")
        resource_id = resource.get("resource_id")
        allowed = False
        reason = "default_deny"

        if role not in self.ROLES or not isinstance(action, str):
            self._audit(principal, resource, action, False, reason)
            return False

        if resource_type in self.OWNER_ONLY_RESOURCES:
            allowed = (
                role == "owner"
                and principal.get("authenticated") is True
                and principal.get("owner_authenticated") is True
                and bool(principal.get("principal_id"))
                and action in {"read", "create", "update", "delete", "manage", "approve"}
            )
            reason = "verified_owner" if allowed else "owner_authentication_required"

        elif resource_type == "funding_challenges_shared":
            if (
                role == "owner"
                and principal.get("authenticated") is True
                and principal.get("owner_authenticated") is True
            ):
                allowed = action in {"read", "create", "update", "delete", "manage", "approve"}
                reason = "owner_workspace_access"
            elif role == "share_link" and action in self.SHARE_VIEW_ACTIONS:
                grant_ok = (
                    isinstance(share_grant, dict)
                    and share_grant.get("verified") is True
                    and share_grant.get("revoked") is False
                    and self._valid_expiry(share_grant.get("expires_at"))
                    and share_grant.get("permission") == "view"
                    and isinstance(resource_id, str)
                    and share_grant.get("participation_id") == resource_id
                    and principal.get("share_id") == share_grant.get("share_id")
                )
                allowed = grant_ok
                reason = "valid_scoped_share" if allowed else "link_needed_or_share_invalid"
            else:
                reason = "link_needed_or_owner_authentication_required"

        elif resource_type == "public_opportunity":
            allowed = action in self.PUBLIC_OPPORTUNITY_ACTIONS and role in {
                "public", "client", "tenant_admin", "owner"
            }
            reason = "public_opportunity_read" if allowed else "public_read_only"

        elif resource_type in {"client_task", "client_file", "client_result", "client_opportunity"}:
            allowed = (
                role in {"client", "tenant_admin"}
                and principal.get("authenticated") is True
                and bool(principal.get("tenant_id"))
                and principal.get("tenant_id") == resource.get("tenant_id")
                and (
                    role == "tenant_admin"
                    or principal.get("principal_id") == resource.get("requester_id")
                    or principal.get("principal_id") == resource.get("client_id")
                )
                and action in {"read", "create", "update", "cancel", "download"}
            )
            reason = "tenant_resource_match" if allowed else "client_tenant_or_resource_mismatch"

        elif resource_type == "participation_collaboration":
            allowed = (
                role == "client"
                and principal.get("authenticated") is True
                and resource.get("collaborator_id") == principal.get("principal_id")
                and action in {"read", "contribute"}
                and resource.get("participation_scope_granted") is True
            )
            reason = "explicit_collaborator_scope" if allowed else "collaborator_invitation_required"

        elif resource_type == "system_capability":
            allowed = (
                role == "system_agent"
                and principal.get("authenticated") is True
                and action in {"read", "execute"}
                and resource.get("capability_id") in principal.get("allowed_capabilities", [])
            )
            reason = "least_privilege_capability" if allowed else "agent_capability_not_granted"

        self._audit(principal, resource, action, allowed, reason)
        return allowed

    def require(self, principal, action, resource, *, share_grant=None):
        if not self.authorize(principal, action, resource, share_grant=share_grant):
            raise AuthorizationError("Access denied.")
        return True
