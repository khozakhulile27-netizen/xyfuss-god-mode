import os
import tempfile
import unittest
from unittest.mock import patch

from core.order_store import OrderStore

from core.event_bus import EventBus
from core.opportunity_intelligence import OpportunityIntelligence
from core.payment_gateway import PaymentGateway
from core.customer_intelligence import CustomerIntelligence
from core.project_registry import ProjectRegistry
from tasks.task_manager import TaskManager
from core.revenue_tracker import RevenueTracker


class TestPaymentOpportunityIntegration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.orders_path = os.path.join(
            self.temp_dir.name,
            "orders.json",
        )
        self.order_store = OrderStore(
            file_path=self.orders_path,
        )

        self.revenue_path = os.path.join(
            self.temp_dir.name,
            "revenue.json",
        )

        self.opportunities_path = os.path.join(
            self.temp_dir.name,
            "opportunities.json",
        )

        self.customers_path = os.path.join(
            self.temp_dir.name,
            "customers.json",
        )

        self.customer_intelligence = CustomerIntelligence(
            file_path=self.customers_path,
        )

        self.event_bus = EventBus()

        self.revenue_tracker = RevenueTracker(
            file_path=self.revenue_path,
            event_bus=self.event_bus,
        )

        self.projects_path = os.path.join(
            self.temp_dir.name,
            "projects.json",
        )

        self.tasks_path = os.path.join(
            self.temp_dir.name,
            "tasks.json",
        )

        self.project_registry = ProjectRegistry(
            file_path=self.projects_path,
        )

        # Wire the existing Customer → Project connection.
        self.project_registry.customer_intelligence = (
            self.customer_intelligence
        )

        self.task_manager = TaskManager(
            filename=self.tasks_path,
        )

        self.opportunity_intelligence = OpportunityIntelligence(
            file_path=self.opportunities_path,
            revenue_tracker=self.revenue_tracker,
            customer_intelligence=self.customer_intelligence,
            project_registry=self.project_registry,
            task_manager=self.task_manager,
        )

        self.payment_gateway = PaymentGateway(
            revenue_tracker=self.revenue_tracker,
            event_bus=self.event_bus,
            order_store=self.order_store,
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


    def test_accept_opportunity_connects_customer_project_and_task(self):

        project_path = os.path.join(
            self.temp_dir.name,
            "projects.json",
        )

        project_registry = ProjectRegistry(
            file_path=project_path,
        )

        # Wire the existing Customer → Project connection.
        project_registry.customer_intelligence = (
            self.customer_intelligence
        )

        customer = self.customer_intelligence.register_customer(
            customer_id="TEST-CUSTOMER-002",
            name="Task Integration Customer",
        )

        self.assertIsNot(customer, False)

        project = project_registry.register_project(
            project_id="TEST-PROJECT-001",
            customer_id="TEST-CUSTOMER-002",
            name="Task Integration Project",
        )

        self.assertIsNot(project, False)

        opportunity = self.opportunity_intelligence.register(
            opportunity_id="TEST-OPP-002",
            title="Customer Project Task Opportunity",
            source="integration_test",
            estimated_amount=750.00,
            customer_id="TEST-CUSTOMER-002",
        )

        self.assertIsNot(opportunity, False)

        # Connect the existing ProjectRegistry BEFORE
        # linking the opportunity to the project.
        self.opportunity_intelligence.project_registry = (
            project_registry
        )

        linked = self.opportunity_intelligence.link_project(
            "TEST-OPP-002",
            "TEST-PROJECT-001",
        )

        self.assertIsNotNone(linked)

        accepted = self.opportunity_intelligence.accept_opportunity(
            "TEST-OPP-002",
        )

        self.assertIsNotNone(accepted)

        self.assertEqual(
            accepted["status"],
            "accepted",
        )

        self.assertIn(
            "task_link",
            accepted,
        )

        task_id = accepted["task_link"]["task_id"]

        project_after = project_registry.get_project(
            "TEST-PROJECT-001"
        )

        self.assertIsNotNone(project_after)

        self.assertIn(
            task_id,
            [
                link.get("task_id")
                for link in project_after.get(
                    "task_links",
                    [],
                )
            ],
        )

        customer_after = (
            self.customer_intelligence.get_customer(
                "TEST-CUSTOMER-002"
            )
        )

        self.assertIsNotNone(customer_after)

        self.assertIn(
            accepted["task_link"]["task_title"],
            customer_after.get(
                "tasks",
                [],
            ),
        )


    def test_verified_payment_marks_opportunity_paid(self):

        customer = self.customer_intelligence.register_customer(
            customer_id="TEST-CUSTOMER-001",
            name="Integration Test Customer",
        )

        self.assertIsNot(customer, False)

        opportunity = self.opportunity_intelligence.register(
            opportunity_id="TEST-OPP-001",
            title="Integration Test Opportunity",
            source="integration_test",
            estimated_amount=500.00,
            customer_id="TEST-CUSTOMER-001",
        )

        self.assertIsNot(opportunity, False)

        accepted = self.opportunity_intelligence.update_status(
            "TEST-OPP-001",
            "accepted",
        )
        self.assertIsNotNone(accepted)

        delivered = self.opportunity_intelligence.update_status(
            "TEST-OPP-001",
            "delivered",
        )
        self.assertIsNotNone(delivered)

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

        transaction_id = "TEST-OPPORTUNITY-TXN-001"
        event = {
            "id": "evt_opportunity_integration_001",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_opportunity_integration_001",
                    "payment_intent": transaction_id,
                    "payment_status": "paid",
                    "metadata": {
                        "xyfuss_order_id": order["order_id"],
                    },
                    "amount_total": 50000,
                    "currency": "zar",
                }
            },
        }

        with patch.object(
            self.payment_gateway,
            "verify_webhook",
            return_value=event,
        ):
            webhook_result = self.payment_gateway.process_webhook(
                payload=b"controlled opportunity integration fixture",
                signature="controlled-test-signature",
            )

        self.assertTrue(webhook_result["handled"])
        self.assertTrue(webhook_result["work_authorized"])
        paid_order = webhook_result["order"]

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

        customer = self.customer_intelligence.get_customer(
            "TEST-CUSTOMER-001"
        )

        self.assertIsNotNone(customer)

        self.assertIn(
            "TEST-OPPORTUNITY-TXN-001",
            customer["payments"],
        )


if __name__ == "__main__":
    unittest.main()
