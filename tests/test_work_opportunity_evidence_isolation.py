import os
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from core.global_collector import GlobalCollector
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.work_hunter import WorkHunter
from core.work_opportunity_discovery import WorkOpportunityDiscovery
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


class IsolatedWorkOpportunityDiscoveryFixture(WorkOpportunityDiscovery):
    def qualify_work_opportunity(
        self,
        requirement_specification,
        opportunity_type_classification=None,
        **kwargs,
    ):
        return {
            "qualified": True,
            "reason": "Test isolates requirement evidence input.",
            "work_evidence": {"observed": True},
            "signals": [],
            "corroborating_signals": [],
        }


class RecordingRequirementInvestigator:
    def __init__(self):
        self.requests = []

    def investigate(self, request, source, url, metadata):
        self.requests.append(request)
        return {
            "requirements": [],
            "skills": [],
        }


def test_work_opportunity_evidence_isolation():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "opportunity.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                <body>
                <h1>Python Data Quality Contract</h1>
                <p>A client needs data cleaning and validation services.</p>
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
                description="Data cleaning and validation services.",
                capability="data_intelligence",
                executor="data_job_orchestrator",
                inputs=["CSV or JSON dataset"],
                deliverables=["cleaned dataset"],
                verification=["validation"],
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
                opportunity_intelligence=None,
                collector=None,
                evidence_engine=None,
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

            investigator = RecordingRequirementInvestigator()

            discovery = IsolatedWorkOpportunityDiscoveryFixture(
                collector=collector,
                work_hunter=hunter,
                requirement_investigator=investigator,
            )

            url = (
                "http://127.0.0.1:"
                + str(server.server_port)
                + "/opportunity.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Python Data Quality Contract",
                source_name="searxng",
                source_type="search_engine",
                provider_description=(
                    "UNIQUE_SEARCH_SNIPPET_MUST_NOT_ENTER_REQUIREMENTS"
                ),
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                    "data_quality",
                    "data_analysis",
                ],
                estimated_amount=500,
                currency="ZAR",
                metadata={
                    "description_provenance": "search_result",
                },
            )

            assert result["status"] == "candidate_created"
            assert len(investigator.requests) == 1

            requirement_request = investigator.requests[0]

            assert (
                "UNIQUE_SEARCH_SNIPPET_MUST_NOT_ENTER_REQUIREMENTS"
                not in requirement_request
            )

        finally:
            os.chdir(original_directory)
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    test_work_opportunity_evidence_isolation()
    print("OK")
