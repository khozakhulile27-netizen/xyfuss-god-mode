import os
import tempfile
import unittest

from core.order_store import OrderStore


class TestOrderStore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.orders_path = os.path.join(
            self.temp_dir.name,
            "orders.json",
        )

        self.store = OrderStore(
            file_path=self.orders_path
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_and_get_order(self):

        order = {
            "order_id": "TEST-ORDER-001",
            "title": "Test Order",
            "amount": 100.00,
            "currency": "ZAR",
            "status": "created",
        }

        created = self.store.create(order)

        self.assertEqual(
            created["order_id"],
            "TEST-ORDER-001",
        )

        loaded = self.store.get(
            "TEST-ORDER-001"
        )

        self.assertIsNotNone(loaded)

        self.assertEqual(
            loaded["amount"],
            100.00,
        )

    def test_update_order_status(self):

        self.store.create({
            "order_id": "TEST-ORDER-002",
            "title": "Status Test",
            "amount": 50.00,
            "currency": "ZAR",
        })

        updated = self.store.update(
            "TEST-ORDER-002",
            {
                "status": "paid",
            },
        )

        self.assertEqual(
            updated["status"],
            "paid",
        )

    def test_find_by_transaction_id(self):

        self.store.create({
            "order_id": "TEST-ORDER-003",
            "title": "Transaction Test",
            "amount": 75.00,
            "currency": "ZAR",
            "transaction_id": "TEST-TXN-003",
        })

        order = self.store.find_by_transaction_id(
            "TEST-TXN-003"
        )

        self.assertIsNotNone(order)

        self.assertEqual(
            order["order_id"],
            "TEST-ORDER-003",
        )

    def test_invalid_status_is_rejected(self):

        self.store.create({
            "order_id": "TEST-ORDER-004",
            "title": "Invalid Status Test",
            "amount": 25.00,
            "currency": "ZAR",
        })

        with self.assertRaises(ValueError):
            self.store.update(
                "TEST-ORDER-004",
                {
                    "status": "invalid_status",
                },
            )


if __name__ == "__main__":
    unittest.main()
