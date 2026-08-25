import os
import tempfile
import unittest

from core.order_store import OrderStore
from core.payment_gateway import PaymentGateway
from core.revenue_tracker import RevenueTracker


class TestPaymentWebhook(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.orders_path = os.path.join(
            self.temp_dir.name,
            "orders.json",
        )

        self.revenue_path = os.path.join(
            self.temp_dir.name,
            "revenue.json",
        )

        self.order_store = OrderStore(
            file_path=self.orders_path
        )

        self.revenue_tracker = RevenueTracker(
            file_path=self.revenue_path
        )

        self.gateway = PaymentGateway(
            revenue_tracker=self.revenue_tracker,
            order_store=self.order_store,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _create_order(
        self,
        amount=500.00,
        currency="ZAR",
    ):
        return self.gateway.create_order(
            title="Webhook Test Order",
            amount=amount,
            customer_reference="TEST-WEBHOOK-CUSTOMER",
        )

    def _mock_event(
        self,
        order_id,
        amount_total=50000,
        currency="zar",
        payment_status="paid",
        transaction_id="TEST-WEBHOOK-TXN-001",
        event_type="checkout.session.completed",
    ):
        return {
            "id": "evt_test_webhook_001",
            "type": event_type,
            "data": {
                "object": {
                    "id": "cs_test_webhook_001",
                    "payment_status": payment_status,
                    "amount_total": amount_total,
                    "currency": currency,
                    "payment_intent": transaction_id,
                    "metadata": {
                        "xyfuss_order_id": order_id,
                    },
                }
            },
        }

    def _process_event(self, event):
        self.gateway.verify_webhook = (
            lambda payload, signature: event
        )

        return self.gateway.process_webhook(
            payload=b"test-payload",
            signature="test-signature",
        )

    def test_paid_webhook_completes_payment(self):
        order = self._create_order()

        event = self._mock_event(
            order_id=order["order_id"],
        )

        result = self._process_event(event)

        self.assertTrue(result["handled"])
        self.assertTrue(result["work_authorized"])

        stored = self.order_store.get(
            order["order_id"]
        )

        self.assertEqual(
            stored["status"],
            "paid",
        )

        self.assertEqual(
            stored["transaction_id"],
            "TEST-WEBHOOK-TXN-001",
        )

        self.assertEqual(
            len(self.revenue_tracker.records),
            1,
        )

    def test_duplicate_webhook_is_rejected(self):
        order = self._create_order()

        event = self._mock_event(
            order_id=order["order_id"],
            transaction_id="TEST-WEBHOOK-TXN-002",
        )

        first = self._process_event(event)

        self.assertTrue(first["handled"])

        second = self._process_event(event)

        self.assertFalse(second["handled"])
        self.assertTrue(second["duplicate"])

        self.assertEqual(
            len(self.revenue_tracker.records),
            1,
        )

    def test_amount_mismatch_is_rejected(self):
        order = self._create_order(
            amount=500.00
        )

        event = self._mock_event(
            order_id=order["order_id"],
            amount_total=40000,
            transaction_id="TEST-WEBHOOK-TXN-003",
        )

        with self.assertRaises(ValueError):
            self._process_event(event)

        stored = self.order_store.get(
            order["order_id"]
        )

        self.assertEqual(
            stored["status"],
            "created",
        )

        self.assertEqual(
            len(self.revenue_tracker.records),
            0,
        )

    def test_currency_mismatch_is_rejected(self):
        order = self._create_order(
            amount=500.00,
            currency="ZAR",
        )

        event = self._mock_event(
            order_id=order["order_id"],
            currency="usd",
            transaction_id="TEST-WEBHOOK-TXN-004",
        )

        with self.assertRaises(ValueError):
            self._process_event(event)

        stored = self.order_store.get(
            order["order_id"]
        )

        self.assertEqual(
            stored["status"],
            "created",
        )

        self.assertEqual(
            len(self.revenue_tracker.records),
            0,
        )

    def test_unknown_order_is_rejected(self):
        event = self._mock_event(
            order_id="XYFUSS-UNKNOWN-ORDER",
            transaction_id="TEST-WEBHOOK-TXN-005",
        )

        with self.assertRaises(ValueError):
            self._process_event(event)

        self.assertEqual(
            len(self.revenue_tracker.records),
            0,
        )

    def test_unpaid_checkout_is_not_processed(self):
        order = self._create_order()

        event = self._mock_event(
            order_id=order["order_id"],
            payment_status="unpaid",
            transaction_id="TEST-WEBHOOK-TXN-006",
        )

        result = self._process_event(event)

        self.assertFalse(result["handled"])
        self.assertEqual(
            result["payment_status"],
            "unpaid",
        )

        stored = self.order_store.get(
            order["order_id"]
        )

        self.assertEqual(
            stored["status"],
            "created",
        )

        self.assertEqual(
            len(self.revenue_tracker.records),
            0,
        )

    def test_non_checkout_event_is_ignored(self):
        order = self._create_order()

        event = self._mock_event(
            order_id=order["order_id"],
            event_type="payment_intent.created",
            transaction_id="TEST-WEBHOOK-TXN-007",
        )

        result = self._process_event(event)

        self.assertFalse(result["handled"])
        self.assertEqual(
            result["event_type"],
            "payment_intent.created",
        )

        stored = self.order_store.get(
            order["order_id"]
        )

        self.assertEqual(
            stored["status"],
            "created",
        )

        self.assertEqual(
            len(self.revenue_tracker.records),
            0,
        )


if __name__ == "__main__":
    unittest.main()
