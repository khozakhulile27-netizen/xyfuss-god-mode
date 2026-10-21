import json
import os
import tempfile
import unittest
from unittest.mock import Mock

from core.order_store import OrderStore
from core.paystack_payment_gateway import PaystackPaymentGateway


class TestPaystackPaymentGateway(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.orders_path = os.path.join(
            self.temp_dir.name,
            "orders.json",
        )
        self.order_store = OrderStore(file_path=self.orders_path)

        self.order = self.order_store.create({
            "order_id": "XYFUSS-TEST-001",
            "title": "Mocked test order",
            "amount": 100.00,
            "currency": "ZAR",
            "payment_requirement": "full_payment",
            "status": "pending",
        })

        self.provider = Mock()
        self.provider.status.return_value = {"configured": True}
        self.provider.verify_webhook_signature.return_value = True
        self.provider.verify_transaction.return_value = {
            "provider": "paystack",
            "reference": "XYFUSS-REF-001",
            "order_id": self.order["order_id"],
            "verified": True,
            "checks": {
                "status_success": True,
                "reference_matches": True,
                "amount_matches": True,
                "currency_matches": True,
                "order_reference_matches": True,
            },
        }

        self.gateway = PaystackPaymentGateway(
            provider=self.provider,
            order_store=self.order_store,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _payload(self, event="charge.success", order_id=None):
        return json.dumps({
            "event": event,
            "data": {
                "reference": "XYFUSS-REF-001",
                "metadata": {
                    "xyfuss_order_id": (
                        order_id or self.order["order_id"]
                    ),
                },
            },
        }).encode("utf-8")

    def test_status_is_test_only(self):
        status = self.gateway.status()
        self.assertEqual(status["provider"], "paystack")
        self.assertEqual(status["mode"], "test")
        self.assertFalse(status["live_mode_enabled"])
        self.assertFalse(status["authorizes_work"])

    def test_invalid_signature_is_rejected(self):
        self.provider.verify_webhook_signature.return_value = False

        with self.assertRaisesRegex(ValueError, "signature is invalid"):
            self.gateway.process_webhook(self._payload(), "bad-signature")

        self.provider.verify_transaction.assert_not_called()

    def test_payload_must_be_raw_bytes(self):
        with self.assertRaises(TypeError):
            self.gateway.process_webhook("not bytes", "signature")

    def test_non_success_event_is_ignored(self):
        result = self.gateway.process_webhook(
            self._payload(event="charge.failed"),
            "test-signature",
        )

        self.assertFalse(result["handled"])
        self.assertFalse(result["work_authorized"])
        self.provider.verify_transaction.assert_not_called()

    def test_unknown_order_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "order was not found"):
            self.gateway.process_webhook(
                self._payload(order_id="UNKNOWN-ORDER"),
                "test-signature",
            )

        self.provider.verify_transaction.assert_not_called()

    def test_duplicate_reference_is_rejected(self):
        self.order_store.update(
            self.order["order_id"],
            {"transaction_id": "XYFUSS-REF-001"},
        )

        result = self.gateway.process_webhook(
            self._payload(),
            "test-signature",
        )

        self.assertFalse(result["handled"])
        self.assertTrue(result["duplicate"])
        self.provider.verify_transaction.assert_not_called()

    def test_verified_transaction_returns_evidence_only(self):
        result = self.gateway.process_webhook(
            self._payload(),
            "test-signature",
        )

        self.assertTrue(result["handled"])
        self.assertFalse(result["payment_verified"])
        self.assertFalse(result["revenue_recorded"])
        self.assertFalse(result["work_authorized"])

        stored = self.order_store.get(self.order["order_id"])
        self.assertEqual(stored["status"], "pending")
        self.assertNotIn("transaction_id", stored)
        self.assertNotIn("payment_provider_verified", stored)

    def test_failed_transaction_verification_is_not_accepted(self):
        self.provider.verify_transaction.return_value = {
            "verified": False,
            "checks": {"amount_matches": False},
        }

        result = self.gateway.process_webhook(
            self._payload(),
            "test-signature",
        )

        self.assertFalse(result["handled"])
        self.assertFalse(result["payment_verified"])
        self.assertFalse(result["work_authorized"])

        stored = self.order_store.get(self.order["order_id"])
        self.assertEqual(stored["status"], "pending")
        self.assertNotIn("transaction_id", stored)


if __name__ == "__main__":
    unittest.main()
