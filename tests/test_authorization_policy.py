import unittest
from datetime import datetime, timedelta, timezone

from core.authorization_policy import AuthorizationPolicy, AuthorizationError


class FakeAudit:
    def __init__(self):
        self.events = []

    def record(self, event, category="system", data=None):
        self.events.append((event, category, data or {}))


class TestAuthorizationPolicy(unittest.TestCase):
    def setUp(self):
        self.audit = FakeAudit()
        self.policy = AuthorizationPolicy(self.audit)
        self.owner = {
            "role": "owner", "principal_id": "OWNER-1",
            "authenticated": True, "owner_authenticated": True,
        }
        self.client_a = {
            "role": "client", "principal_id": "CLIENT-A",
            "tenant_id": "TENANT-A", "authenticated": True,
        }
        self.resource = {"resource_type": "owner_participation", "resource_id": "PART-1"}

    def share_grant(self, **overrides):
        grant = {
            "verified": True, "revoked": False, "permission": "view",
            "share_id": "SHARE-1", "participation_id": "PART-1",
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        }
        grant.update(overrides)
        return grant

    def test_owner_development_requires_verified_owner_session(self):
        resource = {"resource_type": "my_development", "resource_id": "DEV"}
        self.assertTrue(self.policy.authorize(self.owner, "read", resource))
        self.assertFalse(self.policy.authorize(
            {"role": "client", "principal_id": "CLIENT-A", "authenticated": True},
            "read", resource,
        ))
        self.assertFalse(self.policy.authorize(
            {"role": "owner", "principal_id": "OWNER-1", "authenticated": True},
            "read", resource,
        ))

    def test_shared_participation_link_is_read_only_and_scoped(self):
        principal = {"role": "share_link", "principal_id": "LINK", "share_id": "SHARE-1"}
        shared = {"resource_type": "funding_challenges_shared", "resource_id": "PART-1"}
        self.assertTrue(self.policy.authorize(self.owner, "read", shared))
        self.assertTrue(self.policy.authorize(
            principal, "read_shared_view", shared, share_grant=self.share_grant()
        ))
        self.assertFalse(self.policy.authorize(
            principal, "read", shared, share_grant=self.share_grant()
        ))

    def test_share_link_requires_valid_unrevoked_unexpired_matching_grant(self):
        principal = {"role": "share_link", "principal_id": "LINK", "share_id": "SHARE-1"}
        shared = {"resource_type": "funding_challenges_shared", "resource_id": "PART-1"}
        invalid_grants = (
            None,
            self.share_grant(revoked=True),
            self.share_grant(expires_at="2000-01-01T00:00:00+00:00"),
            self.share_grant(participation_id="PART-OTHER"),
            self.share_grant(permission="edit"),
            self.share_grant(share_id="SHARE-OTHER"),
            self.share_grant(verified=False),
        )
        for grant in invalid_grants:
            self.assertFalse(self.policy.authorize(
                principal, "read_shared_view", shared, share_grant=grant
            ))

    def test_client_cannot_access_owner_participation_or_development(self):
        self.assertFalse(self.policy.authorize(self.client_a, "read", self.resource))
        self.assertFalse(self.policy.authorize(
            self.client_a, "read",
            {"resource_type": "my_development", "resource_id": "DEV"},
        ))

    def test_client_task_access_is_tenant_and_requester_scoped(self):
        task = {
            "resource_type": "client_task", "resource_id": "TASK-1",
            "tenant_id": "TENANT-A", "requester_id": "CLIENT-A",
        }
        self.assertTrue(self.policy.authorize(self.client_a, "read", task))
        self.assertFalse(self.policy.authorize(
            self.client_a, "read", dict(task, tenant_id="TENANT-B")
        ))
        self.assertFalse(self.policy.authorize(
            dict(self.client_a, principal_id="CLIENT-B"), "read", task
        ))

    def test_tenant_admin_stays_inside_own_tenant(self):
        admin = dict(self.client_a, role="tenant_admin", principal_id="ADMIN-A")
        task = {
            "resource_type": "client_task", "resource_id": "TASK-1",
            "tenant_id": "TENANT-A", "requester_id": "CLIENT-A",
        }
        self.assertTrue(self.policy.authorize(admin, "read", task))
        self.assertFalse(self.policy.authorize(
            admin, "read", dict(task, tenant_id="TENANT-B")
        ))

    def test_public_can_read_published_opportunity_only(self):
        public = {"role": "public", "principal_id": "anonymous"}
        self.assertTrue(self.policy.authorize(
            public, "read_public",
            {"resource_type": "public_opportunity", "resource_id": "OPP-1"},
        ))
        self.assertFalse(self.policy.authorize(
            public, "update",
            {"resource_type": "public_opportunity", "resource_id": "OPP-1"},
        ))

    def test_system_agent_requires_explicit_capability_allowlist(self):
        agent = {
            "role": "system_agent", "principal_id": "AGENT-1",
            "authenticated": True, "allowed_capabilities": ["requirements.read"],
        }
        resource = {
            "resource_type": "system_capability", "resource_id": "CAP-1",
            "capability_id": "requirements.read",
        }
        self.assertTrue(self.policy.authorize(agent, "execute", resource))
        self.assertFalse(self.policy.authorize(
            agent, "execute", dict(resource, capability_id="owner.secrets")
        ))

    def test_require_raises_and_denials_are_audited(self):
        with self.assertRaises(AuthorizationError):
            self.policy.require(self.client_a, "read", self.resource)
        self.assertTrue(any(event[0] == "authorization_denied" for event in self.audit.events))


if __name__ == "__main__":
    unittest.main()
