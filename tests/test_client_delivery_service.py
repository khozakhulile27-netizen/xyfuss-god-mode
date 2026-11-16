import tempfile
import unittest
from pathlib import Path

from core.client_delivery_service import ClientDeliveryService


class FakeSMTP:
    def __init__(self, *args, **kwargs):
        self.messages = []
        self.logged_in = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self, **kwargs):
        self.tls_started = True

    def login(self, username, password):
        self.logged_in = True

    def send_message(self, message):
        self.messages.append(message)
        if message["To"] != "client@example.com":
            raise AssertionError("Unexpected recipient")


class TestClientDeliveryService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.file_path = self.root / "cleaned.csv"
        self.file_path.write_text("name,value\nAlpha,10\n", encoding="utf-8")
        self.opportunity = {
            "opportunity_id": "OPP-001",
            "metadata": {
                "customer_email": "client@example.com",
                "customer_delivery_authorization": {
                    "authorized": True,
                    "opportunity_id": "OPP-001",
                    "authorized_at": "2026-11-16T10:00:00+02:00",
                    "recipient_email": "client@example.com",
                },
            },
        }
        self.verification = {
            "verified": True,
            "opportunity_id": "OPP-001",
            "deliverables": {"cleaned dataset": str(self.file_path)},
        }
        self.env = {
            "XYFUSS_SMTP_HOST": "smtp.example.com",
            "XYFUSS_SMTP_PORT": "587",
            "XYFUSS_SMTP_USERNAME": "xyfuss@example.com",
            "XYFUSS_SMTP_PASSWORD": "test-secret",
        }
        self.smtp_instances = []

        def smtp_factory(*args, **kwargs):
            instance = FakeSMTP(*args, **kwargs)
            self.smtp_instances.append(instance)
            return instance

        self.service = ClientDeliveryService(
            allowed_output_roots=[self.root],
            environ=self.env,
            smtp_factory=smtp_factory,
        )

    def test_sends_only_after_explicit_order_scoped_consent(self):
        result = self.service.send_verified_deliverables(
            self.opportunity, self.verification
        )
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["recipient"], "client@example.com")
        self.assertEqual(result["attachment_count"], 1)
        self.assertEqual(len(self.smtp_instances), 1)
        self.assertTrue(self.smtp_instances[0].logged_in)
        self.assertTrue(self.smtp_instances[0].tls_started)

    def test_missing_consent_blocks_without_smtp(self):
        self.opportunity["metadata"].pop("customer_delivery_authorization")
        result = self.service.send_verified_deliverables(
            self.opportunity, self.verification
        )
        self.assertEqual(result["status"], "delivery_blocked")
        self.assertIn("authorisation", result["reason"])
        self.assertEqual(self.smtp_instances, [])

    def test_consent_for_another_order_blocks(self):
        self.opportunity["metadata"]["customer_delivery_authorization"]["opportunity_id"] = "OTHER"
        result = self.service.send_verified_deliverables(
            self.opportunity, self.verification
        )
        self.assertEqual(result["status"], "delivery_blocked")
        self.assertEqual(self.smtp_instances, [])

    def test_unverified_or_mismatched_work_blocks(self):
        for verification in (
            {**self.verification, "verified": False},
            {**self.verification, "opportunity_id": "OTHER"},
        ):
            result = self.service.send_verified_deliverables(
                self.opportunity, verification
            )
            self.assertEqual(result["status"], "delivery_blocked")
        self.assertEqual(self.smtp_instances, [])

    def test_path_outside_approved_directory_blocks(self):
        outside = self.root.parent / "outside.csv"
        outside.write_text("secret\n", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        verification = {
            **self.verification,
            "deliverables": {"cleaned dataset": str(outside)},
        }
        result = self.service.send_verified_deliverables(
            self.opportunity, verification
        )
        self.assertEqual(result["status"], "delivery_blocked")
        self.assertIn("outside", result["reason"])
        self.assertEqual(self.smtp_instances, [])

    def test_missing_smtp_configuration_blocks(self):
        service = ClientDeliveryService(
            allowed_output_roots=[self.root],
            environ={},
            smtp_factory=lambda *args, **kwargs: self.fail("SMTP must not start"),
        )
        result = service.send_verified_deliverables(
            self.opportunity, self.verification
        )
        self.assertEqual(result["status"], "delivery_blocked")
        self.assertEqual(result["reason"], "Customer delivery email is not configured.")

    def test_invalid_recipient_blocks(self):
        self.opportunity["metadata"]["customer_email"] = "not-an-email"
        self.opportunity["metadata"]["customer_delivery_authorization"]["recipient_email"] = "not-an-email"
        result = self.service.send_verified_deliverables(
            self.opportunity, self.verification
        )
        self.assertEqual(result["status"], "delivery_blocked")
        self.assertEqual(self.smtp_instances, [])


if __name__ == "__main__":
    unittest.main()
