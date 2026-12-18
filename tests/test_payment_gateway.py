import os
import tempfile
import unittest

from core.order_store import OrderStore
from core.payment_gateway import PaymentGateway


class TestPaymentGateway(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.orders_path = os.path.join(
            self.temp_dir.name,
            "orders.json",
        )

        self.order_store = OrderStore(
            file_path=self.orders_path
        )

        self.gateway = PaymentGateway(
            order_store=self.order_store
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_order_is_persisted(self):

        order = self.gateway.create_order(
            title="Gateway Test Order",
            amount=100.00,
            customer_reference="TEST-CUSTOMER",
        )

        self.assertIsNotNone(
            order["order_id"]
        )

        self.assertEqual(
            order["status"],
            "created",
        )

        stored = self.order_store.get(
            order["order_id"]
        )

        self.assertIsNotNone(stored)

        self.assertEqual(
            stored["amount"],
            100.00,
        )

    def test_unpaid_order_cannot_start_work(self):

        order = self.gateway.create_order(
            title="Unpaid Work Test",
            amount=100.00,
        )

        self.assertFalse(
            self.gateway.can_start_work(order)
        )

    def test_direct_confirmation_is_rejected(self):
        order = self.gateway.create_order(
            title="Direct Confirmation Rejection Test",
            amount=100.00,
        )

        with self.assertRaises(RuntimeError):
            self.gateway.confirm_payment(
                order=order,
                transaction_id="UNVERIFIED-TEST-TXN",
            )

        stored = self.order_store.get(order["order_id"])
        self.assertEqual(stored["status"], "created")
        self.assertFalse(self.gateway.can_start_work(stored))

    def test_verified_webhook_marks_order_paid(self):
        from unittest.mock import patch

        order = self.gateway.create_order(
            title="Verified Webhook Test",
            amount=100.00,
        )

        event = {
            "id": "evt_unit_test_001",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_001",
                    "payment_intent": "pi_test_001",
                    "payment_status": "paid",
                    "metadata": {
                        "xyfuss_order_id": order["order_id"],
                    },
                    "amount_total": 10000,
                    "currency": "zar",
                }
            },
        }

        with patch.object(
            self.gateway,
            "verify_webhook",
            return_value=event,
        ):
            result = self.gateway.process_webhook(
                payload=b"controlled test fixture",
                signature="controlled-test-signature",
            )

        self.assertTrue(result["handled"])
        self.assertTrue(result["work_authorized"])
        self.assertEqual(result["order"]["status"], "paid")
        self.assertTrue(
            result["order"]["payment_provider_verified"]
        )
        self.assertEqual(
            result["order"]["payment_verification_source"],
            "stripe_webhook",
        )
        self.assertEqual(
            result["order"]["transaction_id"],
            "pi_test_001",
        )

        stored = self.order_store.get(order["order_id"])
        self.assertEqual(stored["status"], "paid")
        self.assertEqual(stored["transaction_id"], "pi_test_001")

    def test_stripe_test_payment_never_records_real_revenue_or_authorizes_work(self):
        from unittest.mock import Mock, patch

        self.gateway.secret_key = "sk_test_unit_test_secret"
        revenue = Mock()
        self.gateway.revenue_tracker = revenue
        order = self.gateway.create_order(
            title="Stripe test-mode order",
            amount=100.00,
        )
        self.assertEqual(order["payment_mode"], "test")

        event = {
            "id": "evt_stripe_test_mode",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_mode",
                    "payment_intent": "pi_test_mode",
                    "payment_status": "paid",
                    "metadata": {"xyfuss_order_id": order["order_id"]},
                    "amount_total": 10000,
                    "currency": "zar",
                }
            },
        }
        with patch.object(self.gateway, "verify_webhook", return_value=event):
            result = self.gateway.process_webhook(
                payload=b"controlled test fixture",
                signature="controlled-test-signature",
            )

        revenue.record_payment.assert_not_called()
        self.assertFalse(result["revenue_recorded"])
        self.assertFalse(result["work_authorized"])
        stored = self.order_store.get(order["order_id"])
        self.assertEqual(stored["status"], "paid")
        self.assertFalse(self.gateway.can_start_work(stored))

    def test_empty_transaction_id_is_rejected(self):

        order = self.gateway.create_order(
            title="Invalid Payment Test",
            amount=100.00,
        )

        with self.assertRaises(ValueError):
            self.gateway.confirm_payment(
                order=order,
                transaction_id="",
            )


    def test_revenue_recording_failure_is_reported(self):
        from unittest.mock import Mock, patch

        revenue = Mock()
        revenue.record_payment.return_value = False
        self.gateway.revenue_tracker = revenue

        order = self.gateway.create_order(
            title="Revenue Failure Regression Test",
            amount=100.00,
        )

        event = {
            "id": "evt_revenue_failure_test",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_revenue_failure_test",
                    "payment_intent": "pi_revenue_failure_test",
                    "payment_status": "paid",
                    "metadata": {
                        "xyfuss_order_id": order["order_id"],
                    },
                    "amount_total": 10000,
                    "currency": "zar",
                }
            },
        }

        with patch.object(
            self.gateway,
            "verify_webhook",
            return_value=event,
        ):
            result = self.gateway.process_webhook(
                payload=b"controlled test fixture",
                signature="controlled-test-signature",
            )

        revenue.record_payment.assert_called_once()
        self.assertEqual(
            self.order_store.get(order["order_id"])["status"],
            "paid",
        )
        self.assertFalse(
            result.get("revenue_recorded", True),
            "Gateway must report that revenue recording failed.",
        )


if __name__ == "__main__":
    unittest.main()
