import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from core.authentication import AuthenticationService


class FakeAuditLog:
    def __init__(self):
        self.records = []

    def record(self, event, category="system", data=None):
        self.records.append(
            {
                "event": event,
                "category": category,
                "data": data,
            }
        )


class TestAuthenticationService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.auth_path = Path(self.temp_dir.name) / "authentication.json"
        self.audit_log = FakeAuditLog()
        self.authentication = AuthenticationService(
            file_path=str(self.auth_path),
            audit_log=self.audit_log,
            max_attempts=3,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_setup_creates_salted_password_hash_without_plaintext_password(self):
        result = self.authentication.setup(
            "operator@example.com",
            "correct-password",
        )

        self.assertTrue(result)
        self.assertTrue(self.authentication.is_configured())
        self.assertEqual(
            self.authentication.data["username"],
            "operator@example.com",
        )
        self.assertNotEqual(
            self.authentication.data["salt"],
            "",
        )
        self.assertNotEqual(
            self.authentication.data["password_hash"],
            "",
        )

        stored = json.loads(self.auth_path.read_text(encoding="utf-8"))
        self.assertNotIn("password", stored)
        self.assertNotIn("correct-password", self.auth_path.read_text(encoding="utf-8"))

        events = [record["event"] for record in self.audit_log.records]
        self.assertIn("authentication_identity_created", events)

    def test_authentication_store_is_owner_only_on_posix(self):
        if os.name != "posix":
            self.skipTest("POSIX file permissions are not available")
        self.authentication.setup("operator@example.com", "correct-password")
        self.assertEqual(
            stat.S_IMODE(self.auth_path.stat().st_mode),
            0o600,
        )

    def test_setup_rejects_short_password(self):
        with self.assertRaisesRegex(
            ValueError,
            "Password must contain at least 8 characters.",
        ):
            self.authentication.setup("operator@example.com", "short")

        self.assertFalse(self.authentication.is_configured())

    def test_login_success_creates_authenticated_session(self):
        self.authentication.setup(
            "operator@example.com",
            "correct-password",
        )

        self.assertTrue(
            self.authentication.login(
                "operator@example.com",
                "correct-password",
            )
        )

        self.assertTrue(self.authentication.is_authenticated())
        self.assertTrue(self.authentication.session_id)
        self.assertTrue(
            self.authentication.authenticate_session(
                self.authentication.session_id
            )
        )
        self.assertEqual(
            self.authentication.failed_attempts,
            0,
        )

    def test_invalid_password_increments_failed_attempts(self):
        self.authentication.setup(
            "operator@example.com",
            "correct-password",
        )

        self.assertFalse(
            self.authentication.login(
                "operator@example.com",
                "wrong-password",
            )
        )

        self.assertFalse(self.authentication.is_authenticated())
        self.assertEqual(self.authentication.failed_attempts, 1)
        self.assertEqual(
            self.authentication.data["failed_attempts"],
            1,
        )

    def test_lockout_blocks_login_after_maximum_failed_attempts(self):
        self.authentication.setup(
            "operator@example.com",
            "correct-password",
        )

        for _ in range(3):
            self.assertFalse(
                self.authentication.login(
                    "operator@example.com",
                    "wrong-password",
                )
            )

        self.assertEqual(self.authentication.failed_attempts, 3)

        self.assertFalse(
            self.authentication.login(
                "operator@example.com",
                "correct-password",
            )
        )
        self.assertFalse(self.authentication.is_authenticated())

        events = [record["event"] for record in self.audit_log.records]
        self.assertIn("authentication_locked", events)

    def test_reset_password_invalidates_session_and_allows_new_password(self):
        self.authentication.setup(
            "operator@example.com",
            "old-password",
        )
        self.assertTrue(
            self.authentication.login(
                "operator@example.com",
                "old-password",
            )
        )

        old_session = self.authentication.session_id

        self.assertTrue(
            self.authentication.reset_password("new-password")
        )

        self.assertFalse(self.authentication.is_authenticated())
        self.assertIsNone(self.authentication.session_id)
        self.assertFalse(
            self.authentication.authenticate_session(old_session)
        )

        self.assertFalse(
            self.authentication.login(
                "operator@example.com",
                "old-password",
            )
        )
        self.assertTrue(
            self.authentication.login(
                "operator@example.com",
                "new-password",
            )
        )

        events = [record["event"] for record in self.audit_log.records]
        self.assertIn("authentication_password_reset", events)

        reset_events = [
            record
            for record in self.audit_log.records
            if record["event"] == "authentication_password_reset"
        ]
        self.assertEqual(len(reset_events), 1)
        self.assertEqual(
            reset_events[0]["data"]["method"],
            "local_operator_recovery",
        )

    def test_reset_password_rejects_short_password(self):
        self.authentication.setup(
            "operator@example.com",
            "old-password",
        )

        with self.assertRaisesRegex(
            ValueError,
            "Password must contain at least 8 characters.",
        ):
            self.authentication.reset_password("short")

    def test_session_identity_is_derived_from_validated_session(self):
        self.authentication.setup("operator@example.com", "correct-password")
        self.assertTrue(self.authentication.login("operator@example.com", "correct-password"))
        session_id = self.authentication.session_id
        self.assertEqual(
            self.authentication.session_identity(session_id),
            {"username": "operator@example.com", "role": "owner"},
        )
        self.assertIsNone(self.authentication.session_identity("not-a-session"))
        self.authentication.logout()
        self.assertIsNone(self.authentication.session_identity(session_id))

    def test_session_expires_and_cannot_be_reused(self):
        self.authentication.setup("operator@example.com", "correct-password")
        self.assertTrue(self.authentication.login("operator@example.com", "correct-password"))
        session_id = self.authentication.session_id
        with self.authentication._lock:
            self.authentication._sessions[session_id]["expires_at"] = 0

        self.assertFalse(self.authentication.is_authenticated())
        self.assertFalse(self.authentication.authenticate_session(session_id))
        self.assertIsNone(self.authentication.session_id)
        self.assertIsNone(self.authentication.session_identity(session_id))
        self.assertFalse(self.authentication.status()["session_active"])

    def test_logout_invalidates_session(self):
        self.authentication.setup(
            "operator@example.com",
            "correct-password",
        )
        self.assertTrue(
            self.authentication.login(
                "operator@example.com",
                "correct-password",
            )
        )

        session_id = self.authentication.session_id
        self.authentication.logout()

        self.assertFalse(self.authentication.is_authenticated())
        self.assertIsNone(self.authentication.session_id)
        self.assertFalse(
            self.authentication.authenticate_session(session_id)
        )


    def test_owner_sessions_are_independent_and_logout_is_scoped(self):
        self.authentication.setup("owner", "correct-password")
        first = self.authentication.login_session("owner", "correct-password")
        second = self.authentication.login_session("owner", "correct-password")

        self.assertNotEqual(first, second)
        self.assertTrue(self.authentication.authenticate_session(first))
        self.assertTrue(self.authentication.authenticate_session(second))

        self.authentication.logout(first)
        self.assertFalse(self.authentication.authenticate_session(first))
        self.assertTrue(self.authentication.authenticate_session(second))
        self.assertEqual(self.authentication.status()["active_sessions"], 1)

    def test_expired_session_is_rejected_without_revoking_other_sessions(self):
        authentication = AuthenticationService(
            file_path=self.auth_path,
            audit_log=self.audit_log,
            session_ttl_seconds=60,
        )
        authentication.setup("owner", "correct-password")
        first = authentication.login_session("owner", "correct-password")
        second = authentication.login_session("owner", "correct-password")

        with authentication._lock:
            authentication._sessions[first]["expires_at"] = 0

        self.assertFalse(authentication.authenticate_session(first))
        self.assertTrue(authentication.authenticate_session(second))
        self.assertEqual(authentication.status()["active_sessions"], 1)

    def test_session_identity_is_owner_role_only(self):
        self.authentication.setup("owner", "correct-password")
        token = self.authentication.login_session("owner", "correct-password")

        self.assertEqual(
            self.authentication.session_identity(token),
            {"username": "owner", "role": "owner"},
        )
        self.assertFalse(
            self.authentication.authenticate_session(token, required_role="client")
        )

if __name__ == "__main__":
    unittest.main()
