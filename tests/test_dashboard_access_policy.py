import unittest

from core.dashboard_access_policy import (
    DEVELOPER,
    OWNER,
    PUBLIC,
    DashboardAccessDenied,
    DashboardAccessPolicy,
)


class DashboardAccessPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = DashboardAccessPolicy()

    def test_public_can_open_challenge_but_not_private_dashboards(self):
        self.assertTrue(self.policy.allows(PUBLIC, "challenge.public.open"))
        self.assertTrue(self.policy.allows(PUBLIC, "catalogue.public.search"))
        self.assertFalse(self.policy.allows(PUBLIC, "dashboard.developer.view"))
        self.assertFalse(self.policy.allows(PUBLIC, "dashboard.owner.view"))

    def test_developer_can_inspect_and_prepare_but_not_approve_or_apply(self):
        self.assertTrue(self.policy.allows(DEVELOPER, "dashboard.developer.view"))
        self.assertTrue(self.policy.allows(DEVELOPER, "repository.inspect"))
        self.assertTrue(self.policy.allows(DEVELOPER, "tests.run"))
        self.assertTrue(self.policy.allows(DEVELOPER, "change_proposal.prepare"))
        self.assertFalse(self.policy.allows(DEVELOPER, "change_proposal.approve"))
        self.assertFalse(self.policy.allows(DEVELOPER, "change_proposal.apply"))
        self.assertFalse(self.policy.allows(DEVELOPER, "dashboard.owner.view"))

    def test_owner_can_access_all_three_levels_and_approve_changes(self):
        self.assertTrue(self.policy.allows(OWNER, "dashboard.public.view"))
        self.assertTrue(self.policy.allows(OWNER, "dashboard.developer.view"))
        self.assertTrue(self.policy.allows(OWNER, "dashboard.owner.view"))
        self.assertTrue(self.policy.allows(OWNER, "change_proposal.approve"))
        self.assertTrue(self.policy.allows(OWNER, "change_proposal.apply"))
        self.assertTrue(self.policy.allows(OWNER, "access.manage"))

    def test_unknown_role_fails_closed(self):
        self.assertFalse(self.policy.allows("visitor-admin", "dashboard.owner.view"))
        with self.assertRaises(DashboardAccessDenied):
            self.policy.require("visitor-admin", "dashboard.owner.view")

    def test_developer_cannot_gain_owner_permission_by_requesting_it(self):
        with self.assertRaises(DashboardAccessDenied):
            self.policy.require(DEVELOPER, "external_action.approve")


if __name__ == "__main__":
    unittest.main()
