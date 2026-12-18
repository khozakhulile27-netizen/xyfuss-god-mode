import csv
import json
import os
import tempfile
import getpass
import unittest
from pathlib import Path

from core.approval_service import ApprovalService
from core.client_requirement_verifier import ClientRequirementVerifier
from core.data_anomaly_detector import DataAnomalyDetector
from core.data_cleaner import DataCleaner
from core.data_job_orchestrator import DataJobOrchestrator
from core.data_profiler import DataProfiler
from core.data_validator import DataValidator
from core.evidence_engine import EvidenceEngine
from core.memory import Memory
from core.notification_service import NotificationService
from core.opportunity_intelligence import OpportunityIntelligence
from core.work_delivery_verifier import WorkDeliveryVerifier
from core.work_execution_coordinator import WorkExecutionCoordinator
from core.work_lifecycle_coordinator import WorkLifecycleCoordinator
from core.work_service_registry import WorkServiceRegistry


class FakeAuditLog:
    def __init__(self):
        self.events = []

    def record(self, event, category=None, data=None):
        self.events.append(
            {
                "event": event,
                "category": category,
                "data": data,
            }
        )


class FakeServiceRegistry:
    def __init__(self, executor):
        self.executor = executor

    def get(self, name):
        if name == "data_job_orchestrator":
            return self.executor
        return None


class FakeRuntimeAuthorization:
    def __init__(self):
        self.created = []
        self.consumed = []

    def create(self, **kwargs):
        authorization = {
            "authorization_id": "runtime_test_authorization",
            "token": "runtime_test_token",
            "opportunity_id": kwargs["opportunity_id"],
            "action": kwargs["action"],
            "service": kwargs["service"],
            "executor": kwargs["executor"],
            "inputs": kwargs["inputs"],
            "risk_level": kwargs["risk_level"],
        }
        self.created.append(authorization)
        return authorization

    def consume(self, authorization_id):
        self.consumed.append(authorization_id)
        return {
            "consumed": True,
            "authorization_id": authorization_id,
        }

    def authorize(self, **kwargs):
        return {
            "authorized": True,
            "authorization_id": "runtime_test_authorization",
            "opportunity_id": kwargs["opportunity_id"],
        }


class TestWorkEndToEndIntegration(unittest.TestCase):
    def test_approved_capability_work_reaches_verified_learning(self):
        if os.environ.get("XYFUSS_RUN_REAL_EMAIL_TEST") != "1":
            self.skipTest(
                "Real email integration test requires "
                "XYFUSS_RUN_REAL_EMAIL_TEST=1."
            )

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            approval_path = root / "approvals.json"
            evidence_path = root / "evidence.json"
            memory_path = root / "memory.json"
            opportunity_path = root / "opportunities.json"
            audit_log = FakeAuditLog()

            source_path = root / "source.csv"
            output_path = root / "cleaned.csv"
            report_path = root / "quality_report.json"

            with source_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["name", "value"])
                writer.writerow(["Alpha", "10"])
                writer.writerow(["Alpha", "10"])
                writer.writerow(["Beta", "20"])

            approval_service = ApprovalService(
                file_path=str(approval_path),
                audit_log=audit_log,
                notification_service=NotificationService(
                    file_path=str(root / "notifications.json"),
                ),
            )

            evidence_engine = EvidenceEngine(
                file_path=str(evidence_path),
            )

            memory = Memory(file_path=str(memory_path))

            opportunity_intelligence = OpportunityIntelligence(
                file_path=str(opportunity_path),
                audit_log=audit_log,
            )

            profiler = DataProfiler()
            cleaner = DataCleaner()
            validator = DataValidator()
            anomaly_detector = DataAnomalyDetector()

            data_job_orchestrator = DataJobOrchestrator(
                profiler=profiler,
                cleaner=cleaner,
                validator=validator,
                anomaly_detector=anomaly_detector,
                audit_log=audit_log,
            )

            work_service_registry = WorkServiceRegistry(
                file_path=str(root / "work_services.json")
            )
            work_service_registry.register(
                name="data_quality",
                category="data",
                description=(
                    "Profile, clean, validate, reconcile, and analyze datasets."
                ),
                capability="data_intelligence",
                executor="data_job_orchestrator",
                inputs=["CSV or JSON dataset"],
                deliverables=["cleaned dataset", "data quality report"],
                verification=[
                    "validation",
                    "quality scoring",
                    "anomaly detection",
                    "source preservation",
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

            service_registry = FakeServiceRegistry(data_job_orchestrator)
            runtime_authorization = FakeRuntimeAuthorization()

            execution_coordinator = WorkExecutionCoordinator(
                work_service_registry=work_service_registry,
                service_registry=service_registry,
                evidence_engine=evidence_engine,
                approval_service=approval_service,
                runtime_authorization=runtime_authorization,
            )

            delivery_verifier = WorkDeliveryVerifier(
                work_service_registry=work_service_registry,
                evidence_engine=evidence_engine,
                opportunity_intelligence=opportunity_intelligence,
            )

            client_requirement_verifier = ClientRequirementVerifier()

            lifecycle = WorkLifecycleCoordinator(
                opportunity_intelligence=opportunity_intelligence,
                approval_service=approval_service,
                work_execution_coordinator=execution_coordinator,
                work_delivery_verifier=delivery_verifier,
                client_requirement_verifier=client_requirement_verifier,
                work_service_registry=work_service_registry,
                memory=memory,
            )

            opportunity_id = "opp_end_to_end_data_quality"
            opportunity = {
                "opportunity_id": opportunity_id,
                "title": "Data quality integration test",
                "description": "Verify the shared capability work lifecycle.",
                "status": "discovered",
                "source": "integration_test",
                "url": "https://example.invalid/data-quality",
                "estimated_amount": 500,
                "currency": "ZAR",
                "metadata": {
                    "work_hunter_lane": "xyfuss_capability",
                    "service_match": {
                        "match": True,
                        "service": "data_quality",
                        "executor": "data_job_orchestrator",
                },
                "requirement_specification": {
                          "contract_version": "1.0",
                          "original_request": (
                              "Clean and validate the CSV dataset and provide "
                              "a cleaned CSV file and a data quality report."
                          ),
                          "requested_tasks": [
                              "Clean and validate the CSV dataset"
                          ],
                          "required_inputs": ["CSV dataset"],
                          "required_deliverables": [
                              "output_path",
                              "report_path",
                          ],
                          "constraints": [],
                          "client_instructions": [],
                          "acceptance_criteria": [],
                          "deadline": None,
                          "payment_terms": {},
                          "unknowns": [],
                          "client_questions": [],
                          "evidence": [],
                          "confidence": "high",
                          "investigation_status": "sufficient_for_scope_review",
                },
                    },
                }

            registered = opportunity_intelligence.register(
                opportunity_id=opportunity_id,
                title=opportunity["title"],
                source=opportunity["source"],
                description=opportunity["description"],
                url=opportunity["url"],
                estimated_amount=opportunity["estimated_amount"],
                currency=opportunity["currency"],
                category="data",
                metadata=opportunity["metadata"],
                skills=[
                    "data_cleaning",
                    "data_validation",
                    "data_quality",
                    "data_analysis",
                ],
            )

            self.assertIsInstance(registered, dict)

            opportunity = opportunity_intelligence.update_status(
                opportunity_id,
                "qualified",
            )
            opportunity = opportunity_intelligence.update_status(
                opportunity_id,
                "accepted",
            )

            inputs = {
                "input_path": str(source_path),
                "output_path": str(output_path),
                "report_path": str(report_path),
            }

            approval_request = lifecycle.request_execution(
                opportunity_id=opportunity_id,
                reason="Integration test approval.",
                risk="low",
                inputs=inputs,
            )

            self.assertEqual(
                approval_request["status"],
                "approval_required",
            )
            self.assertTrue(approval_request["notified"])

            approval_id = approval_request["approval_id"]
            approval = approval_service.get(approval_id)

            self.assertIsNotNone(approval)
            self.assertEqual(
                approval["metadata"]["inputs"],
                inputs,
            )

            print(
                "\nREAL APPROVAL EMAIL SENT. "
                "Check your Gmail for the Xyfuss approval request."
            )
            token = getpass.getpass(
                "Paste the approval token from the email "
                "(input hidden): "
            ).strip()

            self.assertTrue(token)

            decision = approval_service.respond(
                token,
                "accept",
            )

            self.assertTrue(decision["approved"])

            result = lifecycle.execute_approved(
                opportunity_id=opportunity_id,
                approval_id=approval_id,
                inputs=inputs,
            )

            self.assertEqual(result["status"], "delivered")
            self.assertEqual(
                result["execution"]["status"],
                "completed",
            )
            self.assertEqual(
                result["execution"]["result"]["status"],
                "COMPLETED",
            )

            verification = result["verification"]

            self.assertTrue(verification["verified"])
            self.assertEqual(
                verification["service"],
                "data_quality",
            )
            self.assertTrue(output_path.exists())
            self.assertTrue(report_path.exists())

            final_opportunity = next(
                item
                for item in opportunity_intelligence.list_opportunities()
                if item.get("opportunity_id") == opportunity_id
            )
            self.assertEqual(final_opportunity["status"], "delivered")

            learning = result["learning"]

            self.assertEqual(
                learning["status"],
                "learning_recorded",
            )
            self.assertEqual(
                learning["record"]["verified"],
                True,
            )

            with memory_path.open("r", encoding="utf-8") as handle:
                stored_memory = json.load(handle)

            lessons = [
                record
                for record in stored_memory.get("records", [])
                if record.get("type") == "lesson"
            ]
            self.assertTrue(lessons)

            matching_lessons = [
                lesson
                for lesson in lessons
                if opportunity_id in str(lesson.get("content", ""))
            ]

            self.assertTrue(matching_lessons)
            self.assertTrue(
                all(
                    lesson.get("verified") is True
                    for lesson in matching_lessons
                )
            )


    if __name__ == "__main__":
        unittest.main()
