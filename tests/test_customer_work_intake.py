import os
import tempfile
import unittest

from core.customer_intelligence import CustomerIntelligence
from core.customer_work_intake import CustomerWorkIntake
from core.opportunity_intelligence import OpportunityIntelligence
from core.work_requirement_investigator import WorkRequirementInvestigator


class FakeNotifications:

    def __init__(self):
        self.items = []

    def notify(self, title, message):
        self.items.append({
            "title": title,
            "message": message,
        })


class FakeAuditLog:
    def __init__(self):
        self.entries = []

    def record(self, event, category="system", data=None):
        self.entries.append({
            "event": event,
            "category": category,
            "data": data,
        })


class FakeApprovalService:
    def __init__(self):
        self.requests = []
        self.notifications = []

    def create_request(
        self,
        action,
        scope,
        reason="",
        risk="",
        opportunity_id="",
        metadata=None,
    ):
        approval = {
            "approval_id": "approval-test-001",
            "token": "secret-test-token",
            "action": action,
            "scope": scope,
            "reason": reason,
            "risk": risk,
            "opportunity_id": opportunity_id,
            "metadata": metadata or {},
        }
        self.requests.append(approval)
        return approval

    def notify_request(self, approval):
        self.notifications.append(approval)
        return True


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

        self.approval_service = FakeApprovalService()
        self.intake = CustomerWorkIntake(
            customer_intelligence=self.customer_intelligence,
            opportunity_intelligence=self.opportunity_intelligence,
            notifications=self.notifications,
            approval_service=self.approval_service,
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
        self.assertFalse(
            record["metadata"]["customer_delivery_authorization"]["authorized"]
        )

        self.assertEqual(
            len(self.notifications.items),
            1,
        )

    def test_customer_request_creates_owner_approval(self):
        result = self.intake.submit_request(
            request="Prepare a customer data quality report.",
            customer_name="Approval Test Customer",
            email="approval@example.test",
            estimated_amount=900,
        )

        self.assertEqual(result["status"], "received")
        self.assertEqual(result["approval_id"], "approval-test-001")
        self.assertTrue(result["approval_notified"])

        self.assertEqual(len(self.approval_service.requests), 1)
        approval = self.approval_service.requests[0]

        self.assertEqual(
            approval["action"],
            "accept_customer_work",
        )
        self.assertEqual(
            approval["opportunity_id"],
            result["opportunity_id"],
        )
        self.assertEqual(
            approval["scope"],
            (
                "Accept customer work opportunity "
                + result["opportunity_id"]
            ),
        )

        self.assertEqual(
            len(self.approval_service.notifications),
            1,
        )
        self.assertIs(
            self.approval_service.notifications[0],
            approval,
        )

        self.assertEqual(len(self.notifications.items), 1)

    def test_explicit_customer_delivery_consent_is_order_scoped(self):
        result = self.intake.submit_request(
            request="Prepare and email my completed spreadsheet.",
            customer_name="Consent Test Customer",
            email="consent@example.test",
            authorize_email_delivery=True,
        )
        opportunity = next(
            item
            for item in self.opportunity_intelligence.list_opportunities()
            if item.get("opportunity_id") == result["opportunity_id"]
        )
        consent = opportunity["metadata"]["customer_delivery_authorization"]
        self.assertIs(consent["authorized"], True)
        self.assertEqual(consent["opportunity_id"], result["opportunity_id"])
        self.assertEqual(consent["recipient_email"], "consent@example.test")
        self.assertTrue(consent["authorized_at"])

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


    def test_request_records_requirement_investigation_and_audit(self):
        audit_log = FakeAuditLog()
        intake = CustomerWorkIntake(
            customer_intelligence=self.customer_intelligence,
            opportunity_intelligence=self.opportunity_intelligence,
            notifications=self.notifications,
            approval_service=self.approval_service,
            requirement_investigator=WorkRequirementInvestigator(),
            audit_log=audit_log,
        )

        request = "Clean and validate my customer CSV."
        result = intake.submit_request(
            request=request,
            customer_name="Investigation Test Customer",
            email="investigation@example.test",
            estimated_amount=500,
        )

        self.assertIn(
            result["requirement_investigation_status"],
            ("needs_clarification", "sufficient_for_scope_review"),
        )

        opportunity = next(
            item
            for item in self.opportunity_intelligence.list_opportunities()
            if item.get("opportunity_id") == result["opportunity_id"]
        )
        investigation = opportunity["metadata"]["requirement_investigation"]

        self.assertEqual(investigation["original_request"], request)
        self.assertTrue(investigation["requirement_evidence"])
        self.assertEqual(
            investigation["investigation_status"],
            result["requirement_investigation_status"],
        )

        self.assertEqual(len(audit_log.entries), 1)
        audit_entry = audit_log.entries[0]
        self.assertEqual(
            audit_entry["event"],
            "Customer work requirements investigated",
        )
        self.assertEqual(
            audit_entry["category"],
            "customer_work_intake",
        )
        self.assertEqual(
            audit_entry["data"]["opportunity_id"],
            result["opportunity_id"],
        )
        self.assertEqual(
            audit_entry["data"]["investigation_status"],
            result["requirement_investigation_status"],
        )
        self.assertEqual(
            audit_entry["data"]["requirement_count"],
            len(investigation["requirement_evidence"]),
        )



if __name__ == "__main__":
    unittest.main()
