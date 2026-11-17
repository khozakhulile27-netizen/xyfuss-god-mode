import json
import os
import tempfile
import unittest
from unittest.mock import Mock
from core.order_store import OrderStore
from core.payment_gateway import PaymentGateway
from core.paystack_payment_gateway import PaystackPaymentGateway


class TestPaystackPaymentGateway(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.order_store = OrderStore(file_path=os.path.join(self.temp_dir.name, "orders.json"))
        self.order = self.order_store.create({
            "order_id": "XYFUSS-TEST-001", "title": "Mocked test order",
            "amount": 100.00, "currency": "ZAR",
            "payment_requirement": "full_payment", "status": "pending",
            "provider": "paystack", "payment_mode": "test",
        })
        self.provider = Mock()
        self.provider.status.return_value = {"configured": True}
        self.provider.verify_webhook_signature.return_value = True
        self.provider.verify_transaction.return_value = {
            "provider": "paystack", "reference": "XYFUSS-REF-001",
            "order_id": self.order["order_id"], "verified": True,
            "checks": {
                "status_success": True, "reference_matches": True,
                "amount_matches": True, "currency_matches": True,
                "order_reference_matches": True, "test_mode_matches": True,
            },
        }
        self.event_bus = Mock()
        self.payment_gateway = PaymentGateway(
            order_store=self.order_store,
            event_bus=self.event_bus,
        )
        self.payment_gateway.revenue_tracker = Mock()
        self.gateway = PaystackPaymentGateway(
            provider=self.provider, order_store=self.order_store,
            payment_gateway=self.payment_gateway,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _payload(self, event="charge.success", order_id=None, mode="test"):
        return json.dumps({
            "event": event,
            "data": {
                "reference": "XYFUSS-REF-001",
                "metadata": {
                    "xyfuss_order_id": order_id or self.order["order_id"],
                    "xyfuss_mode": mode,
                },
            },
        }).encode("utf-8")

    def test_status_is_test_only(self):
        status = self.gateway.status()
        self.assertEqual(status["provider"], "paystack")
        self.assertEqual(status["mode"], "test")
        self.assertFalse(status["live_mode_enabled"])
        self.assertFalse(status["authorizes_work"])
        self.assertFalse(status["records_real_revenue"])

    def test_invalid_signature_is_rejected(self):
        self.provider.verify_webhook_signature.return_value = False
        with self.assertRaisesRegex(ValueError, "signature is invalid"):
            self.gateway.process_webhook(self._payload(), "bad-signature")
        self.provider.verify_transaction.assert_not_called()

    def test_payload_must_be_raw_bytes(self):
        with self.assertRaises(TypeError):
            self.gateway.process_webhook("not bytes", "signature")

    def test_non_success_event_is_ignored(self):
        result = self.gateway.process_webhook(self._payload(event="charge.failed"), "sig")
        self.assertFalse(result["handled"])
        self.assertFalse(result["work_authorized"])
        self.provider.verify_transaction.assert_not_called()

    def test_unknown_order_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "order was not found"):
            self.gateway.process_webhook(self._payload(order_id="UNKNOWN"), "sig")
        self.provider.verify_transaction.assert_not_called()

    def test_non_test_event_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not marked as a test"):
            self.gateway.process_webhook(self._payload(mode="live"), "sig")
        self.provider.verify_transaction.assert_not_called()

    def test_wrong_provider_order_is_rejected(self):
        self.order_store.update(self.order["order_id"], {"provider": "stripe"})
        with self.assertRaisesRegex(ValueError, "cannot confirm this order"):
            self.gateway.process_webhook(self._payload(), "sig")
        self.provider.verify_transaction.assert_not_called()

    def test_duplicate_reference_is_rejected(self):
        self.order_store.update(self.order["order_id"], {"transaction_id": "XYFUSS-REF-001"})
        result = self.gateway.process_webhook(self._payload(), "sig")
        self.assertFalse(result["handled"])
        self.assertTrue(result["duplicate"])
        self.provider.verify_transaction.assert_not_called()

    def test_verified_test_transaction_confirms_order_without_revenue_or_work(self):
        result = self.gateway.process_webhook(self._payload(), "sig")
        self.assertTrue(result["handled"])
        self.assertTrue(result["payment_verified"])
        self.assertFalse(result["revenue_recorded"])
        self.assertFalse(result["work_authorized"])
        self.assertEqual(result["order"]["status"], "paid")
        self.assertEqual(result["order"]["transaction_id"], "XYFUSS-REF-001")
        self.assertTrue(result["order"]["payment_provider_verified"])
        self.assertEqual(result["order"]["payment_verification_source"], "paystack_webhook")
        self.assertEqual(result["order"]["payment_mode"], "test")
        self.payment_gateway.revenue_tracker.record_payment.assert_not_called()
        self.event_bus.publish.assert_called_once()
        self.assertEqual(
            self.event_bus.publish.call_args.args[0],
            "payment_test_verified",
        )
        self.assertNotEqual(
            self.event_bus.publish.call_args.args[0],
            "payment_verified",
        )
        stored = self.order_store.get(self.order["order_id"])
        self.assertEqual(stored["status"], "paid")
        self.assertFalse(self.payment_gateway.can_start_work(stored))

    def test_failed_transaction_verification_is_not_accepted(self):
        self.provider.verify_transaction.return_value = {
            "provider": "paystack", "reference": "XYFUSS-REF-001",
            "order_id": self.order["order_id"], "verified": False,
            "checks": {"amount_matches": False},
        }
        result = self.gateway.process_webhook(self._payload(), "sig")
        self.assertFalse(result["handled"])
        self.assertFalse(result["payment_verified"])
        self.assertFalse(result["work_authorized"])
        stored = self.order_store.get(self.order["order_id"])
        self.assertEqual(stored["status"], "pending")
        self.assertNotIn("transaction_id", stored)

    def test_cancelled_order_cannot_be_confirmed(self):
        self.order_store.update(self.order["order_id"], {"status": "cancelled"})
        with self.assertRaisesRegex(ValueError, "not in a payable state"):
            self.gateway.process_webhook(self._payload(), "sig")
        self.provider.verify_transaction.assert_not_called()

    def test_already_paid_order_cannot_be_confirmed_again(self):
        self.order_store.update(
            self.order["order_id"],
            {"status": "paid", "transaction_id": "OTHER-REFERENCE"},
        )
        result = self.gateway.process_webhook(self._payload(), "sig")
        self.assertFalse(result["handled"])
        self.assertFalse(result["duplicate"])
        self.provider.verify_transaction.assert_not_called()


if __name__ == "__main__":
    unittest.main()
