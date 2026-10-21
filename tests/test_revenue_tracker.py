import os
import tempfile
import unittest

from core.revenue_tracker import RevenueTracker


class TestRevenueTracker(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.revenue_path = os.path.join(
            self.temp_dir.name,
            "revenue.json",
        )

        self.tracker = RevenueTracker(
            file_path=self.revenue_path
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_verified_payment_is_recorded(self):

        result = self.tracker.record_payment(
            transaction_id="TEST-REVENUE-001",
            source="unit_test",
            amount=100.00,
            currency="ZAR",
            verification=True,
            description="Verified test payment",
            category="test",
            customer_reference="TEST-CUSTOMER",
            evidence=[
                "unit_test_verification"
            ],
            metadata={
                "test": True,
            },
            record_type="test",
        )

        self.assertTrue(result)

        self.assertEqual(
            len(self.tracker.records),
            1,
        )

        record = self.tracker.records[0]

        self.assertEqual(
            record["transaction_id"],
            "TEST-REVENUE-001",
        )

        self.assertEqual(
            record["amount"],
            100.00,
        )

        self.assertEqual(
            record["currency"],
            "ZAR",
        )

        self.assertTrue(
            record["verified"]
        )

        self.assertEqual(
            record["record_type"],
            "test",
        )

    def test_unverified_payment_is_rejected(self):

        result = self.tracker.record_payment(
            transaction_id="TEST-REVENUE-002",
            source="unit_test",
            amount=100.00,
            currency="ZAR",
            verification=False,
            record_type="test",
        )

        self.assertFalse(result)

        self.assertEqual(
            len(self.tracker.records),
            0,
        )

    def test_duplicate_transaction_is_rejected(self):

        first = self.tracker.record_payment(
            transaction_id="TEST-REVENUE-003",
            source="unit_test",
            amount=100.00,
            currency="ZAR",
            verification=True,
            record_type="test",
        )

        second = self.tracker.record_payment(
            transaction_id="TEST-REVENUE-003",
            source="unit_test",
            amount=100.00,
            currency="ZAR",
            verification=True,
            record_type="test",
        )

        self.assertTrue(first)
        self.assertFalse(second)

        self.assertEqual(
            len(self.tracker.records),
            1,
        )

    def test_invalid_amount_is_rejected(self):

        result = self.tracker.record_payment(
            transaction_id="TEST-REVENUE-004",
            source="unit_test",
            amount=0,
            currency="ZAR",
            verification=True,
            record_type="test",
        )

        self.assertFalse(result)

        self.assertEqual(
            len(self.tracker.records),
            0,
        )

    def test_invalid_record_type_is_rejected(self):

        result = self.tracker.record_payment(
            transaction_id="TEST-REVENUE-005",
            source="unit_test",
            amount=100.00,
            currency="ZAR",
            verification=True,
            record_type="invalid",
        )

        self.assertFalse(result)

        self.assertEqual(
            len(self.tracker.records),
            0,
        )

    def test_revenue_persists_to_storage(self):

        result = self.tracker.record_payment(
            transaction_id="TEST-REVENUE-006",
            source="unit_test",
            amount=250.00,
            currency="ZAR",
            verification=True,
            record_type="test",
        )

        self.assertTrue(result)

        reloaded = RevenueTracker(
            file_path=self.revenue_path
        )

        self.assertEqual(
            len(reloaded.records),
            1,
        )

        self.assertEqual(
            reloaded.records[0]["transaction_id"],
            "TEST-REVENUE-006",
        )

        self.assertEqual(
            reloaded.records[0]["amount"],
            250.00,
        )


    def test_summary_excludes_unverified_real_records(self):
        self.tracker.records = [
            {
                "transaction_id": "VERIFIED-001",
                "amount": 100.0,
                "currency": "ZAR",
                "record_type": "real",
                "verified": True,
            },
            {
                "transaction_id": "UNVERIFIED-001",
                "amount": 900.0,
                "currency": "ZAR",
                "record_type": "real",
                "verified": False,
            },
        ]

        self.assertEqual(
            self.tracker.summary(),
            {"ZAR": 100.0},
        )

    def test_list_transactions_excludes_non_real_records_by_default(self):
        from contextlib import redirect_stdout
        from io import StringIO

        self.tracker.records = [
            {"transaction_id": "REAL-001", "source": "test_source",
             "amount": 100.0, "currency": "ZAR", "record_type": "real",
             "verified": True},
            {"transaction_id": "TEST-001", "source": "test_source",
             "amount": 50.0, "currency": "ZAR", "record_type": "test",
             "verified": True},
            {"transaction_id": "SIM-001", "source": "test_source",
             "amount": 25.0, "currency": "ZAR", "record_type": "simulation",
             "verified": True},
        ]

        output = StringIO()
        with redirect_stdout(output):
            self.tracker.list_transactions()

        report = output.getvalue()
        self.assertIn("REAL-001", report)
        self.assertNotIn("TEST-001", report)
        self.assertNotIn("SIM-001", report)

    def test_list_transactions_uses_accurate_heading(self):
        from contextlib import redirect_stdout
        from io import StringIO

        output = StringIO()
        with redirect_stdout(output):
            self.tracker.list_transactions()

        self.assertNotIn("VERIFIED REVENUE", output.getvalue())


if __name__ == "__main__":
    unittest.main()
