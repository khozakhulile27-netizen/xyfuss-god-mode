import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from urllib.parse import urlparse
import core.global_collector as global_collector_module
from core.approval_service import ApprovalService
from core.evidence_engine import EvidenceEngine
from core.global_collector import GlobalCollector
from core.opportunity_intelligence import OpportunityIntelligence
from core.work_hunter import WorkHunter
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


class TestOnlineOpportunityPromotionIntegration(unittest.TestCase):
    def test_online_opportunity_reaches_authoritative_store(self):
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
                    </p>
                    <p>Applications are open. Apply now.</p>
                    <p>Budget: 500 ZAR.</p>
                  </body>
                </html>
                """,
                encoding="utf-8",
            )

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

                search_provider = FakeSearchProvider(url)
                url_discovery = WorkOpportunityURLDiscovery()
                collector = GlobalCollector()
                evidence_engine = EvidenceEngine(
                    file_path=str(root / "evidence.json")
                )
                service_registry = WorkServiceRegistry()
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

                opportunity_intelligence = OpportunityIntelligence(
                    file_path=str(root / "opportunities.json")
                )

                approval_service = ApprovalService(
                    file_path=str(root / "approvals.json"),
                    notification_service=None,
                )

                work_hunter = WorkHunter(
                    work_service_registry=service_registry,
                    work_service_matcher=service_matcher,
                    opportunity_intelligence=opportunity_intelligence,
                    collector=collector,
                    evidence_engine=evidence_engine,
                    legitimacy_assessor=PassingLegitimacyAssessor(),
                    approval_service=approval_service,
                    file_path=str(root / "work_candidates.json"),
                )

                work_discovery = WorkOpportunityDiscovery(
                    collector=collector,
                    work_hunter=work_hunter,
                    evidence_engine=evidence_engine,
                )

                coordinator = WorkOpportunityDiscoveryCoordinator(
                    search_provider=search_provider,
                    url_discovery=url_discovery,
                    work_discovery=work_discovery,
                )

                discovery = coordinator.discover(
                    "data quality freelance work"
                )

                self.assertEqual(
                    discovery["status"],
                    "completed",
                )
                self.assertEqual(
                    discovery["accepted_count"],
                    1,
                )
                self.assertEqual(
                    discovery["investigated_count"],
                    1,
                )
                self.assertEqual(
                    discovery["failure_count"],
                    0,
                )

                investigation = discovery["investigations"][0]
                self.assertEqual(
                    investigation["status"],
                    "candidate_created",
                )

                candidate = investigation["candidate"]
                candidate_id = candidate["candidate_id"]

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

                promotion = (
                    work_hunter.request_candidate_promotion(
                        candidate_id
                    )
                )

                self.assertEqual(
                    promotion["status"],
                    "approval_required",
                )
                self.assertTrue(
                    promotion["approval_id"]
                )
                self.assertTrue(
                    promotion["token"]
                )

                decision = approval_service.respond(
                    promotion["token"],
                    "accept",
                )

                self.assertEqual(
                    decision["status"],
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

                self.assertTrue(
                    opportunity_intelligence.exists(
                        opportunity_id
                    )
                )

                stored = next(
                    item
                    for item in opportunity_intelligence.list_opportunities(
                        status="discovered"
                    )
                    if item.get("opportunity_id")
                    == opportunity_id
                )

                self.assertEqual(
                    stored["opportunity_id"],
                    opportunity_id,
                )
                self.assertEqual(
                    stored["status"],
                    "discovered",
                )
                self.assertEqual(
                    stored["metadata"][
                        "work_hunter_candidate_id"
                    ],
                    candidate_id,
                )
                self.assertEqual(
                    stored["metadata"]["work_hunter_lane"],
                    "xyfuss_capability",
                )
                self.assertTrue(
                    stored["metadata"]["service_match"]["match"]
                )

            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
