import json
import tempfile
import unittest
from pathlib import Path

from core.client_identity_service import ClientIdentityService


class FakeAudit:
    def __init__(self):
        self.events = []

    def record(self, event, category="system", data=None):
        self.events.append((event, category, data or {}))


class TestClientIdentityService(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "clients.json"
        self.audit = FakeAudit()
        self.service = ClientIdentityService(str(self.path), self.audit)

    def tearDown(self):
        self.temp.cleanup()

    def test_registration_is_pending_and_cannot_login(self):
        identity = self.service.register_client(
            "owner@business.co.za", "a-very-long-client-password",
            "CUS-1", "TENANT-1",
        )
        self.assertEqual(identity["status"], "pending_owner_approval")
        self.assertIsNone(self.service.login("owner@business.co.za", "a-very-long-client-password"))

    def test_approval_allows_login_and_tenant_identity(self):
        identity = self.service.register_client(
            "owner@business.co.za", "a-very-long-client-password",
            "CUS-1", "TENANT-1",
        )
        self.service.approve_client(identity["client_id"])
        login = self.service.login("owner@business.co.za", "a-very-long-client-password")
        self.assertIsNotNone(login)
        self.assertEqual(login["identity"]["tenant_id"], "TENANT-1")
        self.assertEqual(self.service.authenticate_session(login["session_token"]), login["identity"])

    def test_session_token_is_not_persisted_in_plaintext(self):
        identity = self.service.register_client(
            "owner@business.co.za", "a-very-long-client-password",
            "CUS-1", "TENANT-1",
        )
        self.service.approve_client(identity["client_id"])
        login = self.service.login("owner@business.co.za", "a-very-long-client-password")
        stored = self.path.read_text(encoding="utf-8")
        self.assertNotIn(login["session_token"], stored)
        self.assertNotIn("a-very-long-client-password", stored)
        self.assertNotIn("password", json.loads(stored)["clients"][identity["client_id"]])

    def test_logout_invalidates_session(self):
        identity = self.service.register_client(
            "owner@business.co.za", "a-very-long-client-password",
            "CUS-1", "TENANT-1",
        )
        self.service.approve_client(identity["client_id"])
        login = self.service.login("owner@business.co.za", "a-very-long-client-password")
        self.assertTrue(self.service.logout(login["session_token"]))
        self.assertIsNone(self.service.authenticate_session(login["session_token"]))

    def test_duplicate_email_and_short_password_are_rejected(self):
        with self.assertRaises(ValueError):
            self.service.register_client("not-an-email", "a-very-long-client-password", "CUS-1", "TENANT-1")
        with self.assertRaises(ValueError):
            self.service.register_client("owner@business.co.za", "short", "CUS-1", "TENANT-1")
        self.service.register_client("owner@business.co.za", "a-very-long-client-password", "CUS-1", "TENANT-1")
        with self.assertRaises(ValueError):
            self.service.register_client("OWNER@BUSINESS.CO.ZA", "another-long-password", "CUS-2", "TENANT-2")

    def test_non_pending_account_cannot_be_approved_twice(self):
        identity = self.service.register_client(
            "owner@business.co.za", "a-very-long-client-password",
            "CUS-1", "TENANT-1",
        )
        self.service.approve_client(identity["client_id"])
        with self.assertRaises(ValueError):
            self.service.approve_client(identity["client_id"])


if __name__ == "__main__":
    unittest.main()
