import unittest

from core.central_agent_mode import (
    CentralAgentModeController,
    CentralAgentModeError,
)


class FakeAuditLog:
    def __init__(self):
        self.records = []

    def record(self, event, category="system", data=None):
        self.records.append({
            "event": event, "category": category, "data": data
        })


class TestCentralAgentModeController(unittest.TestCase):
    def setUp(self):
        self.audit = FakeAuditLog()
        self.controller = CentralAgentModeController(audit_log=self.audit)

    def test_one_agent_exposes_two_distinct_modes(self):
        status = self.controller.status()
        self.assertEqual(status["agent_identity"], "central_xyfuss_agent")
        self.assertTrue(status["shared_intelligence"])
        self.assertFalse(status["permissions_shared"])
        modes = {item["mode"]: item for item in status["operating_modes"]}
        self.assertEqual(set(modes), {"client_assistance", "owner_development"})
        self.assertEqual(modes["client_assistance"]["authentication"], "no_owner_password")
        self.assertFalse(modes["client_assistance"]["owner_controls_access"])

    def test_public_client_can_submit_help_without_owner_login(self):
        decision = self.controller.authorize(
            "client_assistance", "submit_help_request"
        )
        self.assertTrue(decision["allowed"])

    def test_public_client_cannot_access_owner_operations(self):
        decision = self.controller.authorize(
            "client_assistance", "apply_approved_change"
        )
        self.assertFalse(decision["allowed"])
        with self.assertRaises(CentralAgentModeError):
            self.controller.require(
                "client_assistance", "view_owner_dashboard"
            )

    def test_owner_operations_require_authenticated_owner(self):
        denied = self.controller.authorize(
            "owner_development", "inspect_repository"
        )
        self.assertFalse(denied["allowed"])
        allowed = self.controller.authorize(
            "owner_development", "inspect_repository",
            owner_authenticated=True,
        )
        self.assertTrue(allowed["allowed"])

    def test_unknown_modes_and_operations_fail_closed(self):
        self.assertFalse(
            self.controller.authorize("public", "submit_help_request")["allowed"]
        )
        self.assertFalse(
            self.controller.authorize(
                "client_assistance", "delete_everything"
            )["allowed"]
        )

    def test_decisions_are_audited_without_secrets(self):
        self.controller.authorize(
            "owner_development", "view_owner_dashboard",
            owner_authenticated=True,
        )
        self.assertEqual(len(self.audit.records), 1)
        self.assertEqual(
            self.audit.records[0]["category"], "central_agent_mode"
        )
        self.assertNotIn("password", str(self.audit.records[0]).lower())


if __name__ == "__main__":
    unittest.main()
