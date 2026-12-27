"""Role policy for the three-tier XYFUSS dashboard.

Public users can use public services and the challenge entry point.
Developers can inspect and prepare work, but cannot approve or apply it.
The owner retains final authority over protected operations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet


PUBLIC = "public"
DEVELOPER = "developer"
OWNER = "owner"


@dataclass(frozen=True)
class DashboardRole:
    name: str
    permissions: FrozenSet[str]


ROLE_PERMISSIONS = {
    PUBLIC: DashboardRole(
        PUBLIC,
        frozenset({
            "dashboard.public.view",
            "challenge.public.open",
            "challenge.public.submit_request",
            "catalogue.public.search",
        }),
    ),
    DEVELOPER: DashboardRole(
        DEVELOPER,
        frozenset({
            "dashboard.public.view",
            "challenge.public.open",
            "challenge.public.submit_request",
            "catalogue.public.search",
            "dashboard.developer.view",
            "repository.inspect",
            "tests.run",
            "change_proposal.prepare",
            "evidence.review",
        }),
    ),
    OWNER: DashboardRole(
        OWNER,
        frozenset({
            "dashboard.public.view",
            "challenge.public.open",
            "challenge.public.submit_request",
            "catalogue.public.search",
            "dashboard.developer.view",
            "repository.inspect",
            "tests.run",
            "change_proposal.prepare",
            "evidence.review",
            "dashboard.owner.view",
            "change_proposal.approve",
            "change_proposal.apply",
            "challenge.join.approve",
            "challenge.submit.approve",
            "access.manage",
            "system.configure",
            "deployment.approve",
            "external_action.approve",
        }),
    ),
}


class DashboardAccessDenied(PermissionError):
    """Raised when a dashboard role lacks a requested permission."""


class DashboardAccessPolicy:
    """Small, deterministic policy boundary shared by dashboard routes."""

    def role(self, role_name: str) -> DashboardRole:
        role = ROLE_PERMISSIONS.get(str(role_name or "").strip().lower())
        if role is None:
            raise DashboardAccessDenied("Unknown dashboard role.")
        return role

    def allows(self, role_name: str, permission: str) -> bool:
        try:
            return permission in self.role(role_name).permissions
        except DashboardAccessDenied:
            return False

    def require(self, role_name: str, permission: str) -> None:
        if not self.allows(role_name, permission):
            raise DashboardAccessDenied(
                f"Role '{role_name}' is not authorised for '{permission}'."
            )

    def public_permissions(self) -> tuple[str, ...]:
        return tuple(sorted(ROLE_PERMISSIONS[PUBLIC].permissions))
