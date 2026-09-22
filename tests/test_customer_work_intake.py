import os
import tempfile
import unittest

from core.customer_intelligence import CustomerIntelligence
from core.customer_work_intake import CustomerWorkIntake
from core.opportunity_intelligence import OpportunityIntelligence


class FakeNotifications:

    def __init__(self):
        self.items = []

    def notify(self, title, message):
        self.items.append({
            "title": title,
            "message": message,
        })


class TestCustomerWorkIntake(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        customers_path = os.path.join(
            self.temp_dir.name,
            "customers.json",
        )

        opportunities_path = os.path.join(
            self.temp_dir.name,
            "opportunities.json",
        )

        self.customer_intelligence = CustomerIntelligence(
            file_path=customers_path,
        )

        self.opportunity_intelligence = OpportunityIntelligence(
            file_path=opportunities_path,
            customer_intelligence=self.customer_intelligence,
        )

        self.notifications = FakeNotifications()

        self.intake = CustomerWorkIntake(
            customer_intelligence=self.customer_intelligence,
            opportunity_intelligence=self.opportunity_intelligence,
            notifications=self.notifications,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_new_customer_request_creates_prospect_and_opportunity(self):
        result = self.intake.submit_request(
            request="Clean and validate my customer CSV.",
            customer_name="Test Customer",
            email="customer@example.test",
            estimated_amount=750,
            skills=[
                "data_cleaning",
                "data_validation",
            ],
        )

        self.assertEqual(
            result["status"],
            "received",
        )

        self.assertTrue(
            result["requires_owner_approval"]
        )

        self.assertEqual(
            result["intake_status"],
            "awaiting_owner_review",
        )

        customer = self.customer_intelligence.get_customer(
            result["customer_id"]
        )

        self.assertIsNotNone(customer)

        self.assertEqual(
            customer["name"],
            "Test Customer",
        )

        self.assertEqual(
            customer["relationship"]["status"],
            "prospect",
        )

        opportunities = (
            self.opportunity_intelligence.list_opportunities()
        )

        opportunity = [
            item
            for item in opportunities
            if item.get("customer_id")
            == result["customer_id"]
        ]

        self.assertEqual(
            len(opportunity),
            1,
        )

        record = opportunity[0]

        self.assertEqual(
            record["opportunity_id"],
            result["opportunity_id"],
        )

        self.assertEqual(
            record["status"],
            "discovered",
        )

        self.assertEqual(
            record["customer_id"],
            result["customer_id"],
        )

        self.assertEqual(
            record["metadata"]["customer_work_request"],
            "Clean and validate my customer CSV.",
        )

        self.assertEqual(
            len(self.notifications.items),
            1,
        )

    def test_existing_customer_can_submit_request(self):
        customer = (
            self.customer_intelligence.register_customer(
                customer_id="CUS-EXISTING-001",
                name="Existing Customer",
                email="existing@example.test",
            )
        )

        self.assertIsNot(
            customer,
            False,
        )

        result = self.intake.submit_request(
            request="Build a small data analysis report.",
            customer_id="CUS-EXISTING-001",
            estimated_amount=500,
        )

        self.assertEqual(
            result["customer_id"],
            "CUS-EXISTING-001",
        )

        customers = (
            self.customer_intelligence.list_customers()
        )

        self.assertEqual(
            len(customers),
            1,
        )

        opportunities = (
            self.opportunity_intelligence.list_opportunities()
        )

        self.assertEqual(
            len(opportunities),
            1,
        )

        self.assertEqual(
            opportunities[0]["customer_id"],
            "CUS-EXISTING-001",
        )

    def test_missing_customer_identity_is_rejected(self):
        with self.assertRaises(ValueError):
            self.intake.submit_request(
                request="I need some coding work done."
            )

    def test_unknown_customer_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.intake.submit_request(
                request="I need some coding work done.",
                customer_id="CUS-MISSING-001",
            )


if __name__ == "__main__":
    unittest.main()
