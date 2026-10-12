import os
import tempfile
import unittest
from unittest.mock import patch

from core.order_store import OrderStore
from core.payment_gateway import PaymentGateway
from core.revenue_tracker import RevenueTracker


class TestPaymentLifecycle(unittest.TestCase):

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

    def _process_paid_webhook(self, order, transaction_id):
        event = {
            "id": "evt_" + transaction_id,
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_" + transaction_id,
                    "payment_intent": transaction_id,
                    "payment_status": "paid",
                    "metadata": {
                        "xyfuss_order_id": order["order_id"],
                    },
                    "amount_total": int(round(float(order["amount"]) * 100)),
                    "currency": order.get("currency", "ZAR").lower(),
                }
            },
        }

        with patch.object(
            self.gateway,
            "verify_webhook",
            return_value=event,
        ):
            return self.gateway.process_webhook(
                payload=b"controlled lifecycle test fixture",
                signature="controlled-test-signature",
            )

    def test_complete_payment_lifecycle(self):

        # -------------------------------------------------
        # 1. CREATE ORDER
        # -------------------------------------------------

        order = self.gateway.create_order(
            title="Full Lifecycle Test Order",
            amount=500.00,
            customer_reference="TEST-LIFECYCLE-CUSTOMER",
        )

        self.assertEqual(
            order["status"],
            "created",
        )

        # Work must be blocked before payment.
        self.assertFalse(
            self.gateway.can_start_work(order)
        )

        # -------------------------------------------------
        # 2. CONFIRM VERIFIED PAYMENT
        # -------------------------------------------------

        transaction_id = (
            "TEST-LIFECYCLE-TXN-001"
        )

        webhook_result = self._process_paid_webhook(
            order,
            transaction_id,
        )
        self.assertTrue(webhook_result["handled"])
        self.assertTrue(webhook_result["work_authorized"])
        paid_order = webhook_result["order"]

        # -------------------------------------------------
        # 3. ORDER MUST BE PAID
        # -------------------------------------------------

        self.assertEqual(
            paid_order["status"],
            "paid",
        )

        self.assertEqual(
            paid_order["transaction_id"],
            transaction_id,
        )

        # -------------------------------------------------
        # 4. WORK MUST NOW BE AUTHORIZED
        # -------------------------------------------------

        self.assertTrue(
            self.gateway.can_start_work(
                paid_order
            )
        )

        # -------------------------------------------------
        # 5. ORDER STORE MUST CONTAIN PAID ORDER
        # -------------------------------------------------

        stored_order = self.order_store.get(
            order["order_id"]
        )

        self.assertIsNotNone(
            stored_order
        )

        self.assertEqual(
            stored_order["status"],
            "paid",
        )

        self.assertEqual(
            stored_order["transaction_id"],
            transaction_id,
        )

        # -------------------------------------------------
        # 6. REVENUE MUST EXIST
        # -------------------------------------------------

        self.assertTrue(
            self.revenue_tracker.exists(
                transaction_id
            )
        )

        self.assertEqual(
            len(self.revenue_tracker.records),
            1,
        )

        revenue = (
            self.revenue_tracker.records[0]
        )

        self.assertEqual(
            revenue["transaction_id"],
            transaction_id,
        )

        self.assertEqual(
            revenue["amount"],
            500.00,
        )

        self.assertEqual(
            revenue["currency"],
            "ZAR",
        )

        self.assertTrue(
            revenue["verified"]
        )

        self.assertEqual(
            revenue["record_type"],
            "real",
        )

    def test_payment_creates_only_one_revenue_record(self):

        order = self.gateway.create_order(
            title="Duplicate Protection Test",
            amount=250.00,
        )

        transaction_id = "TEST-LIFECYCLE-TXN-002"

        first_result = self._process_paid_webhook(
            order,
            transaction_id,
        )
        self.assertTrue(first_result["handled"])

        # Processing the same transaction again must not create
        # another revenue record.
        duplicate_result = self._process_paid_webhook(
            order,
            transaction_id,
        )
        self.assertFalse(duplicate_result["handled"])
        self.assertTrue(duplicate_result["duplicate"])

        self.assertEqual(
            len(self.revenue_tracker.records),
            1,
        )

        self.assertTrue(
            self.revenue_tracker.exists(
                "TEST-LIFECYCLE-TXN-002"
            )
        )


if __name__ == "__main__":
    unittest.main()
