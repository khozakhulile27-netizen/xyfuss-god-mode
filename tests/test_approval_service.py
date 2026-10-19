import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from core.approval_service import ApprovalService


class TestApprovalService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.approval_service = ApprovalService(
            notification_service=None,
            audit_log=None,
            file_path=(
                self.temp_dir.name + "/approvals.json"
            ),
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_find_active_returns_matching_approval(self):
        approval = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-001",
            reason="Test promotion",
            risk="low",
            opportunity_id="candidate-001",
        )

        found = self.approval_service.find_active(
            "promote_work_candidate",
            "candidate-001",
        )

        self.assertIsNotNone(found)
        self.assertEqual(
            found["approval_id"],
            approval["approval_id"],
        )
        self.assertEqual(
            found["status"],
            "awaiting_approval",
        )

    def test_find_active_requires_exact_action_and_opportunity(self):
        self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-002",
            opportunity_id="candidate-002",
        )

        self.assertIsNone(
            self.approval_service.find_active(
                "execute_work",
                "candidate-002",
            )
        )

        self.assertIsNone(
            self.approval_service.find_active(
                "promote_work_candidate",
                "candidate-003",
            )
        )

    def test_find_active_ignores_resolved_approvals(self):
        approval = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-004",
            opportunity_id="candidate-004",
        )

        decision = self.approval_service.respond(
            approval["token"],
            "decline",
        )

        self.assertEqual(
            decision["status"],
            "declined",
        )

        self.assertIsNone(
            self.approval_service.find_active(
                "promote_work_candidate",
                "candidate-004",
            )
        )

    def test_find_active_ignores_expired_approval(self):
        approval = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-005",
            opportunity_id="candidate-005",
        )

        stored = self.approval_service.get(
            approval["approval_id"]
        )
        stored["expires_at"] = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        ).isoformat()
        self.approval_service.save()

        self.assertIsNone(
            self.approval_service.find_active(
                "promote_work_candidate",
                "candidate-005",
            )
        )

    def test_find_approved_returns_matching_approval(self):
        approval = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-008",
            opportunity_id="candidate-008",
        )

        decision = self.approval_service.respond(
            approval["token"],
            "accept",
        )

        self.assertEqual(decision["status"], "approved")

        found = self.approval_service.find_approved(
            "promote_work_candidate",
            "candidate-008",
        )

        self.assertIsNotNone(found)
        self.assertEqual(
            found["approval_id"],
            approval["approval_id"],
        )
        self.assertTrue(found["approved"])

    def test_find_approved_ignores_wrong_action_and_opportunity(self):
        approval = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-009",
            opportunity_id="candidate-009",
        )

        self.approval_service.respond(
            approval["token"],
            "accept",
        )

        self.assertIsNone(
            self.approval_service.find_approved(
                "execute_work",
                "candidate-009",
            )
        )

        self.assertIsNone(
            self.approval_service.find_approved(
                "promote_work_candidate",
                "candidate-010",
            )
        )

    def test_find_approved_ignores_declined_and_expired_approvals(self):
        declined = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-011",
            opportunity_id="candidate-011",
        )

        self.approval_service.respond(
            declined["token"],
            "decline",
        )

        self.assertIsNone(
            self.approval_service.find_approved(
                "promote_work_candidate",
                "candidate-011",
            )
        )

        expired = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-012",
            opportunity_id="candidate-012",
        )

        self.approval_service.respond(
            expired["token"],
            "accept",
        )

        stored = self.approval_service.get(
            expired["approval_id"]
        )
        stored["expires_at"] = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        ).isoformat()
        self.approval_service.save()

        self.assertIsNone(
            self.approval_service.find_approved(
                "promote_work_candidate",
                "candidate-012",
            )
        )

    def test_find_approved_can_find_any_matching_approved_opportunity(self):
        first = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-013",
            opportunity_id="candidate-013",
        )
        self.approval_service.respond(
            first["token"],
            "accept",
        )

        second = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-014",
            opportunity_id="candidate-014",
        )
        self.approval_service.respond(
            second["token"],
            "accept",
        )

        found = self.approval_service.find_approved(
            "promote_work_candidate",
        )

        self.assertIsNotNone(found)
        self.assertEqual(
            found["approval_id"],
            first["approval_id"],
        )

    def test_find_active_does_not_cross_match_candidates(self):
        first = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-006",
            opportunity_id="candidate-006",
        )

        second = self.approval_service.create_request(
            action="promote_work_candidate",
            scope="work_candidate:candidate-007",
            opportunity_id="candidate-007",
        )

        found = self.approval_service.find_active(
            "promote_work_candidate",
            "candidate-007",
        )

        self.assertEqual(
            found["approval_id"],
            second["approval_id"],
        )
        self.assertNotEqual(
            found["approval_id"],
            first["approval_id"],
        )

    def test_execute_work_approval_cannot_be_consumed_twice(self):
        approval = self.approval_service.create_request(
            action="execute_work",
            scope="Execute opportunity opp-replay-test",
            reason="Test execution approval replay protection",
            risk="low",
            opportunity_id="opp-replay-test",
        )

        decision = self.approval_service.respond(
            approval["token"],
            "accept",
        )
        self.assertEqual(decision["status"], "approved")

        first = self.approval_service.consume(
            approval["approval_id"],
            action="execute_work",
            opportunity_id="opp-replay-test",
        )
        self.assertTrue(first["consumed"])

        second = self.approval_service.consume(
            approval["approval_id"],
            action="execute_work",
            opportunity_id="opp-replay-test",
        )
        self.assertFalse(second["consumed"])
        self.assertEqual(
            second["reason"],
            "Approval has already been consumed.",
        )

        stored = self.approval_service.get(approval["approval_id"])
        self.assertEqual(stored["status"], "consumed")


if __name__ == "__main__":
    unittest.main()
