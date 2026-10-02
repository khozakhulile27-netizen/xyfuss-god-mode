import os
import tempfile
import unittest

from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator


class TestAutonomousWorkOrchestrator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.mission_file = os.path.join(
            self.temp_dir.name,
            "autonomous_work_missions.json",
        )
        self.orchestrator = AutonomousWorkOrchestrator(self.mission_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_mission(self):
        mission = self.orchestrator.create_mission(
            "opp-001",
            "coding",
            current_step="inspect",
            next_action="investigate",
        )

        self.assertTrue(mission["mission_id"].startswith("mission_"))
        self.assertEqual(mission["opportunity_id"], "opp-001")
        self.assertEqual(mission["lane"], "coding")
        self.assertEqual(mission["state"], "DISCOVERED")
        self.assertEqual(mission["attempt_count"], 0)

    def test_get_mission_by_opportunity(self):
        mission = self.orchestrator.create_mission(
            "opp-lookup-001",
            "coding",
        )

        found = self.orchestrator.get_mission_by_opportunity(
            "opp-lookup-001"
        )

        self.assertIsNotNone(found)
        self.assertEqual(
            found["mission_id"],
            mission["mission_id"],
        )

        self.assertIsNone(
            self.orchestrator.get_mission_by_opportunity(
                "opp-lookup-missing"
            )
        )

        self.assertIsNone(
            self.orchestrator.get_mission_by_opportunity("")
        )

    def test_persistence_and_reload(self):
        mission = self.orchestrator.create_mission(
            "opp-002",
            "commerce",
        )

        reloaded = AutonomousWorkOrchestrator(self.mission_file)
        stored = reloaded.get_mission(mission["mission_id"])

        self.assertIsNotNone(stored)
        self.assertEqual(stored["opportunity_id"], "opp-002")
        self.assertEqual(stored["lane"], "commerce")
        self.assertEqual(stored["state"], "DISCOVERED")

    def test_valid_transition(self):
        mission = self.orchestrator.create_mission(
            "opp-003",
            "xyfuss_capability",
        )

        updated = self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
            current_step="investigate",
            next_action="inspect evidence",
        )

        self.assertEqual(updated["state"], "INVESTIGATING")
        self.assertEqual(updated["current_step"], "investigate")
        self.assertEqual(updated["next_action"], "inspect evidence")

    def test_invalid_transition(self):
        mission = self.orchestrator.create_mission(
            "opp-004",
            "coding",
        )

        with self.assertRaises(ValueError):
            self.orchestrator.transition(
                mission["mission_id"],
                "PAYMENT_RECEIVED",
            )

    def test_terminal_state(self):
        mission = self.orchestrator.create_mission(
            "opp-005",
            "coding",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "CANCELLED",
        )

        stored = self.orchestrator.get_mission(mission["mission_id"])

        self.assertEqual(stored["state"], "CANCELLED")
        self.assertIsNotNone(stored["completed_at"])

        with self.assertRaises(ValueError):
            self.orchestrator.transition(
                mission["mission_id"],
                "INVESTIGATING",
            )

    def test_recovery_path(self):
        mission = self.orchestrator.create_mission(
            "opp-006",
            "coding",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )
        self.orchestrator.transition(
            mission["mission_id"],
            "FAILED",
        )
        recovered = self.orchestrator.transition(
            mission["mission_id"],
            "RECOVERING",
        )

        self.assertEqual(recovered["state"], "RECOVERING")

    def test_cancellation_path(self):
        mission = self.orchestrator.create_mission(
            "opp-007",
            "commerce",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )
        cancelled = self.orchestrator.transition(
            mission["mission_id"],
            "CANCELLED",
        )

        self.assertEqual(cancelled["state"], "CANCELLED")

    def test_invalid_lane(self):
        with self.assertRaises(ValueError):
            self.orchestrator.create_mission(
                "opp-008",
                "unknown_lane",
            )

    def test_malformed_mission(self):
        malformed = {
            "contract_version": "1.0",
            "mission_id": "mission-test",
            "opportunity_id": "opp-009",
            "lane": "coding",
            "state": "DISCOVERED",
        }

        with self.assertRaises(ValueError):
            self.orchestrator.validate_mission(malformed)

    def test_pause_and_resume_from_investigation(self):
        mission = self.orchestrator.create_mission(
            "opp-010",
            "coding",
        )

        self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )
        paused = self.orchestrator.transition(
            mission["mission_id"],
            "PAUSED",
        )
        self.assertEqual(paused["state"], "PAUSED")

        resumed = self.orchestrator.transition(
            mission["mission_id"],
            "INVESTIGATING",
        )

        self.assertEqual(resumed["state"], "INVESTIGATING")

    def test_attempt_counter_persistence(self):
        mission = self.orchestrator.create_mission(
            "opp-011",
            "coding",
        )

        updated = self.orchestrator.increment_attempt(
            mission["mission_id"],
        )

        self.assertEqual(updated["attempt_count"], 1)

        reloaded = AutonomousWorkOrchestrator(self.mission_file)
        stored = reloaded.get_mission(mission["mission_id"])

        self.assertEqual(stored["attempt_count"], 1)


if __name__ == "__main__":
    unittest.main()
