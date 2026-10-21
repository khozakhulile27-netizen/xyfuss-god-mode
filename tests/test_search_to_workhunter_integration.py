import os
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from core.evidence_engine import EvidenceEngine
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.global_collector import GlobalCollector
from core.work_hunter import WorkHunter
from core.work_opportunity_discovery import WorkOpportunityDiscovery
from core.work_opportunity_search_provider import WorkOpportunitySearchProvider
from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery
from core.work_service_matcher import WorkServiceMatcher
from core.work_service_registry import WorkServiceRegistry


class PreparedHTMLCollector(GlobalCollector):
    """Test-only collector that avoids making network requests."""

    def __init__(self, content_path, timeout=5, max_content_bytes=50000):
        super().__init__(
            timeout=timeout,
            max_content_bytes=max_content_bytes,
        )
        self.content_path = content_path

    def collect_url(
        self,
        url,
        source_name="public_web",
        source_type="web",
    ):
        with open(self.content_path, "rb") as file:
            content = file.read(self.max_content_bytes)

        return {
            "type": "external_observation",
            "source": {
                "name": str(source_name),
                "source_type": str(source_type),
                "url": str(url),
            },
            "retrieval": {
                "status": "SUCCESS",
                "http_status": 200,
                "content_type": "text/html",
            },
            "content_available": bool(content),
            "content": content,
            "content_validation": {
                "accepted": True,
                "status": "accepted",
                "reason": "text_content",
                "content_type": "text/html",
            },
            "summary": "Prepared HTML test fixture; no network request made.",
            "processed": False,
            "collected_at": "test-fixture",
        }


class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class LocalSearchProviderFixture(WorkOpportunitySearchProvider):
    def __init__(self, url):
        self.url = url

    def search(self, query, **kwargs):
        return [
            {
                "url": self.url,
                "title": "Data Quality Contract",
                "source": "test_search_provider",
                "source_type": "web",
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


def test_search_to_workhunter_integration():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "opportunity.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                  <head><title>Data Quality Contract</title></head>
                  <body>
                    <h1>Data Quality Contract</h1>
                    <p>
                      A client needs a freelancer to clean and validate one CSV dataset and reconcile duplicate rows.
                    </p>
                    <p>
                      This contract is currently accepting new freelance data-quality projects.
                    </p>
                    <p>Required deliverables: a cleaned CSV file and a data-quality report.</p>
                    <p>Acceptance criteria: the CSV passes validation and the report documents detected anomalies.</p>
                    <p>Contact us to discuss the project.</p>
                    <p>Payment: ZAR 500.</p>
                  </body>
                </html>
                """
            )

        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            SilentHandler,
        )

        original_directory = os.getcwd()
        os.chdir(temp_dir)

        thread = threading.Thread(
            target=server.serve_forever,
            daemon=True,
        )
        thread.start()

        try:
            registry = WorkServiceRegistry(
                file_path=os.path.join(
                    temp_dir,
                    "work_services.json",
                )
            )

            registry.register(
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

            evidence_engine = EvidenceEngine(
                registry=registry,
                file_path=os.path.join(
                    temp_dir,
                    "evidence.json",
                ),
            )

            hunter = WorkHunter(
                work_service_registry=registry,
                work_service_matcher=matcher,
                opportunity_intelligence=None,
                collector=None,
                evidence_engine=evidence_engine,
                legitimacy_assessor=OpportunityLegitimacyAssessor(),
                file_path=os.path.join(
                    temp_dir,
                    "work_candidates.json",
                ),
            )

            collector = PreparedHTMLCollector(
                page_path,
                timeout=5,
                max_content_bytes=50000,
            )

            work_discovery = WorkOpportunityDiscovery(
                collector=collector,
                work_hunter=hunter,
                evidence_engine=evidence_engine,
            )

            url = (
                "http://127.0.0.1:"
                + str(server.server_port)
                + "/opportunity.html"
            )

            provider = LocalSearchProviderFixture(url)
            url_discovery = WorkOpportunityURLDiscovery()

            search_result = url_discovery.search(
                provider,
                "data quality freelance work",
            )

            assert search_result["accepted_count"] == 1

            accepted = search_result["accepted"][0]

            print("===== SEARCH -> WORKHUNTER INTEGRATION TEST =====")
            print("URL DISCOVERY:", accepted)

            # The missing production bridge should eventually
            # hand this normalized result to WorkOpportunityDiscovery.
            result = work_discovery.discover_url(
                url=accepted["url"],
                lane=accepted["lane"],
                title=accepted["title"],
                source_name=accepted["source"],
                source_type=accepted["source_type"],
                category=accepted["category"],
                skills=accepted["skills"],
                estimated_amount=accepted["estimated_amount"],
                currency=accepted["currency"],
                metadata=accepted["metadata"],
            )

            candidate = result["candidate"]

            assert result["status"] == "candidate_created"
            assert candidate["lane"] == "xyfuss_capability"
            assert candidate["service_match"]["match"] is True
            assert candidate["next_action"] == "approval_required"

            assert len(evidence_engine.records) == 1
            assert (
                evidence_engine.records[0]["verification"]
                == "unverified"
            )

            print("STATUS:", result["status"])
            print("SERVICE:", candidate["service_match"]["service"])
            print("MATCH:", candidate["service_match"]["match"])
            print("NEXT ACTION:", candidate["next_action"])
            print("EVIDENCE RECORDS:", len(evidence_engine.records))
            print("PASS: normalized search result is compatible with WorkHunter pipeline")

        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


if __name__ == "__main__":
    test_search_to_workhunter_integration()
