import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection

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


class FakeCommerceOpportunity:
    def qualify_opportunities(self):
        return []


class TestCustomerAssistEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.web_server import (
            ThreadingHTTPServer,
            XyfussOnlineHandler,
            WEB_KERNEL,
        )

        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            XyfussOnlineHandler,
        )

        cls.thread = threading.Thread(
            target=cls.server.serve_forever,
            daemon=True,
        )
        cls.thread.start()

        cls.host, cls.port = cls.server.server_address
        cls.kernel = WEB_KERNEL
        cls.registry = cls.kernel.registry

        cls.original_commerce_opportunity = cls.registry.get(
            "commerce_opportunity"
        )
        cls.original_customer_work_intake = cls.registry.get(
            "customer_work_intake"
        )

        cls.temp_dir = tempfile.TemporaryDirectory()

        customers_path = os.path.join(
            cls.temp_dir.name,
            "customers.json",
        )
        opportunities_path = os.path.join(
            cls.temp_dir.name,
            "opportunities.json",
        )

        cls.customer_intelligence = CustomerIntelligence(
            file_path=customers_path,
        )
        cls.opportunity_intelligence = OpportunityIntelligence(
            file_path=opportunities_path,
            customer_intelligence=cls.customer_intelligence,
        )
        cls.notifications = FakeNotifications()

        cls.customer_work_intake = CustomerWorkIntake(
            customer_intelligence=cls.customer_intelligence,
            opportunity_intelligence=cls.opportunity_intelligence,
            notifications=cls.notifications,
        )

        cls.registry.register(
            "commerce_opportunity",
            FakeCommerceOpportunity(),
        )
        cls.registry.register(
            "customer_work_intake",
            cls.customer_work_intake,
        )

    @classmethod
    def tearDownClass(cls):
        cls.registry.register(
            "commerce_opportunity",
            cls.original_commerce_opportunity,
        )
        cls.registry.register(
            "customer_work_intake",
            cls.original_customer_work_intake,
        )

        cls.temp_dir.cleanup()

        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _request(self, payload):
        connection = HTTPConnection(
            self.host,
            self.port,
            timeout=10,
        )

        body = json.dumps(payload).encode("utf-8")

        connection.request(
            "POST",
            "/customer/assist",
            body=body,
            headers={
                "Content-Type": "application/json",
                "Content-Length": str(len(body)),
            },
        )

        response = connection.getresponse()
        raw_body = response.read().decode("utf-8")
        connection.close()

        return response.status, json.loads(raw_body)

    def test_business_opportunity_request_is_read_only(self):
        status, body = self._request(
            {
                "request": "Find legitimate business opportunities."
            }
        )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "processed")
        self.assertEqual(
            body["capability"],
            "commerce_opportunity",
        )
        self.assertEqual(body["result"], [])

    def test_customer_work_request_requires_name_or_id(self):
        status, body = self._request(
            {
                "request": "I need help with data cleaning."
            }
        )

        self.assertEqual(status, 400)
        self.assertEqual(body["status"], "rejected")
        self.assertEqual(
            body["error"],
            "Customer name or customer ID is required.",
        )

    def test_non_object_json_payload_is_rejected(self):
        status, body = self._request(["not", "an", "object"])

        self.assertEqual(status, 400)
        self.assertEqual(
            body["error"],
            "Request body must be a JSON object",
        )

    def test_public_customer_id_cannot_select_an_existing_customer(self):
        existing = self.customer_intelligence.register_customer(
            customer_id="CUS-EXISTING-PRIVATE",
            name="Existing Customer",
        )

        status, body = self._request(
            {
                "request": "I need help cleaning a dataset.",
                "customer_id": existing["customer_id"],
                "customer_name": "New Public Customer",
                "estimated_amount": 999999,
                "currency": "USD",
                "category": "owner_only",
            }
        )

        self.assertEqual(status, 200)
        new_customer_id = body["result"]["customer_id"]
        self.assertNotEqual(new_customer_id, existing["customer_id"])
        self.assertEqual(
            self.customer_intelligence.get_customer(
                existing["customer_id"]
            )["name"],
            "Existing Customer",
        )
        opportunities = self.opportunity_intelligence.list_opportunities()
        opportunity = next(
            item
            for item in opportunities
            if item["opportunity_id"] == body["result"]["opportunity_id"]
        )
        self.assertEqual(opportunity["customer_id"], new_customer_id)
        self.assertEqual(opportunity["estimated_amount"], 0)
        self.assertEqual(opportunity["currency"], "ZAR")
        self.assertEqual(opportunity["category"], "customer_work")

    def test_customer_can_explicitly_authorise_delivery_email(self):
        status, body = self._request(
            {
                "request": "Prepare a cleaned CSV and email it to me.",
                "customer_name": "Consent Customer",
                "email": "consent@example.com",
                "authorize_email_delivery": True,
            }
        )
        self.assertEqual(status, 200)
        opportunity = next(
            item for item in self.opportunity_intelligence.list_opportunities()
            if item["opportunity_id"] == body["result"]["opportunity_id"]
        )
        consent = opportunity["metadata"]["customer_delivery_authorization"]
        self.assertIs(consent["authorized"], True)
        self.assertEqual(consent["recipient_email"], "consent@example.com")
        self.assertEqual(consent["opportunity_id"], opportunity["opportunity_id"])

    def test_customer_delivery_consent_must_be_boolean(self):
        status, body = self._request(
            {
                "request": "Prepare a cleaned CSV.",
                "customer_name": "Invalid Consent Customer",
                "authorize_email_delivery": "yes",
            }
        )
        self.assertEqual(status, 400)
        self.assertEqual(
            body["error"],
            "authorize_email_delivery must be true or false",
        )

    def test_public_contact_fields_must_be_bounded_text(self):
        status, body = self._request(
            {
                "request": "I need help cleaning a dataset.",
                "customer_name": "Test Customer",
                "email": 12345,
            }
        )

        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "email must be text")

    def test_customer_work_request_is_received_for_owner_review(self):
        status, body = self._request(
            {
                "request": "I need help cleaning a dataset.",
                "customer_name": "Test Customer",
                "email": "test@example.com",
                "phone": "+27000000000",
                "company": "Test Company",
            }
        )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "received")
        self.assertEqual(
            body["operation"],
            "customer_work_intake",
        )

        result = body["result"]

        self.assertEqual(
            result["intake_status"],
            "awaiting_owner_review",
        )
        self.assertTrue(result["requires_owner_approval"])
        opportunity = next(
            item for item in self.opportunity_intelligence.list_opportunities()
            if item["opportunity_id"] == result["opportunity_id"]
        )
        self.assertFalse(
            opportunity["metadata"]["customer_delivery_authorization"]["authorized"]
        )
        self.assertIn("customer_id", result)
        self.assertIn("opportunity_id", result)

        customer = self.customer_intelligence.get_customer(
            result["customer_id"]
        )
        self.assertIsNotNone(customer)

        opportunities = (
            self.opportunity_intelligence.list_opportunities()
        )
        matching_opportunities = [
            item for item in opportunities
            if item["opportunity_id"] == result["opportunity_id"]
        ]
        self.assertEqual(len(matching_opportunities), 1)


if __name__ == "__main__":
    unittest.main()
