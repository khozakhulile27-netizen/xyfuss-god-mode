import json
import os
import tempfile
import unittest
from pathlib import Path

from core.opportunity_intelligence import OpportunityIntelligence
from core.approval_service import ApprovalService
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.work_hunter import WorkHunter
from core.evidence_engine import EvidenceEngine
from core.work_requirement_investigator import WorkRequirementInvestigator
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
            approvals_path = os.path.join(
                temp_dir,
                "approvals.json",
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

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Data Quality Contract",
                    "source": "test",
                    "url": "https://example.com/data-quality",
                    "description": (
                        "Clean and validate a CSV dataset. "
                        "Deliver a cleaned CSV file and a data quality report "
                        "by 30 September 2026. "
                        "The client requires validation before delivery."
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

            approval_request = hunter.request_candidate_promotion(
                candidate["candidate_id"]
            )

            self.assertIsInstance(approval_request, dict)
            self.assertEqual(
                approval_request["status"],
                "approval_required",
            )
            self.assertTrue(approval_request["approval_id"])

            original_approval_id = approval_request["approval_id"]
            approval = hunter.approval_service.get(original_approval_id)
            self.assertIsNotNone(approval)

            # An unexpired approval must not be renewed.
            not_expired = hunter.renew_expired_candidate_promotion(
                candidate["candidate_id"]
            )
            self.assertEqual(
                not_expired["status"],
                "approval_not_expired",
            )
            self.assertEqual(
                not_expired["approval_id"],
                original_approval_id,
            )

            # Expire only the temporary test approval.
            approval["expires_at"] = "2000-01-01T00:00:00+00:00"
            hunter.approval_service.save()

            renewed_request = hunter.renew_expired_candidate_promotion(
                candidate["candidate_id"]
            )
            self.assertEqual(renewed_request["status"], "approval_required")
            self.assertNotEqual(
                renewed_request["approval_id"],
                original_approval_id,
            )

            # Renewal requests approval; it must not approve or promote.
            self.assertEqual(
                hunter.approval_service.get(
                    renewed_request["approval_id"]
                )["status"],
                "awaiting_approval",
            )
            self.assertEqual(
                candidate["metadata"]["promotion_approval"]["approval_id"],
                renewed_request["approval_id"],
            )

            response = hunter.approval_service.respond(
                renewed_request["token"],
                "accept",
            )
            self.assertEqual(response["status"], "approved")
            self.assertTrue(response["approved"])

            result = hunter.register_opportunity(
                candidate["candidate_id"],
                approval_id=renewed_request["approval_id"],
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
                result["metadata"]["opportunity_type_classification"]["opportunity_type"],
                "freelance_project",
            )

            self.assertEqual(
                result["metadata"]["service_match"]["executor"],
                "data_job_orchestrator",
            )


    def test_unqualified_candidate_cannot_reach_approval_required(self):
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

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Unqualified Data Quality Work",
                    "source": "test",
                    "url": "https://example.com/unqualified-data-quality",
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
                            "claim": "Data quality work exists.",
                            "verification": "verified",
                            "confidence": "HIGH",
                        }
                    ],
                    "estimated_amount": 500,
                    "currency": "ZAR",
                    "category": "data",
                    "metadata": {
                        "qualification": {
                            "qualified": False,
                            "reason": "Current availability is not established.",
                        },
                        "requirement_specification": {
                            "requirement_evidence": [],
                            "unknowns": [],
                            "investigation_status": "needs_clarification",
                            "confidence": "partial",
                        },
                    },
                }
            )

            self.assertIn(
                "qualification",
                candidate,
            )

            self.assertFalse(
                candidate["qualification"]["qualified"]
            )

            self.assertNotEqual(
                candidate["next_action"],
                "approval_required",
            )

            self.assertEqual(
                candidate["next_action"],
                "hold",
            )

            persisted = json.loads(
                Path(candidates_path).read_text(
                    encoding="utf-8"
                )
            )

            persisted_candidate = next(
                item
                for item in persisted
                if item["candidate_id"]
                == candidate["candidate_id"]
            )

            self.assertFalse(
                persisted_candidate["qualification"]["qualified"]
            )

            self.assertEqual(
                persisted_candidate["next_action"],
                "hold",
            )


    def test_candidate_persists_requirement_investigation_fields(self):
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
                file_path=candidates_path,
            )

            requirement_specification = {
                "investigation_status": "needs_clarification",
                "confidence": "partial",
                "requirement_evidence": [
                    {
                        "requirement_id": "req_001",
                        "type": "TASK",
                        "status": "OBSERVED",
                        "statement": "Clean the spreadsheet",
                    }
                ],
                "unknowns": [
                    "Required deliverables are not explicitly specified.",
                    "Deadline is not explicitly specified.",
                ],
            }

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Spreadsheet Cleaning",
                    "source": "test",
                    "url": "https://example.com/spreadsheet-cleaning",
                    "description": "Clean a spreadsheet.",
                    "skills": [
                        "data_cleaning",
                        "data_validation",
                    ],
                    "evidence": [
                        {
                            "source": "test",
                            "claim": "Spreadsheet cleaning work exists.",
                            "verification": "verified",
                            "confidence": "HIGH",
                        }
                    ],
                    "metadata": {
                        "requirement_specification": requirement_specification,
                    },
                }
            )

            self.assertEqual(
                candidate["investigation_status"],
                "needs_clarification",
            )
            self.assertEqual(
                candidate["investigation_confidence"],
                "partial",
            )
            self.assertEqual(
                candidate["requirement_evidence"],
                requirement_specification["requirement_evidence"],
            )
            self.assertEqual(
                candidate["unknown_requirements"],
                requirement_specification["unknowns"],
            )
            self.assertEqual(
                candidate["metadata"]["requirement_specification"],
                requirement_specification,
            )

    def test_requirement_clarification_persists_json_safe_evidence(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            services_path = os.path.join(
                temp_dir,
                "work_services.json",
            )
            candidates_path = os.path.join(
                temp_dir,
                "work_candidates.json",
            )
            evidence_path = os.path.join(
                temp_dir,
                "evidence.json",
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

            evidence_engine = EvidenceEngine(
                file_path=evidence_path
            )

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=WorkServiceMatcher(registry),
                evidence_engine=evidence_engine,
                requirement_investigator=WorkRequirementInvestigator(),
                file_path=candidates_path,
            )

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Spreadsheet Cleaning",
                    "source": "test",
                    "url": "https://example.com/spreadsheet-cleaning",
                    "description": "Clean and validate a spreadsheet.",
                    "skills": [
                        "data_cleaning",
                        "data_validation",
                    ],
                    "evidence": [
                        {
                            "source": "test",
                            "claim": "Spreadsheet cleaning work exists.",
                            "verification": "verified",
                            "confidence": "HIGH",
                        }
                    ],
                    "metadata": {
                        "requirement_request": (
                            "Clean and validate a spreadsheet."
                        )
                    },
                }
            )

            updated = hunter.record_requirement_clarification(
                candidate_id=candidate["candidate_id"],
                clarification=(
                    "The client requires a cleaned CSV file "
                    "with duplicate rows removed."
                ),
            )

            self.assertIsInstance(updated, dict)
            self.assertEqual(
                len(updated["evidence"]),
                2,
            )
            self.assertEqual(
                updated["evidence"][-1]["classification"],
                "observation",
            )
            self.assertEqual(
                updated["evidence"][-1]["confidence"],
                "medium",
            )
            self.assertEqual(
                updated["evidence"][-1]["verification"],
                "unverified",
            )
            self.assertEqual(
                len(
                    updated["metadata"][
                        "requirement_clarifications"
                    ]
                ),
                1,
            )
            self.assertIsInstance(
                updated["metadata"][
                    "requirement_specification"
                ],
                dict,
            )
            self.assertNotEqual(
                updated["next_action"],
                "approval_required",
            )

            with open(candidates_path, "r", encoding="utf-8") as handle:
                persisted = json.load(handle)

            self.assertEqual(
                persisted[0]["candidate_id"],
                candidate["candidate_id"],
            )
            self.assertEqual(
                len(persisted[0]["evidence"]),
                2,
            )

    def test_boolean_approval_alone_cannot_promote_candidate(self):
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

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Data Quality Contract",
                    "source": "test",
                    "url": "https://example.com/data-quality",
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
                    },
                }
            )

            result = hunter.register_opportunity(
                candidate["candidate_id"],
                approved=True,
            )

            self.assertEqual(result["status"], "not_registered")
            self.assertEqual(
                result["reason"],
                "approval_id_required",
            )
    def test_promotion_approval_is_scoped_to_candidate(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            services_path = os.path.join(temp_dir, "work_services.json")
            candidates_path = os.path.join(
                temp_dir, "work_candidates.json"
            )
            opportunities_path = os.path.join(
                temp_dir, "opportunities.json"
            )
            approvals_path = os.path.join(temp_dir, "approvals.json")

            registry = WorkServiceRegistry(file_path=services_path)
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

            approval_service = ApprovalService(
                notification_service=None,
                audit_log=None,
                file_path=approvals_path,
            )

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=WorkServiceMatcher(registry),
                opportunity_intelligence=OpportunityIntelligence(
                    file_path=opportunities_path
                ),
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                approval_service=approval_service,
                file_path=candidates_path,
            )

            candidate_one = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Data Quality Contract One",
                    "source": "test",
                    "url": "https://example.com/data-quality-one",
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
                    },
                }
            )

            candidate_two = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Data Quality Contract Two",
                    "source": "test",
                    "url": "https://example.com/data-quality-two",
                    "description": "Clean and validate another CSV dataset.",
                    "skills": [
                        "data_cleaning",
                        "data_validation",
                        "data_quality",
                        "data_analysis",
                    ],
                    "evidence": [
                        {
                            "source": "test",
                            "claim": "Another data quality contract exists.",
                            "verification": "verified",
                            "confidence": "HIGH",
                        }
                    ],
                    "estimated_amount": 600,
                    "currency": "ZAR",
                    "category": "data",
                    "metadata": {
                        "qualification": {
                            "qualified": True,
                        },
                    },
                }
            )

            approval_request = hunter.request_candidate_promotion(
                candidate_one["candidate_id"]
            )

            approval = approval_service.get(
                approval_request["approval_id"]
            )
            self.assertIsNotNone(approval)

            response = approval_service.respond(
                approval_request["token"],
                "accept",
            )
            self.assertEqual(response["status"], "approved")
            self.assertTrue(response["approved"])

            result = hunter.register_opportunity(
                candidate_two["candidate_id"],
                approval_id=approval_request["approval_id"],
            )

            self.assertEqual(result["status"], "not_registered")
            self.assertEqual(
                result["reason"],
                "Approval opportunity scope does not match.",
            )
    def test_promotion_approval_cannot_be_reused(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            services_path = os.path.join(temp_dir, "work_services.json")
            candidates_path = os.path.join(
                temp_dir,
                "work_candidates.json",
            )
            opportunities_path = os.path.join(
                temp_dir,
                "opportunities.json",
            )
            approvals_path = os.path.join(temp_dir, "approvals.json")

            registry = WorkServiceRegistry(file_path=services_path)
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

            approval_service = ApprovalService(
                notification_service=None,
                audit_log=None,
                file_path=approvals_path,
            )

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=WorkServiceMatcher(registry),
                opportunity_intelligence=OpportunityIntelligence(
                    file_path=opportunities_path
                ),
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                approval_service=approval_service,
                file_path=candidates_path,
            )

            candidate = hunter.hunt_candidate(
                {
                    "lane": "xyfuss_capability",
                    "title": "Data Quality Contract",
                    "source": "test",
                    "url": "https://example.com/data-quality",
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
                    },
                }
            )

            approval_request = hunter.request_candidate_promotion(
                candidate["candidate_id"]
            )

            approval = approval_service.get(
                approval_request["approval_id"]
            )
            self.assertIsNotNone(approval)

            response = approval_service.respond(
                approval_request["token"],
                "accept",
            )
            self.assertEqual(response["status"], "approved")
            self.assertTrue(response["approved"])

            first_result = hunter.register_opportunity(
                candidate["candidate_id"],
                approval_id=approval_request["approval_id"],
            )

            self.assertEqual(first_result["status"], "discovered")

            persisted_opportunities = json.loads(
                Path(opportunities_path).read_text(encoding="utf-8")
            )
            registered_opportunity = next(
                item
                for item in persisted_opportunities
                if item["opportunity_id"] == first_result["opportunity_id"]
            )
            self.assertEqual(
                registered_opportunity["metadata"]["legitimacy_assessment"],
                candidate["legitimacy_assessment"],
            )

            second_result = hunter.register_opportunity(
                candidate["candidate_id"],
                approval_id=approval_request["approval_id"],
            )

            self.assertEqual(
                second_result["status"],
                "not_registered",
            )
            self.assertEqual(
                second_result["reason"],
                "Approval has already been consumed.",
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
            approvals_path = os.path.join(
                temp_dir,
                "approvals.json",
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
            approval_service = ApprovalService(
                file_path=approvals_path,
                notification_service=None,
            )

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=matcher,
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                approval_service=approval_service,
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
                    "metadata": {
                        "qualification": {
                            "qualified": True,
                        },
                    },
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
                "approval_required",
            )


            approval_request = hunter.request_candidate_promotion(
                candidate["candidate_id"]
            )

            self.assertEqual(
                approval_request["status"],
                "approval_required",
            )
            self.assertTrue(approval_request["approval_id"])
            self.assertTrue(approval_request["token"])

            approval = approval_service.get(
                approval_request["approval_id"]
            )

            self.assertIsNotNone(approval)
            self.assertEqual(
                approval["scope"],
                f"work_candidate:{candidate['candidate_id']}",
            )

            response = approval_service.respond(
                approval_request["token"],
                "accept",
            )

            self.assertEqual(response["status"], "approved")
            self.assertTrue(response["approved"])


    def test_temporally_unavailable_candidate_is_held(self):
        for availability in ("expired", "closed", "stale"):
            with self.subTest(availability=availability):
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

                    candidate = hunter.hunt_candidate(
                        {
                            "lane": "xyfuss_capability",
                            "title": "Data Quality Contract",
                            "source": "test",
                            "url": (
                                "https://example.com/"
                                f"data-quality-{availability}"
                            ),
                            "description": (
                                "Clean and validate a CSV dataset. "
                                "Deliver a cleaned CSV file and a "
                                "data quality report."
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
                                    "claim": (
                                        "Data quality contract exists."
                                    ),
                                    "verification": "verified",
                                    "confidence": "HIGH",
                                }
                            ],
                            "estimated_amount": 500,
                            "currency": "ZAR",
                            "category": "data",
                            "metadata": {
                                "current_availability": availability,
                            },
                        }
                    )

                    self.assertTrue(
                        candidate["service_match"]["match"]
                    )
                    self.assertEqual(
                        candidate["legitimacy_assessment"]["status"],
                        "pass",
                    )
                    self.assertEqual(
                        candidate["next_action"],
                        "hold",
                    )


    def test_similar_listings_are_flagged_without_removing_either(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = WorkServiceRegistry(
                file_path=os.path.join(temp_dir, "services.json")
            )
            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=WorkServiceMatcher(registry),
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                file_path=os.path.join(temp_dir, "candidates.json"),
            )

            description = (
                "Mozilla seeks a senior data analyst to analyse telemetry "
                "and browser engine data using SQL. The contractor will "
                "investigate datasets, validate results, and document findings."
            )

            first = hunter.hunt_candidate({
                "lane": "coding",
                "title": "Contract Senior Data Analyst",
                "source": "arbeitnow",
                "url": "https://example.com/jobs/data-analyst",
                "description": description,
                "metadata": {"company": "Mozilla"},
            })

            second = hunter.hunt_candidate({
                "lane": "coding",
                "title": "Contract Senior Data Analyst",
                "source": "arbeitnow",
                "url": "https://example.co.uk/jobs/data-analyst",
                "description": description + " ",
                "metadata": {"company": "Mozilla"},
            })

            self.assertEqual(
                second["duplicate_review"]["status"],
                "possible_duplicate",
            )
            self.assertEqual(second["next_action"], "hold")
            self.assertEqual(len(hunter.candidates), 2)
            self.assertEqual(
                {item["url"] for item in hunter.candidates},
                {
                    "https://example.com/jobs/data-analyst",
                    "https://example.co.uk/jobs/data-analyst",
                },
            )



    def test_duplicate_review_normalises_html_descriptions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = WorkServiceRegistry(
                file_path=os.path.join(temp_dir, "services.json")
            )
            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=WorkServiceMatcher(registry),
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                file_path=os.path.join(temp_dir, "candidates.json"),
            )

            first = hunter.hunt_candidate({
                "lane": "coding",
                "title": "Senior Data Analyst",
                "source": "arbeitnow",
                "url": "https://example.com/jobs/analyst",
                "description": (
                    "<p>Analyse telemetry &amp; browser engine data "
                    "using SQL.</p>"
                ),
                "metadata": {"company": "Mozilla"},
            })

            second = hunter.hunt_candidate({
                "lane": "coding",
                "title": "Senior Data Analyst",
                "source": "arbeitnow",
                "url": "https://example.co.uk/jobs/analyst",
                "description": (
                    "<div><p>Analyse telemetry & browser engine data "
                    "using SQL.</p></div>"
                ),
                "metadata": {"company": "Mozilla"},
            })

            self.assertEqual(
                second["duplicate_review"]["status"],
                "possible_duplicate",
            )
            self.assertEqual(second["next_action"], "hold")
            self.assertEqual(len(hunter.candidates), 2)


    def test_duplicate_review_reports_unknown_when_company_is_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = WorkServiceRegistry(
                file_path=os.path.join(temp_dir, "services.json")
            )
            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=WorkServiceMatcher(registry),
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                file_path=os.path.join(temp_dir, "candidates.json"),
            )

            candidate = hunter.hunt_candidate({
                "lane": "coding",
                "title": "Data Analyst",
                "source": "arbeitnow",
                "url": "https://example.com/jobs/data-analyst",
                "description": "Analyse and validate datasets.",
            })

            self.assertEqual(
                candidate["duplicate_review"]["status"],
                "not_checked",
            )
            self.assertEqual(
                candidate["duplicate_review"]["reason"],
                "insufficient_identity_fields",
            )


if __name__ == "__main__":
    unittest.main()
