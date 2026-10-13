import os
import tempfile
import unittest

from core.approval_service import ApprovalService
from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator
from core.opportunity_intelligence import OpportunityIntelligence
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.work_hunter import WorkHunter
from core.work_service_matcher import WorkServiceMatcher
from core.work_service_registry import WorkServiceRegistry


class TestAutonomousWorkOpportunityIntegration(unittest.TestCase):

    def test_registered_opportunity_creates_autonomous_mission(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            services_path = os.path.join(
                temp_dir,
                "work_services.json",
            )
            candidates_path = os.path.join(
                temp_dir,
                "work_candidates.json",
            )
            opportunities_path = os.path.join(
                temp_dir,
                "opportunities.json",
            )
            approvals_path = os.path.join(
                temp_dir,
                "approvals.json",
            )
            missions_path = os.path.join(
                temp_dir,
                "autonomous_work_missions.json",
            )

            registry = WorkServiceRegistry(
                file_path=services_path
            )
            registry.register(
                name="data_quality",
                category="data",
                description="Data quality work",
                capability="data_intelligence",
                executor="data_job_orchestrator",
                inputs=["CSV or JSON dataset"],
                deliverables=[
                    "cleaned dataset",
                    "data quality report",
                ],
                verification=[
                    "validation",
                    "quality scoring",
                    "anomaly detection",
                ],
                risk_level="low",
                autonomy="approval_required",
                matching_skills=[
                    "data_cleaning",
                    "data_validation",
                    "data_quality",
                    "data_analysis",
                ],
            )

            matcher = WorkServiceMatcher(registry)

            opportunity_intelligence = OpportunityIntelligence(
                file_path=opportunities_path
            )

            approval_service = ApprovalService(
                notification_service=None,
                audit_log=None,
                file_path=approvals_path,
            )

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=matcher,
                opportunity_intelligence=opportunity_intelligence,
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                approval_service=approval_service,
                file_path=candidates_path,
            )

            orchestrator = AutonomousWorkOrchestrator(
                file_path=missions_path
            )

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Data Quality Contract",
                    "source": "test",
                    "url": "https://example.com/data-quality",
                    "description": (
                        "Clean and validate a CSV dataset. "
                        "Deliver a cleaned CSV file and a data quality "
                        "report."
                    ),
                    "skills": [
                        "data_cleaning",
                        "data_validation",
                        "data_quality",
                        "data_analysis",
                    ],
                    "evidence": [
                        {
                            "source": "test",
                            "claim": "Data quality contract exists.",
                            "verification": "verified",
                            "confidence": "HIGH",
                        }
                    ],
                    "estimated_amount": 500,
                    "currency": "ZAR",
                    "category": "data",
                    "metadata": {
                        "qualification": {
                            "qualified": True,
                        },
                        "opportunity_type_classification": {
                            "opportunity_type": "freelance_project",
                            "confidence": "medium",
                        },
                    },
                }
            )

            self.assertEqual(
                candidate["next_action"],
                "approval_required",
            )

            promotion = hunter.request_candidate_promotion(
                candidate["candidate_id"]
            )

            self.assertEqual(
                promotion["status"],
                "approval_required",
            )

            decision = approval_service.respond(
                promotion["token"],
                "accept",
            )

            self.assertEqual(
                decision["status"],
                "approved",
            )

            registration = hunter.register_opportunity(
                candidate["candidate_id"],
                approval_id=promotion["approval_id"],
            )

            self.assertEqual(
                registration["status"],
                "discovered",
            )

            opportunity_id = registration["opportunity_id"]

            mission = orchestrator.create_mission(
                opportunity_id=opportunity_id,
                lane=registration["metadata"]["work_hunter_lane"],
                current_step="investigate",
                next_action="investigate opportunity",
            )

            self.assertEqual(
                mission["opportunity_id"],
                opportunity_id,
            )
            self.assertEqual(
                mission["lane"],
                "xyfuss_capability",
            )
            self.assertEqual(
                mission["state"],
                "DISCOVERED",
            )

            stored_opportunity = next(
                item
                for item in opportunity_intelligence.list_opportunities()
                if item.get("opportunity_id") == opportunity_id
            )

            self.assertEqual(
                stored_opportunity["status"],
                "discovered",
            )


if __name__ == "__main__":
    unittest.main()
