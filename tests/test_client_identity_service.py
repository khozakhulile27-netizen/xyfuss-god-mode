import json
import tempfile
import os
import stat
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

    def test_identity_store_permissions_are_owner_only_on_posix(self):
        if os.name != "posix":
            self.skipTest("POSIX file permissions are not available")
        self.invite()
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def invite(self):
        return self.service.create_invitation(
            "owner@business.co.za", "CUS-1", "TENANT-1"
        )

    def test_invitation_binds_identity_to_owner_selected_tenant(self):
        invite = self.invite()
        identity = self.service.accept_invitation(
            invite["invitation_token"], "a-very-long-client-password"
        )
        self.assertEqual(identity["tenant_id"], "TENANT-1")
        self.assertEqual(identity["customer_id"], "CUS-1")
        self.assertEqual(identity["status"], "active")

    def test_login_and_session_authentication(self):
        invite = self.invite()
        self.service.accept_invitation(
            invite["invitation_token"], "a-very-long-client-password"
        )
        login = self.service.login(
            "OWNER@BUSINESS.CO.ZA", "a-very-long-client-password"
        )
        self.assertIsNotNone(login)
        self.assertEqual(
            self.service.authenticate_session(login["session_token"]),
            login["identity"],
        )

    def test_invitation_is_single_use(self):
        invite = self.invite()
        self.service.accept_invitation(
            invite["invitation_token"], "a-very-long-client-password"
        )
        with self.assertRaises(ValueError):
            self.service.accept_invitation(
                invite["invitation_token"], "another-long-password"
            )

    def test_session_token_and_password_are_not_stored_in_plaintext(self):
        invite = self.invite()
        self.service.accept_invitation(
            invite["invitation_token"], "a-very-long-client-password"
        )
        login = self.service.login(
            "owner@business.co.za", "a-very-long-client-password"
        )
        stored = self.path.read_text(encoding="utf-8")
        self.assertNotIn(login["session_token"], stored)
        self.assertNotIn("a-very-long-client-password", stored)
        self.assertNotIn(invite["invitation_token"], stored)
        client = next(iter(json.loads(stored)["clients"].values()))
        self.assertNotIn("password", client)

    def test_logout_invalidates_session(self):
        invite = self.invite()
        self.service.accept_invitation(
            invite["invitation_token"], "a-very-long-client-password"
        )
        login = self.service.login(
            "owner@business.co.za", "a-very-long-client-password"
        )
        self.assertTrue(self.service.logout(login["session_token"]))
        self.assertIsNone(self.service.authenticate_session(login["session_token"]))

    def test_invalid_invitation_and_short_password_are_rejected(self):
        with self.assertRaises(ValueError):
            self.service.accept_invitation("not-a-real-token", "a-very-long-client-password")
        invite = self.invite()
        with self.assertRaises(ValueError):
            self.service.accept_invitation(invite["invitation_token"], "short")

    def test_duplicate_email_invitation_is_rejected(self):
        self.invite()
        with self.assertRaises(ValueError):
            self.service.create_invitation(
                "OWNER@BUSINESS.CO.ZA", "CUS-2", "TENANT-2"
            )

    def test_expired_session_is_rejected(self):
        invite = self.invite()
        self.service.accept_invitation(
            invite["invitation_token"], "a-very-long-client-password"
        )
        login = self.service.login(
            "owner@business.co.za", "a-very-long-client-password"
        )
        token_hash = __import__("hashlib").sha256(
            login["session_token"].encode("utf-8")
        ).hexdigest()
        self.service.data["sessions"][token_hash]["expires_at"] = "2000-01-01T00:00:00+00:00"
        self.service._save()
        self.assertIsNone(self.service.authenticate_session(login["session_token"]))


if __name__ == "__main__":
    unittest.main()
