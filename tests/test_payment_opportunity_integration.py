import os
import tempfile
import unittest

from core.event_bus import EventBus
from core.opportunity_intelligence import OpportunityIntelligence
from core.payment_gateway import PaymentGateway
from core.revenue_tracker import RevenueTracker


class TestPaymentOpportunityIntegration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.revenue_path = os.path.join(
            self.temp_dir.name,
            "revenue.json",
        )

        self.opportunities_path = os.path.join(
            self.temp_dir.name,
            "opportunities.json",
        )

        self.event_bus = EventBus()

        self.revenue_tracker = RevenueTracker(
            file_path=self.revenue_path,
            event_bus=self.event_bus,
        )

        self.opportunity_intelligence = OpportunityIntelligence(
            file_path=self.opportunities_path,
            revenue_tracker=self.revenue_tracker,
        )

        self.payment_gateway = PaymentGateway(
            revenue_tracker=self.revenue_tracker,
            event_bus=self.event_bus,
        )

        # This reproduces the important kernel wiring:
        self.event_bus.subscribe_all(
            self._handle_event
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _handle_event(self, event_name, data):
        if event_name == "payment_verified":
            self.opportunity_intelligence.handle_payment_verified(
                data
            )

    def test_verified_payment_marks_opportunity_paid(self):

        opportunity = self.opportunity_intelligence.register(
            opportunity_id="TEST-OPP-001",
            title="Integration Test Opportunity",
            source="integration_test",
            estimated_amount=500.00,
        )

        self.assertIsNot(opportunity, False)

        order = self.payment_gateway.create_order(
            title="Integration Test Order",
            amount=500.00,
            customer_reference="TEST-CUSTOMER",
            metadata={
                "opportunity_id": "TEST-OPP-001",
            },
        )

        self.assertEqual(
            order["status"],
            "created",
        )

        paid_order = self.payment_gateway.confirm_payment(
            order=order,
            transaction_id="TEST-OPPORTUNITY-TXN-001",
            evidence=[
                "integration_test_verified_payment",
            ],
        )

        self.assertEqual(
            paid_order["status"],
            "paid",
        )

        opportunities = (
            self.opportunity_intelligence.list_opportunities()
        )

        self.assertEqual(
            len(opportunities),
            1,
        )

        updated_opportunity = opportunities[0]

        self.assertEqual(
            updated_opportunity["opportunity_id"],
            "TEST-OPP-001",
        )

        self.assertEqual(
            updated_opportunity["status"],
            "paid",
        )

        self.assertEqual(
            updated_opportunity["payment_link"]["transaction_id"],
            "TEST-OPPORTUNITY-TXN-001",
        )

        self.assertTrue(
            self.revenue_tracker.exists(
                "TEST-OPPORTUNITY-TXN-001"
            )
        )


if __name__ == "__main__":
    unittest.main()
