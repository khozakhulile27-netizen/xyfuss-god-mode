import os
import tempfile
import unittest

from core.opportunity_intelligence import OpportunityIntelligence
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.work_hunter import WorkHunter
from core.work_service_matcher import WorkServiceMatcher
from core.work_service_registry import WorkServiceRegistry


class TestWorkHunterOpportunityRegistration(unittest.TestCase):

    def test_approved_candidate_preserves_service_match(self):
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

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=matcher,
                opportunity_intelligence=opportunity_intelligence,
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                file_path=candidates_path,
            )

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Data Quality Contract",
                    "source": "test",
                    "url": "https://example.com/data-quality",
                    "description": (
                        "Clean and validate a CSV dataset."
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
                }
            )

            self.assertTrue(
                candidate["service_match"]["match"]
            )
            self.assertEqual(
                candidate["service_match"]["service"],
                "data_quality",
            )
            self.assertEqual(
                candidate["service_match"]["executor"],
                "data_job_orchestrator",
            )
            self.assertEqual(
                candidate["next_action"],
                "approval_required",
            )

            result = hunter.register_opportunity(
                candidate["candidate_id"],
                approved=True,
            )

            self.assertIsInstance(result, dict)
            self.assertEqual(
                result["status"],
                "discovered",
            )

            self.assertIn(
                "service_match",
                result["metadata"],
            )

            self.assertEqual(
                result["metadata"]["service_match"]["service"],
                "data_quality",
            )

            self.assertEqual(
                result["metadata"]["service_match"]["executor"],
                "data_job_orchestrator",
            )


    def test_unverified_candidate_is_held(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            services_path = os.path.join(
                temp_dir,
                "work_services.json",
            )
            candidates_path = os.path.join(
                temp_dir,
                "work_candidates.json",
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

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=matcher,
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                file_path=candidates_path,
            )

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Unverified Data Quality Contract",
                    "source": "test",
                    "url": "https://example.com/unverified",
                    "description": "Clean and validate a CSV dataset.",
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
                            "verification": "unverified",
                            "confidence": "LOW",
                        }
                    ],
                    "estimated_amount": 500,
                    "currency": "ZAR",
                    "category": "data",
                }
            )

            self.assertTrue(
                candidate["service_match"]["match"]
            )
            self.assertEqual(
                candidate["legitimacy_assessment"]["status"],
                "review",
            )
            self.assertEqual(
                candidate["next_action"],
                "hold",
            )


if __name__ == "__main__":
    unittest.main()
