import unittest
from core.intelligence_orchestrator import IntelligenceOrchestrator


class TestRepairOrchestrator(unittest.TestCase):

    def setUp(self):
        self.orchestrator = IntelligenceOrchestrator(
            project_path="."
        )

    def test_repair_lifecycle_through_orchestrator(self):
        proposal = self.orchestrator.prepare_repair(
            problem="Test repair integration",
            target_file="core/repair_engine.py",
            proposed_change="No actual file modification",
            reason="Integration test",
        )

        self.assertEqual(
            proposal["status"],
            "PROPOSED",
        )

        status = self.orchestrator.status()

        self.assertTrue(
            status["components"]["repair_engine"]["state"]["prepared"]
        )

        self.assertFalse(
            status["components"]["repair_engine"]["state"]["approved"]
        )

        with self.assertRaises(PermissionError):
            self.orchestrator.record_repair_execution(
                {
                    "success": True,
                    "test": True,
                    "message": "Must not execute before approval",
                }
            )

        approved = self.orchestrator.approve_repair()

        self.assertEqual(
            approved["status"],
            "APPROVED",
        )

        executed = self.orchestrator.record_repair_execution(
            {
                "success": True,
                "test": True,
                "message": "Simulated execution",
            }
        )

        self.assertEqual(
            executed["status"],
            "EXECUTED",
        )

        verified = self.orchestrator.verify_repair(
            {
                "success": True,
                "test": True,
                "message": "Simulated verification",
            }
        )

        self.assertEqual(
            verified["status"],
            "VERIFIED",
        )

        final_status = self.orchestrator.status()

        repair_state = final_status[
            "components"
        ][
            "repair_engine"
        ][
            "state"
        ]

        self.assertTrue(repair_state["prepared"])
        self.assertTrue(repair_state["approved"])
        self.assertTrue(repair_state["executed"])
        self.assertTrue(repair_state["verified"])

        audit = self.orchestrator.repair_engine.audit()

        self.assertEqual(
            len(audit),
            4,
        )

        self.assertEqual(
            audit[0]["event"],
            "REPAIR_PROPOSED",
        )

        self.assertEqual(
            audit[0]["data"]["status"],
            "PROPOSED",
        )

        self.assertEqual(
            audit[1]["event"],
            "REPAIR_APPROVED",
        )

        self.assertEqual(
            audit[1]["data"]["status"],
            "APPROVED",
        )

        self.assertEqual(
            audit[2]["event"],
            "REPAIR_EXECUTED",
        )

        self.assertEqual(
            audit[2]["data"]["status"],
            "EXECUTED",
        )

        self.assertEqual(
            audit[3]["event"],
            "REPAIR_VERIFIED",
        )

        self.assertEqual(
            audit[3]["data"]["status"],
            "VERIFIED",
        )


if __name__ == "__main__":
    unittest.main()
