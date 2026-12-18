import csv
import json
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from urllib.parse import urlparse
import core.global_collector as global_collector_module
from core.approval_service import ApprovalService
from core.client_requirement_verifier import ClientRequirementVerifier
from core.data_anomaly_detector import DataAnomalyDetector
from core.data_cleaner import DataCleaner
from core.data_job_orchestrator import DataJobOrchestrator
from core.data_profiler import DataProfiler
from core.data_validator import DataValidator
from core.evidence_engine import EvidenceEngine
from core.global_collector import GlobalCollector
from core.memory import Memory
from core.opportunity_intelligence import OpportunityIntelligence
from core.work_delivery_verifier import WorkDeliveryVerifier
from core.work_execution_coordinator import WorkExecutionCoordinator
from core.work_hunter import WorkHunter
from core.work_lifecycle_coordinator import WorkLifecycleCoordinator
from core.work_opportunity_discovery import WorkOpportunityDiscovery
from core.work_opportunity_discovery_coordinator import (
    WorkOpportunityDiscoveryCoordinator,
)
from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery
from core.work_service_matcher import WorkServiceMatcher
from core.work_service_registry import WorkServiceRegistry


@pytest.fixture(autouse=True)
def allow_test_loopback_urls(monkeypatch):
    original_validate = global_collector_module._validate_public_url
    original_resolve = (
        global_collector_module._resolve_and_validate_public_url
    )

    def is_test_loopback(url):
        parsed = urlparse(str(url or "").strip())
        try:
            port = parsed.port
        except ValueError:
            return False

        return (
            parsed.scheme.lower() == "http"
            and parsed.hostname == "127.0.0.1"
            and parsed.username is None
            and parsed.password is None
            and port is not None
            and port > 1024
        )

    def validate_test_url(url):
        if is_test_loopback(url):
            return urlparse(str(url).strip())
        return original_validate(url)

    def resolve_test_url(url):
        if is_test_loopback(url):
            return urlparse(str(url).strip()), ("127.0.0.1",)
        return original_resolve(url)

    monkeypatch.setattr(
        global_collector_module,
        "_validate_public_url",
        validate_test_url,
    )
    monkeypatch.setattr(
        global_collector_module,
        "_resolve_and_validate_public_url",
        resolve_test_url,
    )


class FakeSearchProvider:
    def __init__(self, url):
        self.url = url

    def search(self, query, **kwargs):
        return [
            {
                "title": "Online Data Quality Opportunity",
                "url": self.url,
                "source": "integration-test-provider",
                "description": (
                    "Clean, validate, and analyze a customer dataset."
                ),
                "lane": "xyfuss_capability",
                "category": "data",
                "skills": [
                    "data_cleaning",
                    "data_validation",
                    "data_quality",
                    "data_analysis",
                ],
                "estimated_amount": 500,
                "currency": "ZAR",
            }
        ]


class PassingLegitimacyAssessor:
    def assess(self, candidate):
        return {
            "status": "pass",
            "risk_level": "low",
            "confidence": "HIGH",
            "reasons": ["controlled integration-test opportunity"],
            "warning_signals": [],
            "required_checks": [],
            "recommendation": "approval_required",
        }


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


class FakeApprovalNotification:
    def __init__(self):
        self.subjects = []
        self.messages = []

    def send_email(self, subject, message):
        self.subjects.append(subject)
        self.messages.append(message)
        return True

    @property
    def message(self):
        return self.messages[-1] if self.messages else None


class TestOnlineOpportunityFullLifecycleIntegration(unittest.TestCase):
    def test_online_opportunity_reaches_verified_delivery_and_learning(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            page = root / "opportunity.html"
            page.write_text(
                """
                <html>
                  <body>
                    <h1>Online Data Quality Opportunity</h1>
                    <p>
                      Clean, validate, and analyze a customer dataset.
                    Deliver a cleaned dataset and a data quality report.
                    Output format: CSV.
                    Acceptance criteria: all records must be valid.
                    Currently accepting applications. Apply now.
                    Deadline: 30 October 2099.
                    Payment: 500 ZAR.
                    </p>
                  </body>
                </html>
                """,
                encoding="utf-8",
            )

            source_path = root / "source.csv"
            output_path = root / "cleaned.csv"
            report_path = root / "quality_report.json"

            with source_path.open(
                "w",
                newline="",
                encoding="utf-8",
            ) as handle:
                writer = csv.writer(handle)
                writer.writerow(["name", "value"])
                writer.writerow(["Alpha", "10"])
                writer.writerow(["Alpha", "10"])
                writer.writerow(["Beta", "20"])

            class QuietHandler(SimpleHTTPRequestHandler):
                def log_message(self, *args):
                    pass

            server = ThreadingHTTPServer(
                ("127.0.0.1", 0),
                lambda *args, **kwargs: QuietHandler(
                    *args,
                    directory=str(root),
                    **kwargs,
                ),
            )
            thread = threading.Thread(
                target=server.serve_forever,
                daemon=True,
            )
            thread.start()

            try:
                url = (
                    f"http://127.0.0.1:"
                    f"{server.server_address[1]}/opportunity.html"
                )

                audit_log = FakeAuditLog()
                notification = FakeApprovalNotification()

                approval_service = ApprovalService(
                    file_path=str(root / "approvals.json"),
                    audit_log=audit_log,
                    notification_service=notification,
                )
                evidence_engine = EvidenceEngine(
                    file_path=str(root / "evidence.json")
                )
                memory = Memory(
                    file_path=str(root / "memory.json")
                )
                opportunity_intelligence = OpportunityIntelligence(
                    file_path=str(root / "opportunities.json"),
                    audit_log=audit_log,
                )

                service_registry = WorkServiceRegistry(
                    file_path=str(root / "work_services.json")
                )
                service_matcher = WorkServiceMatcher(
                    service_registry
                )

                service_registry.register(
                    name="data_quality",
                    category="data",
                    description=(
                        "Profile, clean, validate, reconcile, "
                        "and analyze datasets."
                    ),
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

                work_hunter = WorkHunter(
                    work_service_registry=service_registry,
                    work_service_matcher=service_matcher,
                    opportunity_intelligence=opportunity_intelligence,
                    collector=GlobalCollector(),
                    evidence_engine=evidence_engine,
                    legitimacy_assessor=PassingLegitimacyAssessor(),
                    approval_service=approval_service,
                    file_path=str(root / "work_candidates.json"),
                )

                work_discovery = WorkOpportunityDiscovery(
                    collector=work_hunter.collector,
                    work_hunter=work_hunter,
                    evidence_engine=evidence_engine,
                )

                coordinator = WorkOpportunityDiscoveryCoordinator(
                    search_provider=FakeSearchProvider(url),
                    url_discovery=WorkOpportunityURLDiscovery(),
                    work_discovery=work_discovery,
                )

                discovery = coordinator.discover(
                    "data quality freelance work"
                )

                self.assertEqual(discovery["status"], "completed")
                self.assertEqual(discovery["accepted_count"], 1)
                self.assertEqual(discovery["investigated_count"], 1)
                self.assertEqual(discovery["failure_count"], 0)

                investigation = discovery["investigations"][0]
                self.assertEqual(
                    investigation["status"],
                    "candidate_created",
                )

                candidate = investigation["candidate"]
                candidate_id = candidate["candidate_id"]

                verification_record = evidence_engine.create_record(
                    source="integration_test_owner_review",
                    observation=(
                        "Test fixture explicitly verifies the published "
                        "work scope, deliverables, and application route."
                    ),
                    classification="observation",
                    confidence="HIGH",
                    verification="verified",
                    supporting_evidence={
                        "candidate_id": candidate_id,
                        "url": candidate["url"],
                        "reviewer": "test_owner",
                    },
                )
                candidate["evidence"] = list(
                    candidate.get("evidence") or []
                ) + [
                    {
                        "id": verification_record.get("id"),
                        "source": verification_record.get("source"),
                        "observation": verification_record.get("observation"),
                        "classification": verification_record.get("classification"),
                        "confidence": verification_record.get("confidence"),
                        "verification": verification_record.get("verification"),
                        "supporting_evidence": verification_record.get(
                            "supporting_evidence", {}
                        ),
                    }
                ]
                candidate = work_hunter.hunt_candidate(candidate)

                self.assertEqual(
                    candidate["lane"],
                    "xyfuss_capability",
                )
                self.assertEqual(
                    candidate["next_action"],
                    "approval_required",
                )
                self.assertTrue(
                    candidate["service_match"]["match"]
                )

                promotion = work_hunter.request_candidate_promotion(
                    candidate_id
                )

                self.assertEqual(
                    promotion["status"],
                    "approval_required",
                )
                self.assertTrue(promotion["approval_id"])
                self.assertTrue(promotion["token"])
                self.assertTrue(promotion["notified"])

                promotion_decision = approval_service.respond(
                    promotion["token"],
                    "accept",
                )

                self.assertEqual(
                    promotion_decision["status"],
                    "approved",
                )

                registration = work_hunter.register_opportunity(
                    candidate_id,
                    approval_id=promotion["approval_id"],
                )

                self.assertEqual(
                    registration["status"],
                    "discovered",
                )

                opportunity_id = registration["opportunity_id"]

                stored = next(
                    item
                    for item in opportunity_intelligence.list_opportunities()
                    if item.get("opportunity_id") == opportunity_id
                )

                stored["metadata"]["geographic_eligibility"] = "eligible"
                self.assertEqual(
                    stored["metadata"]["legitimacy_assessment"]["status"],
                    "pass",
                )
                self.assertEqual(
                    stored["metadata"]["evidence_assessment"]["status"],
                    "supported",
                )
                opportunity_intelligence.save()
                self.assertEqual(stored["status"], "discovered")
                self.assertEqual(
                    stored["metadata"]["work_hunter_candidate_id"],
                    candidate_id,
                )
                self.assertEqual(
                    stored["metadata"]["work_hunter_lane"],
                    "xyfuss_capability",
                )
                self.assertTrue(
                    stored["metadata"]["service_match"]["match"]
                )

                qualified = opportunity_intelligence.update_status(
                    opportunity_id,
                    "qualified",
                )
                self.assertEqual(qualified["status"], "qualified")

                accepted = opportunity_intelligence.update_status(
                    opportunity_id,
                    "accepted",
                )
                self.assertEqual(accepted["status"], "accepted")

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

                execution_coordinator = WorkExecutionCoordinator(
                    work_service_registry=service_registry,
                    service_registry=FakeServiceRegistry(
                        data_job_orchestrator
                    ),
                    evidence_engine=evidence_engine,
                    approval_service=approval_service,
                    runtime_authorization=FakeRuntimeAuthorization(),
                )

                delivery_verifier = WorkDeliveryVerifier(
                    work_service_registry=service_registry,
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
                    work_service_registry=service_registry,
                    memory=memory,
                )

                inputs = {
                    "input_path": str(source_path),
                    "output_path": str(output_path),
                    "report_path": str(report_path),
                }

                execution_approval = lifecycle.request_execution(
                    opportunity_id=opportunity_id,
                    reason="Online opportunity lifecycle integration test.",
                    risk="low",
                    inputs=inputs,
                )

                self.assertEqual(
                    execution_approval["status"],
                    "approval_required",
                )
                self.assertTrue(execution_approval["notified"])

                execution_approval_id = execution_approval[
                    "approval_id"
                ]
                stored_approval = approval_service.get(
                    execution_approval_id
                )

                self.assertIsNotNone(stored_approval)
                self.assertEqual(
                    stored_approval["metadata"]["inputs"],
                    inputs,
                )

                execution_token = notification.message.split(
                    "Approval token:\n",
                    1,
                )[1].split(
                    "\n\n",
                    1,
                )[0].strip()

                self.assertTrue(execution_token)

                execution_decision = approval_service.respond(
                    execution_token,
                    "accept",
                )

                self.assertEqual(
                    execution_decision["status"],
                    "approved",
                )

                result = lifecycle.execute_approved(
                    opportunity_id=opportunity_id,
                    approval_id=execution_approval_id,
                    inputs=inputs,
                )

                self.assertEqual(result["status"], "verified_ready_for_delivery")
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

                self.assertEqual(
                    final_opportunity["status"],
                    "verified_ready_for_delivery",
                )

                learning = result["learning"]

                self.assertEqual(
                    learning["status"],
                    "learning_recorded",
                )
                self.assertTrue(
                    learning["record"]["verified"]
                )

                with (root / "memory.json").open(
                    "r",
                    encoding="utf-8",
                ) as handle:
                    stored_memory = json.load(handle)

                lessons = [
                    record
                    for record in stored_memory.get("records", [])
                    if record.get("type") == "lesson"
                ]

                matching_lessons = [
                    lesson
                    for lesson in lessons
                    if opportunity_id
                    in str(lesson.get("content", ""))
                ]

                self.assertTrue(matching_lessons)
                self.assertTrue(
                    all(
                        lesson.get("verified") is True
                        for lesson in matching_lessons
                    )
                )

                audit_events = {
                    event.get("event")
                    for event in audit_log.events
                    if isinstance(event, dict)
                }
                self.assertIn(
                    "approval_request_created",
                    audit_events,
                )
                self.assertIn(
                    "approval_decision_recorded",
                    audit_events,
                )
                self.assertIn(
                    "approval_notification_sent",
                    audit_events,
                )

            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
