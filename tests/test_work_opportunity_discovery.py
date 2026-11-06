import os
import tempfile
import threading
from datetime import datetime, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from core.evidence_engine import EvidenceEngine
from core.global_collector import GlobalCollector
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.work_hunter import WorkHunter
from core.work_opportunity_discovery import WorkOpportunityDiscovery
from core.work_service_registry import WorkServiceRegistry
from core.work_service_matcher import WorkServiceMatcher


# Test-only exception for temporary loopback HTTP servers.
# Pytest restores the original validator after each test.
import pytest
import core.global_collector as global_collector_module
from urllib.parse import urlparse


@pytest.fixture(autouse=True)
def allow_test_loopback_urls(monkeypatch):
    original_validate = global_collector_module._validate_public_url
    original_resolve = global_collector_module._resolve_and_validate_public_url

    def is_test_loopback(url):
        parsed = urlparse(str(url or "").strip())
        return (
            parsed.scheme.lower() == "http"
            and parsed.hostname == "127.0.0.1"
            and parsed.username is None
            and parsed.password is None
            and parsed.port is not None
            and parsed.port > 1024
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
            assert candidate["metadata"]["source_classification"]["page_type"] == "individual_opportunity"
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

            original_classify = discovery.lane_classifier.classify
            discovery.lane_classifier.classify = lambda opportunity: {
                "lane": "unknown",
                "confidence": "low",
                "evidence": {},
                "scores": {
                    "coding": 0,
                    "commerce": 0,
                    "xyfuss_capability": 0,
                },
            }
            try:
                uncertain_lane_result = discovery.discover_url(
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
            finally:
                discovery.lane_classifier.classify = original_classify

            assert uncertain_lane_result["status"] == "lane_unclassified"
            assert (
                uncertain_lane_result["qualification"]["work_evidence"]["observed"]
                is True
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


def test_discover_url_keeps_availability_unknown_without_temporal_evidence():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(
            temp_dir,
            "undated-job.html",
        )

        page = """
<html>
  <head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "JobPosting",
      "title": "Python Data Quality Job",
      "description": "Provide data quality services for customer datasets.",
      "hiringOrganization": {
        "@type": "Organization",
        "name": "Example Data Company"
      }
    }
    </script>
  </head>
  <body>
    <h1>Python Data Quality Job</h1>
    <p>Please review the opportunity details.</p>
  </body>
</html>
"""

        with open(
            page_path,
            "w",
            encoding="utf-8",
        ) as handle:
            handle.write(page)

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
                + "/undated-job.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Python Data Quality Job",
                source_name="local_unknown_test",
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

            metadata = result["candidate"]["metadata"]

            assert metadata["current_availability"] == "unknown"
            assert metadata["freshness_status"] == "unknown"
            assert metadata["freshness_basis"] is None
            assert metadata["freshness_age_days"] is None
            assert metadata["date_posted"] is None
            assert metadata["date_modified"] is None
            assert metadata["valid_through"] is None
            assert metadata["closing_date"] is None
            assert metadata["availability_basis"] == []

        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


def test_discover_url_marks_old_listing_as_stale_without_closing_date():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(
            temp_dir,
            "old-job.html",
        )

        page = """
<html>
  <head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "JobPosting",
      "title": "Python Data Quality Job",
      "description": "Provide data quality services for customer datasets.",
      "datePosted": "2025-01-01",
      "hiringOrganization": {
        "@type": "Organization",
        "name": "Example Data Company"
      }
    }
    </script>
  </head>
  <body>
    <h1>Python Data Quality Job</h1>
    <p>Please review the opportunity details.</p>
  </body>
</html>
"""

        with open(
            page_path,
            "w",
            encoding="utf-8",
        ) as handle:
            handle.write(page)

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
                + "/old-job.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Python Data Quality Job",
                source_name="local_stale_test",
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

            metadata = result["candidate"]["metadata"]

            assert metadata["freshness_status"] == "stale"
            assert metadata["freshness_basis"] == "datePosted"
            assert metadata["current_availability"] == "stale"
            assert metadata["closing_date"] is None

        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


def test_discover_url_does_not_treat_http_200_as_current_availability():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(
            temp_dir,
            "expired-job.html",
        )

        page = """
        <html>
          <head>
            <script type="application/ld+json">
            {
              "@context": "https://schema.org",
              "@type": "JobPosting",
              "title": "Python Data Quality Job",
              "description": "Provide data quality services for customer datasets.",
              "datePosted": "2026-07-01",
              "validThrough": "2026-08-01",
              "closingDate": "2026-08-01",
              "hiringOrganization": {
                "@type": "Organization",
                "name": "Example Data Company"
              }
            }
            </script>
          </head>
          <body>
            <h1>Python Data Quality Job</h1>
            <p>This page is still publicly accessible.</p>
            <p>Please review the opportunity details.</p>
          </body>
        </html>
        """

        with open(
            page_path,
            "w",
            encoding="utf-8",
        ) as handle:
            handle.write(page)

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
                + "/expired-job.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Python Data Quality Job",
                source_name="local_expired_test",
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

            metadata = result["candidate"]["metadata"]

            assert metadata["current_availability"] == "expired"
            assert "closing_date_passed" in metadata[
                "availability_basis"
            ]

            retrieval = result["candidate"]["metadata"].get(
                "retrieval"
            )

            assert (
                retrieval is None
                or retrieval.get("status") != "HTTP_ERROR"
            )
        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


def test_discover_url_exposes_temporal_availability_metadata():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(
            temp_dir,
            "temporal-job.html",
        )

        date_posted = (datetime.now().date() - timedelta(days=2)).isoformat()
        date_modified = (datetime.now().date() - timedelta(days=1)).isoformat()

        page = """
        <html>
          <head>
            <script type="application/ld+json">
            {
              "@context": "https://schema.org",
              "@type": "JobPosting",
              "title": "Python Data Quality Engineer",
              "description": "Clean and validate customer datasets.",
              "datePosted": "{date_posted}",
              "dateModified": "{date_modified}",
              "validThrough": "2099-11-30",
              "closingDate": "2099-11-30",
              "hiringOrganization": {
                "@type": "Organization",
                "name": "Example Data Company"
              }
            }
            </script>
          </head>
          <body>
            <h1>Python Data Quality Engineer</h1>
            <p>Clean and validate customer datasets.</p>
            <p>This is a freelance project. Contact us for the project.</p>
            <p>Payment: ZAR 500.</p>
            <p>Applications are currently open.</p>
          </body>
        </html>
        """
        page = page.replace("{date_posted}", date_posted)
        page = page.replace("{date_modified}", date_modified)

        with open(
            page_path,
            "w",
            encoding="utf-8",
        ) as handle:
            handle.write(page)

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
                + "/temporal-job.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Python Data Quality Engineer",
                source_name="local_temporal_test",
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

            metadata = result["candidate"]["metadata"]

            assert metadata["current_availability"] == (
                "likely_available"
            )
            assert metadata["freshness_status"] == "fresh"
            assert metadata["freshness_basis"] == "dateModified"
            assert metadata["date_posted"] == (
                f"{date_posted}T00:00:00"
            )
            assert metadata["date_modified"] == (
                f"{date_modified}T00:00:00"
            )
            assert metadata["valid_through"] == (
                "2099-11-30T00:00:00"
            )
            assert metadata["closing_date"] == (
                "2099-11-30T00:00:00"
            )

            temporal_fields = {
                item["field"]
                for item in metadata["temporal_evidence"]
            }

            assert "datePosted" in temporal_fields
            assert "dateModified" in temporal_fields
            assert "validThrough" in temporal_fields
            assert "closingDate" in temporal_fields
        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


if __name__ == "__main__":
    run_test()


def test_discover_url_uses_json_ld_job_posting_for_requirements():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "structured-job.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                <head>
                    <title>Structured Opportunity</title>
                    <script type="application/ld+json">
                    {
                        "@context": "https://schema.org",
                        "@type": "JobPosting",
                        "title": "Python Web Data Extraction Specialist",
                        "description": "Build Python web scraping workflows for dynamic websites. Clean, validate, and deliver structured datasets in CSV or JSON. Applicants based in South Africa are welcome.",
                        "employmentType": "CONTRACTOR",
                        "jobLocationType": "TELECOMMUTE",
                        "hiringOrganization": {
                            "@type": "Organization",
                            "name": "Structured Test Employer"
                        },
                        "baseSalary": {
                            "@type": "MonetaryAmount",
                            "currency": "USD",
                            "value": {
                                "@type": "QuantitativeValue",
                                "value": 20,
                                "unitText": "HOUR"
                            }
                        }
                    }
                    </script>
                </head>
                <body>
                    <h1>Structured Opportunity</h1>
                    <p>Public opportunity page.</p>
<p>UNRELATED_PAGE_CONTAMINATION</p>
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
                name="web_data_extraction",
                category="coding",
                description=(
                    "Perform controlled web scraping, data extraction, "
                    "cleaning, validation, and structured data delivery."
                ),
                capability="web_data_extraction",
                executor="web_data_extraction_executor",
                inputs=["web page", "requirements"],
                deliverables=[
                    "structured dataset",
                    "validation report",
                ],
                verification=[
                    "source preservation",
                    "data validation",
                ],
                risk_level="medium",
                autonomy="approval_required",
                matching_skills=[
                    "python",
                    "web_scraping",
                    "data_extraction",
                    "data_cleaning",
                    "data_validation",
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
                + "/structured-job.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="coding",
                title="Structured Opportunity",
                source_name="local_structured_test",
                source_type="test_web",
                category="coding",
                skills=[
                    "python",
                    "web_scraping",
                    "data_extraction",
                    "data_cleaning",
                    "data_validation",
                ],
                estimated_amount=20,
                currency="USD",
            )

            assert result["status"] == "candidate_created"

            candidate = result["candidate"]
            assert candidate["metadata"]["geographic_eligibility"] == "eligible"
            compensation = candidate["metadata"]["compensation"]
            assert compensation["status"] == "known"
            assert compensation["amount_min"] == 20.0
            assert compensation["amount_max"] == 20.0
            assert compensation["currency"] == "USD"
            assert compensation["basis"] == "hourly"
            assert compensation["source"] == (
                "schema.org/JobPosting.baseSalary"
            )

            specification = candidate["metadata"][
                "requirement_specification"
            ]

            original_request = specification["original_request"]

            assert (
                "Structured job title: "
                "Python Web Data Extraction Specialist"
                in original_request
            )
            assert (
                "Structured job description:"
                in original_request
            )
            assert "web scraping workflows" in original_request
            assert "structured datasets in CSV or JSON" in original_request
            assert "Structured employment type: CONTRACTOR" in original_request
            assert "Structured location type: TELECOMMUTE" in original_request
            assert "Structured hiring organization: Structured Test Employer" in original_request
            assert "Structured compensation: 20 USD per hour" in original_request

            assert candidate["description"] != original_request
            assert "Public opportunity page." in candidate["description"]
            assert "UNRELATED_PAGE_CONTAMINATION" not in original_request

            print(
                "PASS: discover_url uses JSON-LD JobPosting "
                "metadata for requirement analysis"
            )
        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


def test_discover_url_blocks_informational_page_without_work_evidence():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "informational.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                <head><title>What Is Data Cleaning?</title></head>
                <body>
                <h1>What Is Data Cleaning?</h1>
                <p>
                Data cleaning is an important process for improving data
                quality and preparing datasets for analysis.
                </p>
                <p>
                Learn common data cleaning techniques and best practices.
                </p>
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
                + "/informational.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="What Is Data Cleaning?",
                source_name="local_informational_test",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_quality",
                ],
            )

            assert result["status"] == "not_work_opportunity"
            assert result["qualification"]["qualified"] is False
            assert (
                result["qualification"]["reason"]
                == (
                    "Insufficient corroborating evidence for an actionable "
                    "work opportunity."
                )
            )

            specification = result["candidate"]["metadata"][
                "requirement_specification"
            ]

            assert specification["requested_tasks"] == []
            assert specification["required_deliverables"] == []

            print(
                "PASS: informational page blocked before WorkHunter"
            )
        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)

def test_discover_url_normalizes_structured_job_posting_skills():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "structured-skills.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                <head>
                    <title>Structured Skills Opportunity</title>
                    <script type="application/ld+json">
                    {
                        "@context": "https://schema.org",
                        "@type": "JobPosting",
                        "title": "Data Quality Specialist",
                        "description": "Clean and validate client datasets. This is a freelance project. Payment: ZAR 500.",
                        "skills": [
                            "data cleaning",
                            "data cleanup",
                            "data validation"
                        ]
                    }
                    </script>
                </head>
                <body>
                    <h1>Data Quality Specialist</h1>
                    <p>A client needs data cleaning and validation services.</p>
                    <p>This is a freelance project. Applications are currently open. Contact us for the project.</p>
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
                + "/structured-skills.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Data Quality Specialist",
                source_name="local_structured_skills_test",
                source_type="test_web",
                category="data",
                estimated_amount=500,
                currency="ZAR",
            )

            assert result["status"] == "candidate_created"

            candidate = result["candidate"]

            assert candidate["skills"] == [
                "data_cleaning",
                "data_validation",
            ]

            assert candidate["service_match"]["match"] is True
            assert candidate["service_match"]["service"] == "data_quality"
            assert candidate["next_action"] == "hold"

        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


def test_discover_url_deduplicates_unchanged_evidence_but_records_changed_content():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "changing-opportunity.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                <head><title>Changing Data Contract</title></head>
                <body>
                <h1>Data Quality Work Opportunity</h1>
                <p>A client needs data cleaning and validation.</p>
                <p>This is a data quality work opportunity.</p>
                <p>Applications are currently open. Apply now.</p>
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
                + "/changing-opportunity.html"
            )

            first = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Changing Data Contract",
                source_name="local_test_source",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                ],
            )

            assert first["status"] == "candidate_created"
            assert first["candidate"]["metadata"]["qualification"]["qualified"] is True
            assert (
                first["candidate"]["metadata"]["qualification"]
                == hunter.candidates[0]["metadata"]["qualification"]
            )
            assert len(evidence_engine.records) == 1

            second = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Changing Data Contract",
                source_name="local_test_source",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                ],
            )

            assert second["status"] == "candidate_created"
            assert len(evidence_engine.records) == 1

            with open(page_path, "w", encoding="utf-8") as file:
                file.write(
                    """
                    <html>
                    <head><title>Changing Data Contract</title></head>
                    <body>
                    <h1>Data Quality Contract</h1>
                    <p>Version two: clean, validate, and reconcile a dataset.</p>
                    <p>This is a freelance project.</p>
                    <p>Applications are currently open. Apply now.</p>
                    </body>
                    </html>
                    """
                )

            third = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Changing Data Contract",
                source_name="local_test_source",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                ],
            )

            assert third["status"] == "candidate_created"
            assert len(evidence_engine.records) == 2

            print(
                "PASS: unchanged opportunity evidence is deduplicated; "
                "changed content creates new evidence"
            )

        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


def test_discover_url_derives_skills_from_natural_language_requirements():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(
            temp_dir,
            "natural-language-skills.html",
        )

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                    <head>
                        <title>API Data Cleaning Specialist</title>
                    </head>
                    <body>
                        <h1>API Data Cleaning Specialist</h1>
                        <p>
                            We need a freelancer to extract data from an API
                            and organize it into a clean, structured format.
                        </p>
                        <p>This is a freelance project. Applications are currently open. Contact us for the project.</p>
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
                name="web_data_extraction",
                category="data",
                description=(
                    "Extract data from APIs and web sources, "
                    "then clean and validate structured datasets."
                ),
                capability="web_data_extraction",
                executor="web_data_extraction_executor",
                inputs=[
                    "HTTP or HTTPS data source",
                    "output path",
                    "report path",
                ],
                deliverables=[
                    "cleaned dataset",
                    "data quality report",
                ],
                verification=[
                    "source preservation",
                    "validation",
                    "quality scoring",
                ],
                risk_level="medium",
                autonomy="approval_required",
                matching_skills=[
                    "web_data_extraction",
                    "web_scraping",
                    "data_extraction",
                    "data_cleaning",
                    "data_validation",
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
                + "/natural-language-skills.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="API Data Cleaning Specialist",
                source_name="local_natural_language_test",
                source_type="test_web",
                category="data",
                estimated_amount=500,
                currency="ZAR",
            )

            assert result["status"] == "candidate_created"

            candidate = result["candidate"]
            specification = candidate["metadata"][
                "requirement_specification"
            ]

            assert any(
                "extract data from an api" in task.lower()
                for task in specification["requested_tasks"]
            )

            assert candidate["skills"] == [
                "data_cleaning",
                "data_extraction",
            ]

            assert candidate["service_match"]["match"] is True

            assert (
                candidate["service_match"]["service"]
                == "web_data_extraction"
            )

            assert candidate["next_action"] == "hold"

        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)

def test_discover_url_blocks_non_individual_source():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "jobs.html")

        with open(page_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                <body>
                    <h1>Remote Jobs</h1>
                    <p>Search jobs and browse multiple opportunities.</p>
                    <article>Python Data Analyst — Remote</article>
                    <article>Python Developer — Remote</article>
                    <article>Data Cleaning Specialist — Remote</article>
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
                description="Clean and validate datasets.",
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
                + "/jobs.html"
            )

            result = discovery.discover_url(
                url=url,
                lane="xyfuss_capability",
                title="Remote Jobs",
                source_name="local_index_test",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                ],
                estimated_amount=500,
                currency="ZAR",
            )

            assert result["status"] == "index_expanded"
            assert (
                result["source_classification"]["page_type"]
                == "opportunity_index"
            )
            assert "candidate" not in result
            assert result["child_urls"] == []
            assert result["child_results"] == []
            assert len(evidence_engine.records) == 1
        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)



def test_discover_url_expands_index_and_investigates_child_opportunity():
    with tempfile.TemporaryDirectory() as temp_dir:
        index_path = os.path.join(temp_dir, "jobs.html")
        child_path = os.path.join(temp_dir, "jobs", "python-data.html")
        os.makedirs(os.path.dirname(child_path), exist_ok=True)

        with open(index_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                  <body>
                    <h1>Remote Jobs</h1>
                    <p>Browse multiple opportunities.</p>
                    <a href="/jobs/python-data.html">
                        Python Data Quality Contract
                    </a>
                    <a href="/about.html">About</a>
                </body>
                </html>
                """
            )

        with open(child_path, "w", encoding="utf-8") as file:
            file.write(
                """
                <html>
                  <head>
                    <title>Python Data Quality Contract</title>
                  </head>
                  <body>
                    <h1>Python Data Quality Contract</h1>
                    <p>
                      A client needs data cleaning and validation services.
                    </p>
                    <p>
                      This is a freelance project. Contact us for the project.
                    </p>
                    <p>Payment: ZAR 500.</p>
                    <p>Applications are currently open.</p>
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

            index_url = (
                "http://127.0.0.1:"
                + str(server.server_port)
                + "/jobs.html"
            )
            child_url = (
                "http://127.0.0.1:"
                + str(server.server_port)
                + "/jobs/python-data.html"
            )

            result = discovery.discover_url(
                url=index_url,
                lane="xyfuss_capability",
                title="Remote Jobs",
                source_name="local_index_expansion_test",
                source_type="test_web",
                category="data",
                skills=[
                    "data_cleaning",
                    "data_validation",
                ],
                estimated_amount=500,
                currency="ZAR",
                provider_description=(
                    "PARENT_SEARCH_SNIPPET_MUST_NOT_ENTER_CHILD"
                ),
                metadata={
                    "description_provenance": "search_result",
                    "parent_search_evidence": (
                        "PARENT_SEARCH_EVIDENCE_MUST_NOT_ENTER_CHILD"
                    ),
                },
            )

            assert result["status"] == "index_expanded"
            assert "candidate" not in result
            assert result["child_urls"] == [child_url]
            assert len(result["child_results"]) == 1

            child_result = result["child_results"][0]
            assert child_result["status"] == "candidate_created"

            candidate = child_result["candidate"]
            assert candidate["url"] == child_url
            assert (
                candidate["metadata"].get("description_provenance")
                != "search_result"
            )
            assert (
                "parent_search_evidence"
                not in candidate["metadata"]
            )
            assert (
                "PARENT_SEARCH_SNIPPET_MUST_NOT_ENTER_CHILD"
                not in candidate["description"]
            )
            assert candidate["metadata"]["discovery_parent_url"] == index_url
            assert (
                candidate["metadata"]["discovery_source_page_type"]
                == "opportunity_index"
            )
            assert (
                candidate["metadata"]["discovery_relation"]
                == "index_child"
            )
            assert candidate["metadata"]["index_expansion_depth"] == 1

            assert (
                candidate["metadata"]["source_classification"]["page_type"]
                == "individual_opportunity"
            )

            assert len(evidence_engine.records) == 2
            assert {
                record["supporting_evidence"]["url"]
                for record in evidence_engine.records
            } == {index_url, child_url}

            assert all(
                child["status"] != "index_expanded"
                for child in result["child_results"]
            )
        finally:
            server.shutdown()
            server.server_close()
            os.chdir(original_directory)


def test_qualify_work_opportunity_is_type_aware():
    discovery = object.__new__(WorkOpportunityDiscovery)

    employment_specification = {
        "requested_tasks": ["a full-time Data Analyst"],
        "required_deliverables": [],
        "output_format": [],
        "payment_terms": [],
        "workload": [],
        "acceptance_criteria": [],
        "deadline": None,
        "client_instructions": [],
        "requirements_by_dimension": {
            "employment_condition": [
                {
                    "status": "OBSERVED",
                    "statement": "full-time",
                }
            ],
            "employment_information": [
                {
                    "status": "OBSERVED",
                    "statement": "job title: Data Analyst",
                }
            ],
        },
        "original_request": (
            "We need a full-time Data Analyst. "
            "The job title is Data Analyst."
        ),
    }

    employment_classification = {
        "opportunity_type": "employment",
    }

    employment_result = discovery.qualify_work_opportunity(
        employment_specification,
        employment_classification,
        temporal_availability={
            "current_availability": "likely_available",
            "freshness_status": "fresh",
            "availability_basis": ["future_closing_date"],
        },
        application_mode={
            "mode": "application",
            "application_indicator": ["apply"],
            "direct_indicator": [],
        },
    )

    assert employment_result["qualified"] is True
    assert employment_result["opportunity_type"] == "employment"

    other_work_specification = {
        "requested_tasks": [],
        "required_deliverables": [],
        "output_format": [],
        "payment_terms": [],
        "workload": [],
        "acceptance_criteria": [],
        "deadline": None,
        "client_instructions": [],
        "requirements_by_dimension": {
            "candidate_requirements": [
                {
                    "status": "OBSERVED",
                    "statement": (
                        "Paid data-entry work for a local business. "
                        "Contact the business to apply."
                    ),
                }
            ],
        },
        "original_request": (
            "Paid data-entry work for a local business. "
            "Contact the business to apply."
        ),
    }

    other_work_classification = {
        "opportunity_type": "other_legitimate_work",
    }

    other_work_result = discovery.qualify_work_opportunity(
        other_work_specification,
        other_work_classification,
        temporal_availability={
            "current_availability": "likely_available",
            "freshness_status": "fresh",
            "availability_basis": ["text_open_indicator"],
        },
        application_mode={
            "mode": "application",
            "application_indicator": ["apply"],
            "direct_indicator": [],
        },
    )

    assert other_work_result["qualified"] is True
    assert other_work_result["opportunity_type"] == "other_legitimate_work"

    informational_specification = {
        "requested_tasks": [],
        "required_deliverables": [],
        "output_format": [],
        "payment_terms": [],
        "workload": [],
        "acceptance_criteria": [],
        "deadline": None,
        "client_instructions": [],
        "requirements_by_dimension": {
            "candidate_requirements": [],
        },
        "original_request": (
            "This page explains data analytics concepts "
            "and industry trends."
        ),
    }

    informational_classification = {
        "opportunity_type": "unknown",
    }

    informational_result = discovery.qualify_work_opportunity(
        informational_specification,
        informational_classification,
    )

    assert informational_result["qualified"] is False




def test_structured_compensation_without_currency_is_unknown_currency():
    compensation = WorkOpportunityDiscovery._structured_compensation({
        "records": [
            {
                "@type": "JobPosting",
                "baseSalary": {
                    "@type": "MonetaryAmount",
                    "value": {
                        "@type": "QuantitativeValue",
                        "value": 500,
                        "unitText": "HOUR",
                    },
                },
            }
        ]
    })

    assert compensation["status"] == "unknown_currency"
    assert compensation["amount_min"] == 500.0
    assert compensation["amount_max"] == 500.0
    assert compensation["currency"] is None
    assert compensation["basis"] == "hourly"


def test_structured_compensation_rejects_unsupported_currency_code():
    compensation = WorkOpportunityDiscovery._structured_compensation({
        "records": [
            {
                "@type": "JobPosting",
                "baseSalary": {
                    "@type": "MonetaryAmount",
                    "currency": "XYZ",
                    "value": {
                        "@type": "QuantitativeValue",
                        "value": 500,
                        "unitText": "HOUR",
                    },
                },
            }
        ]
    })

    assert compensation["status"] == "ambiguous_currency"
    assert compensation["amount_min"] == 500.0
    assert compensation["amount_max"] == 500.0
    assert compensation["currency"] is None
    assert compensation["basis"] == "hourly"
    assert "XYZ" in compensation["observed_text"]

def test_page_text_compensation_preserves_ambiguous_dollar_range():
    compensation = WorkOpportunityDiscovery._page_text_compensation(
        "Compensation: $20 to $65 per hour"
    )

    assert compensation["status"] == "ambiguous_currency"
    assert compensation["amount_min"] == 20.0
    assert compensation["amount_max"] == 65.0
    assert compensation["currency"] is None
    assert compensation["currency_symbol"] == "$"
    assert compensation["basis"] == "hourly"


def test_page_text_compensation_recognizes_explicit_usd():
    compensation = WorkOpportunityDiscovery._page_text_compensation(
        "Rate: USD 20 per hour"
    )

    assert compensation["status"] == "known"
    assert compensation["amount_min"] == 20.0
    assert compensation["amount_max"] == 20.0
    assert compensation["currency"] == "USD"
    assert compensation["basis"] == "hourly"



def test_page_text_compensation_does_not_extract_year_from_month_name():
    compensation = WorkOpportunityDiscovery._page_text_compensation(
        "Data Analysis Jobs for October 2026"
    )

    assert compensation["status"] == "unknown"
    assert compensation["amount_min"] is None
    assert compensation["amount_max"] is None
    assert compensation["currency"] is None

def test_page_text_compensation_keeps_missing_pay_unknown():
    compensation = WorkOpportunityDiscovery._page_text_compensation(
        "Volunteer opportunity with no advertised compensation"
    )

    assert compensation["status"] == "unknown"
    assert compensation["amount_min"] is None
    assert compensation["amount_max"] is None
    assert compensation["currency"] is None


def test_requirement_input_uses_search_description_as_unverified_fallback():
    """Search descriptions may start an investigation, but are not verified evidence."""
    requirement_input = WorkOpportunityDiscovery._build_requirement_input(
        provider_description="Data analyst needed for a remote contract.",
        description_provenance="search_result",
        structured_job_description="",
        structured_job_text="",
        page_text="",
    )

    assert requirement_input
    assert "Data analyst needed for a remote contract." in requirement_input
    assert "unverified" in requirement_input.lower()



def test_discover_url_records_explicit_apply_link_without_proving_availability():
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = os.path.join(temp_dir, "apply-link-job.html")
        page = """
<html>
  <head>
    <title>Python Data Quality Contract</title>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "JobPosting",
      "title": "Python Data Quality Contract",
      "description": "A client needs freelance data cleaning and validation services.",
      "hiringOrganization": {
        "@type": "Organization",
        "name": "Example Data Company"
      }
    }
    </script>
  </head>
  <body>
    <h1>Python Data Quality Contract</h1>
    <p>A client needs freelance data cleaning and validation services.</p>
    <a href="/jobs/apply">Apply Now</a>
  </body>
</html>
"""
        with open(page_path, "w", encoding="utf-8") as handle:
            handle.write(page)

        server = ThreadingHTTPServer(("127.0.0.1", 0), SilentHandler)
        original_directory = os.getcwd()
        os.chdir(temp_dir)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            registry = WorkServiceRegistry(
                file_path=os.path.join(temp_dir, "work_services.json")
            )
            registry.register(
                name="data_quality",
                category="data",
                description=(
                    "Profile, clean, validate, reconcile, and analyze datasets."
                ),
                capability="data_intelligence",
                executor="data_job_orchestrator",
                inputs=["CSV or JSON dataset"],
                deliverables=["cleaned dataset", "data quality report"],
                verification=["validation", "quality scoring"],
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
                file_path=os.path.join(temp_dir, "work_candidates.json"),
            )
            collector = GlobalCollector(timeout=5, max_content_bytes=50000)
            evidence_engine = EvidenceEngine(
                registry=registry,
                file_path=os.path.join(temp_dir, "evidence.json"),
            )
            discovery = WorkOpportunityDiscovery(
                collector=collector,
                work_hunter=hunter,
                evidence_engine=evidence_engine,
            )

            base_url = f"http://127.0.0.1:{server.server_port}"
            result = discovery.discover_url(
                url=f"{base_url}/apply-link-job.html",
                lane="xyfuss_capability",
                title="Python Data Quality Contract",
                source_name="local_apply_link_test",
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
            metadata = result["candidate"]["metadata"]

            assert metadata["application_link_observed"] is True
            assert any(
                item.get("text", "").strip().lower() == "apply now"
                and item.get("url") == f"{base_url}/jobs/apply"
                for item in metadata["application_link_evidence"]
            )

            # An application link is evidence of a path, not proof that
            # the role is still open or that the application endpoint works.
            assert metadata["current_availability"] == "unknown"
            assert metadata["freshness_status"] == "unknown"

        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
            os.chdir(original_directory)

def test_application_classifier_recognises_explicit_apply_link():
    discovery = WorkOpportunityDiscovery.__new__(
        WorkOpportunityDiscovery
    )

    result = discovery.classify_application_mode(
        "Senior Engagement Manager",
        links=[
            {
                "text": "Apply Now",
                "url": "https://example.com/jobs/apply",
            }
        ],
    )

    assert result["mode"] == "application"
    assert result["application_link_observed"] is True
    assert result["application_link_evidence"] == [
        {
            "text": "Apply Now",
            "url": "https://example.com/jobs/apply",
        }
    ]


def test_application_classifier_ignores_generic_links():
    discovery = WorkOpportunityDiscovery.__new__(
        WorkOpportunityDiscovery
    )

    result = discovery.classify_application_mode(
        "Senior Engagement Manager",
        links=[
            {
                "text": "Company website",
                "url": "https://example.com/careers",
            }
        ],
    )

    assert result["mode"] == "unknown"
    assert result["application_link_observed"] is False
    assert result["application_link_evidence"] == []


def test_application_classifier_preserves_text_only_compatibility():
    discovery = WorkOpportunityDiscovery.__new__(
        WorkOpportunityDiscovery
    )

    result = discovery.classify_application_mode("Apply now for this job")

    assert result["mode"] == "application"
    assert result["application_indicator"] is True
    assert result["direct_indicator"] is False


@pytest.mark.parametrize(
    "job_type",
    [
        "JobPosting",
        "https://schema.org/JobPosting",
        "http://schema.org/JobPosting",
    ],
)
def test_structured_job_description_accepts_schema_jobposting_types(job_type):
    result = WorkOpportunityDiscovery._structured_job_description(
        {
            "records": [
                {
                    "@type": job_type,
                    "description": "Applicants based in South Africa are welcome.",
                }
            ]
        }
    )

    assert "South Africa" in result


@pytest.mark.parametrize(
    "job_type",
    [
        "JobPosting",
        "https://schema.org/JobPosting",
        "http://schema.org/JobPosting",
    ],
)
def test_structured_job_text_accepts_schema_jobposting_types(job_type):
    result = WorkOpportunityDiscovery._structured_job_text(
        {
            "records": [
                {
                    "@type": job_type,
                    "title": "Remote Data Analyst",
                    "description": "Applicants based in South Africa are welcome.",
                }
            ]
        }
    )

    assert "Remote Data Analyst" in result
    assert "South Africa" in result


@pytest.mark.parametrize(
    "job_type",
    [
        "JobPosting",
        "https://schema.org/JobPosting",
        "https://schema.org/v1#JobPosting",
    ],
)
def test_geographic_eligibility_accepts_supported_jobposting_types(job_type):
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {
            "records": [
                {
                    "@type": job_type,
                    "applicantLocationRequirements": [
                        {"@type": "Country", "name": "South Africa"}
                    ],
                }
            ]
        }
    )

    assert result == "eligible"


def test_geographic_eligibility_accepts_explicit_south_africa():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {
            "records": [
                {
                    "@type": "JobPosting",
                    "jobLocationType": "TELECOMMUTE",
                    "applicantLocationRequirements": [
                        {"@type": "Country", "name": "South Africa"}
                    ],
                }
            ]
        }
    )

    assert result == "eligible"


def test_geographic_eligibility_remains_unknown_without_location_rules():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {
            "records": [
                {
                    "@type": "JobPosting",
                    "jobLocationType": "TELECOMMUTE",
                }
            ]
        }
    )

    assert result == "unknown"


def test_other_applicant_locations_do_not_prove_south_african_eligibility():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {
            "records": [
                {
                    "@type": "JobPosting",
                    "jobLocationType": "TELECOMMUTE",
                    "applicantLocationRequirements": [
                        {"@type": "Country", "name": "Germany"}
                    ],
                }
            ]
        }
    )

    assert result == "unknown"


def test_geographic_eligibility_rejects_explicit_eu_only_remote_role():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {},
        description=(
            "This role is available remotely within the EU only."
        ),
    )
    assert result == "ineligible"


def test_geographic_eligibility_rejects_eea_uk_only_role():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {},
        description="This remote role is available to applicants in the EEA/UK only.",
    )

    assert result == "ineligible"


def test_geographic_eligibility_rejects_explicit_country_restriction():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {},
        description=(
            "Applicants must reside in Germany or Switzerland."
        ),
    )
    assert result == "ineligible"


def test_geographic_eligibility_stays_unknown_for_unrestricted_remote_role():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {},
        description="This is a fully remote software engineering role.",
    )
    assert result == "unknown"


def test_geographic_eligibility_accepts_explicit_south_africa_description():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {},
        description=(
            "Applicants based in South Africa are welcome to apply."
        ),
    )
    assert result == "eligible"


def test_geographic_eligibility_does_not_override_conflicting_restriction():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {},
        description=(
            "South African applicants are welcome, but this role is "
            "restricted to EU residents only."
        ),
    )
    assert result == "unknown"


@pytest.mark.parametrize(
    ("requirement_text", "expected_status"),
    [
        (
            "No certificate or formal qualification is required; "
            "practical data-entry skills are sufficient.",
            "not_required",
        ),
        (
            "Applicants must hold a valid professional certificate.",
            "required",
        ),
        (
            "A degree is not required, but applicants must hold a "
            "professional certificate.",
            "required",
        ),
        (
            "The certificate is required, but a certificate is not required.",
            "unknown",
        ),
        (
            "Paid data-entry work. Practical skills are useful.",
            "unknown",
        ),
    ],
)
def test_qualification_reports_certificate_requirement_status(
    requirement_text,
    expected_status,
):
    discovery = object.__new__(WorkOpportunityDiscovery)
    specification = {
        "requested_tasks": ["Data entry"],
        "required_deliverables": [],
        "output_format": [],
        "payment_terms": [],
        "workload": [],
        "acceptance_criteria": [],
        "deadline": None,
        "client_instructions": [],
        "unknowns": [],
        "investigation_status": "sufficient_for_scope_review",
        "requirements_by_dimension": {
            "candidate_requirements": [
                {
                    "status": "OBSERVED",
                    "statement": requirement_text,
                }
            ],
        },
        "original_request": requirement_text,
    }

    result = discovery.qualify_work_opportunity(
        specification,
        {"opportunity_type": "gig_microtask"},
    )

    assert result.get("certificate_requirement", {}).get("status") == (
        expected_status
    )


def test_geographic_eligibility_keeps_conflicting_structured_restriction_unknown():
    result = WorkOpportunityDiscovery._assess_geographic_eligibility(
        {
            "records": [
                {
                    "@type": "JobPosting",
                    "applicantLocationRequirements": [
                        {"@type": "Country", "name": "South Africa"}
                    ],
                }
            ]
        },
        description="This role is restricted to EU residents only.",
    )

    assert result == "unknown"
