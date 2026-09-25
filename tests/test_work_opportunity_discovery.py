import os
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from core.evidence_engine import EvidenceEngine
from core.global_collector import GlobalCollector
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.work_hunter import WorkHunter
from core.work_opportunity_discovery import WorkOpportunityDiscovery
from core.work_service_registry import WorkServiceRegistry
from core.work_service_matcher import WorkServiceMatcher


class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def run_test():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "opportunity.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                  <head><title>Python Data Contract</title></head>
                  <body>
                    <h1>Python Data Quality Contract</h1>
                    <p>
                      A client needs data cleaning and validation services.
                    </p>
                    <p>
                      This is a freelance project. Contact us for the project.
                    </p>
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

            collector = GlobalCollector(
                timeout=5,
                max_content_bytes=50000,
            )

            evidence_engine = EvidenceEngine(
                registry=registry,
                file_path=os.path.join(
                    temp_dir,
                    "evidence.json",
                ),
            )

            discovery = WorkOpportunityDiscovery(
                collector=collector,
                work_hunter=hunter,
                evidence_engine=evidence_engine,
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
                source_name="local_test_source",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                    "data_quality",
                    "data_analysis",
                ],
                estimated_amount=500,
                currency="ZAR",
            )

            assert result["status"] == "candidate_created"

            candidate = result["candidate"]

            assert candidate["lane"] == "xyfuss_capability"
            assert candidate["title"] == "Python Data Quality Contract"
            assert candidate["url"] == url

            assert len(evidence_engine.records) == 1
            evidence_record = evidence_engine.records[0]
            assert evidence_record["source"] == "local_test_source"
            assert (
                evidence_record["classification"]
                == "observation"
            )
            assert evidence_record["confidence"] == "low"
            assert evidence_record["verification"] == "unverified"
            assert "supporting_evidence" in evidence_record
            assert evidence_record["supporting_evidence"]["url"] == url

            assert (
                result["application_mode"]["mode"]
                == "direct_or_no_application"
            )

            assert result["availability"]["status"] == "unknown"
            assert candidate["metadata"]["availability_status"] == "unknown"

            assert (
                candidate["evidence_assessment"]["status"]
                == "supported"
            )

            assert candidate["service_match"]["match"] is True
            assert candidate["service_match"]["service"] == "data_quality"

            assert candidate["next_action"] == "approval_required"

            assert collector.last_observation is not None
            assert (
                collector.last_observation["retrieval"]["status"]
                == "SUCCESS"
            )


            automatic_result = discovery.discover_url(
                url=url,
                title="Python Data Quality Contract",
                source_name="local_test_source",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                    "data_quality",
                    "data_analysis",
                ],
                estimated_amount=500,
                currency="ZAR",
            )

            assert automatic_result["status"] == "candidate_created"
            automatic_candidate = automatic_result["candidate"]
            assert automatic_candidate["lane"] == "xyfuss_capability"
            assert (
                automatic_candidate["metadata"]["lane_classification"]["lane"]
                == "xyfuss_capability"
            )
            assert (
                automatic_candidate["metadata"]["lane_classification"]["confidence"]
                == "medium"
            )

            print("PASS: URL -> Collector -> automatic lane classification -> WorkHunter")
            print("===== WORK OPPORTUNITY DISCOVERY TEST =====")
            print("Status:", result["status"])
            print("Lane:", candidate["lane"])
            print("Application mode:", result["application_mode"]["mode"])
            print("Evidence:", candidate["evidence_assessment"])
            print("Service:", candidate["service_match"]["service"])
            print("Match:", candidate["service_match"]["match"])
            print("Next action:", candidate["next_action"])
            print("PASS: URL -> Collector -> Discovery -> WorkHunter")

        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


if __name__ == "__main__":
    run_test()
