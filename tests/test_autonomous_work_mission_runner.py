import os
import tempfile
import unittest

from core.autonomous_work_mission_runner import (
    AutonomousWorkMissionRunner,
)
from core.autonomous_work_orchestrator import (
    AutonomousWorkOrchestrator,
)
from core.opportunity_intelligence import OpportunityIntelligence


class TestAutonomousWorkMissionRunner(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.opportunities_path = os.path.join(
            self.temp_dir.name,
            "opportunities.json",
        )
        self.missions_path = os.path.join(
            self.temp_dir.name,
            "autonomous_work_missions.json",
        )

        self.opportunity_intelligence = OpportunityIntelligence(
            file_path=self.opportunities_path,
        )

        self.orchestrator = AutonomousWorkOrchestrator(
            file_path=self.missions_path,
        )

        self.runner = AutonomousWorkMissionRunner(
            orchestrator=self.orchestrator,
            opportunity_intelligence=self.opportunity_intelligence,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_investigate_qualifies_supported_opportunity(self):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-runner-001",
            title="Data Quality Contract",
            source="test",
            description="Clean and validate a dataset.",
            url="https://example.com/data-quality",
            estimated_amount=500,
            currency="ZAR",
            category="data",
            evidence=[
                {
                    "source": "test",
                    "claim": "Data quality contract exists.",
                    "verification": "verified",
                    "confidence": "HIGH",
                }
            ],
            metadata={
                "requirement_specification": {
                    "investigation_status": "complete",
                    "confidence": "HIGH",
                }
            },
            skills=[
                "data_cleaning",
                "data_validation",
            ],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="xyfuss_capability",
            current_step="approved opportunity registered",
            next_action="investigate opportunity",
        )

        result = self.runner.investigate(
            mission["mission_id"],
        )

        self.assertEqual(result["status"], "qualified")
        self.assertEqual(result["mission"]["state"], "QUALIFIED")
        self.assertEqual(
            result["opportunity"]["status"],
            "qualified",
        )

        stored_mission = self.orchestrator.get_mission(
            mission["mission_id"],
        )
        self.assertEqual(
            stored_mission["state"],
            "QUALIFIED",
        )
        self.assertEqual(
            stored_mission["attempt_count"],
            1,
        )

    def test_investigate_blocks_insufficient_evidence(self):
        opportunity = self.opportunity_intelligence.register(
            opportunity_id="opp-runner-002",
            title="Incomplete Opportunity",
            source="test",
            description="Missing authoritative URL and evidence.",
            url="",
            estimated_amount=0,
            currency="ZAR",
            category="general",
            evidence=[],
        )

        mission = self.orchestrator.create_mission(
            opportunity_id=opportunity["opportunity_id"],
            lane="coding",
        )

        result = self.runner.investigate(
            mission["mission_id"],
        )

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["mission"]["state"], "BLOCKED")
        self.assertEqual(
            result["opportunity"]["status"],
            "discovered",
        )
        self.assertEqual(
            result["mission"]["blocker"],
            "insufficient_evidence",
        )
        self.assertEqual(
            result["mission"]["attempt_count"],
            1,
        )


if __name__ == "__main__":
    unittest.main()
