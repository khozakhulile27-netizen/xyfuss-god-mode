import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from core.kernel import XyfussKernel


class FakeAuthenticationService:
    def __init__(self):
        self.configured = True
        self.reset_calls = []

    def is_configured(self):
        return self.configured

    def reset_password(self, new_password):
        self.reset_calls.append(new_password)
        return True


class TestAuthenticationRecovery(unittest.TestCase):
    def setUp(self):
        self.kernel = XyfussKernel.__new__(XyfussKernel)
        self.kernel.authentication = FakeAuthenticationService()

    def test_recovery_requires_explicit_confirmation(self):
        with patch("builtins.input", return_value="NO"):
            output = io.StringIO()
            with redirect_stdout(output):
                self.kernel.recover_authentication()

        self.assertEqual(self.kernel.authentication.reset_calls, [])
        self.assertIn("cancelled", output.getvalue().lower())

    def test_recovery_rejects_mismatched_passwords(self):
        with patch("builtins.input", return_value="RESET PASSWORD"):
            with patch(
                "getpass.getpass",
                side_effect=["new-password", "different-password"],
            ):
                output = io.StringIO()
                with redirect_stdout(output):
                    self.kernel.recover_authentication()

        self.assertEqual(self.kernel.authentication.reset_calls, [])
        self.assertIn("do not match", output.getvalue().lower())

    def test_recovery_resets_password_after_confirmation(self):
        with patch("builtins.input", return_value="RESET PASSWORD"):
            with patch(
                "getpass.getpass",
                side_effect=["new-password", "new-password"],
            ):
                output = io.StringIO()
                with redirect_stdout(output):
                    self.kernel.recover_authentication()

        self.assertEqual(
            self.kernel.authentication.reset_calls,
            ["new-password"],
        )
        self.assertIn("success", output.getvalue().lower())


if __name__ == "__main__":
    unittest.main()
