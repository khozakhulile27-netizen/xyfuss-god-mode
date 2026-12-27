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

    def test_create_mission_is_idempotent_by_opportunity(self):
        first = self.orchestrator.create_mission("opp-idempotent", "coding")
        second = self.orchestrator.create_mission("opp-idempotent", "coding")
        self.assertEqual(first["mission_id"], second["mission_id"])
        self.assertEqual(len(self.orchestrator.missions), 1)

    def test_same_opportunity_cannot_create_a_second_lane_mission(self):
        self.orchestrator.create_mission("opp-lane-conflict", "coding")
        with self.assertRaisesRegex(ValueError, "different lane"):
            self.orchestrator.create_mission("opp-lane-conflict", "commerce")
        self.assertEqual(len(self.orchestrator.missions), 1)

    def test_corrupt_mission_store_is_preserved_and_not_overwritten(self):
        with open(self.mission_file, "w", encoding="utf-8") as handle:
            handle.write("{broken")
        damaged = open(self.mission_file, "rb").read()
        reloaded = AutonomousWorkOrchestrator(self.mission_file)
        with self.assertRaisesRegex(RuntimeError, "refusing to overwrite"):
            reloaded.create_mission("opp-after-corruption", "coding")
        with open(self.mission_file, "rb") as handle:
            self.assertEqual(handle.read(), damaged)

    def test_symlinked_mission_storage_is_rejected(self):
        import pathlib
        target = os.path.join(self.temp_dir.name, "outside.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write("[]")
        link = os.path.join(self.temp_dir.name, "linked-missions.json")
        try:
            pathlib.Path(link).symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable on this platform.")
        linked = AutonomousWorkOrchestrator(link)
        self.assertIsNotNone(linked.load_error)
        with self.assertRaisesRegex(RuntimeError, "symbolic link"):
            linked.create_mission("opp-symlink", "coding")
        with open(target, "r", encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "[]")

    def test_restart_moves_in_flight_mission_to_recovery_not_retry(self):
        mission = self.orchestrator.create_mission("opp-restart-recovery", "coding")
        self.orchestrator.transition(mission["mission_id"], "INVESTIGATING")
        self.orchestrator.transition(mission["mission_id"], "QUALIFIED")
        self.orchestrator.transition(mission["mission_id"], "MISSION_PREPARED")
        self.orchestrator.transition(mission["mission_id"], "APPROVAL_PENDING")
        self.orchestrator.transition(mission["mission_id"], "AUTHORIZED")
        self.orchestrator.transition(mission["mission_id"], "EXECUTING")

        restarted = AutonomousWorkOrchestrator(self.mission_file)
        recovered = restarted.get_mission(mission["mission_id"])
        self.assertEqual(recovered["state"], "RECOVERING")
        self.assertEqual(recovered["interrupted_state"], "EXECUTING")
        self.assertEqual(
            recovered["blocker"], "process_restart_requires_recovery_review"
        )
        self.assertEqual(recovered["attempt_count"], 0)
        self.assertIn("inspect execution", recovered["next_action"])

    def test_restart_during_payment_reconciliation_requires_provider_review(self):
        mission = self.orchestrator.create_mission(
            "opp-payment-recovery", "commerce"
        )
        for state in (
            "INVESTIGATING",
            "QUALIFIED",
            "MISSION_PREPARED",
            "APPROVAL_PENDING",
            "AUTHORIZED",
            "EXECUTING",
            "VERIFYING",
            "DELIVERED",
            "PAYMENT_DUE",
            "PAYMENT_PENDING",
            "PAYMENT_RECEIVED",
            "RECONCILING",
        ):
            self.orchestrator.transition(mission["mission_id"], state)

        restarted = AutonomousWorkOrchestrator(self.mission_file)
        recovered = restarted.get_mission(mission["mission_id"])
        self.assertEqual(recovered["state"], "RECOVERING")
        self.assertEqual(recovered["interrupted_state"], "RECONCILING")
        self.assertEqual(
            recovered["blocker"], "payment_reconciliation_requires_provider_review"
        )
        self.assertIn("trusted provider", recovered["next_action"])
        self.assertEqual(recovered["attempt_count"], 0)

    def test_failed_atomic_replace_preserves_existing_mission_file(self):
        import unittest.mock
        mission = self.orchestrator.create_mission("opp-atomic-save", "coding")
        with open(self.mission_file, "rb") as handle:
            before = handle.read()
        with unittest.mock.patch(
            "core.autonomous_work_orchestrator.os.replace",
            side_effect=OSError("simulated replace failure"),
        ):
            with self.assertRaisesRegex(OSError, "simulated replace failure"):
                self.orchestrator.transition(mission["mission_id"], "INVESTIGATING")
        with open(self.mission_file, "rb") as handle:
            self.assertEqual(handle.read(), before)
        self.assertEqual(mission["state"], "DISCOVERED")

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
