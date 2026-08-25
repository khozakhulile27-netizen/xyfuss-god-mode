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

    def test_confirm_payment_marks_order_paid(self):

        order = self.gateway.create_order(
            title="Payment Confirmation Test",
            amount=100.00,
        )

        confirmed = self.gateway.confirm_payment(
            order=order,
            transaction_id="TEST-GATEWAY-TXN-001",
            evidence=[
                "unit_test_payment_verification"
            ],
        )

        self.assertEqual(
            confirmed["status"],
            "paid",
        )

        self.assertEqual(
            confirmed["transaction_id"],
            "TEST-GATEWAY-TXN-001",
        )

        self.assertTrue(
            self.gateway.can_start_work(
                confirmed
            )
        )

        stored = self.order_store.get(
            order["order_id"]
        )

        self.assertEqual(
            stored["status"],
            "paid",
        )

        self.assertEqual(
            stored["transaction_id"],
            "TEST-GATEWAY-TXN-001",
        )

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


if __name__ == "__main__":
    unittest.main()
