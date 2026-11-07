import unittest

import pytest
from urllib.parse import urlparse
import core.global_collector as global_collector_module

from core.work_opportunity_discovery_coordinator import (
    WorkOpportunityDiscoveryCoordinator,
)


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



class FakeProvider:
    def __init__(self, name):
        self.name = name
        self.queries = []

    def search(self, query, **kwargs):
        self.queries.append((query, kwargs))
        return []


class FakeURLDiscovery:
    def search(self, provider, query, **kwargs):
        results = provider.search(query, **kwargs)
        return {
            "accepted": results,
            "rejected": [],
            "accepted_count": len(results),
            "rejected_count": 0,
        }


class FakeWorkDiscovery:
    pass


class WorkOpportunityDiscoveryCoordinatorTests(unittest.TestCase):

    def make_coordinator(self):
        searxng = FakeProvider("searxng")
        freelancer = FakeProvider("freelancer")

        coordinator = WorkOpportunityDiscoveryCoordinator(
            search_provider=searxng,
            search_providers={
                "searxng": searxng,
                "freelancer": freelancer,
            },
            url_discovery=FakeURLDiscovery(),
            work_discovery=FakeWorkDiscovery(),
        )

        return coordinator, searxng, freelancer

    def test_existing_default_provider_behavior_is_preserved(self):
        coordinator, searxng, freelancer = self.make_coordinator()

        result = coordinator.discover("python")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(searxng.queries), 1)
        self.assertEqual(searxng.queries[0][0], "python")
        self.assertEqual(len(freelancer.queries), 0)

    def test_named_provider_uses_same_discovery_pipeline(self):
        coordinator, searxng, freelancer = self.make_coordinator()

        result = coordinator.discover(
            "python data",
            provider="freelancer",
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(searxng.queries), 0)
        self.assertEqual(len(freelancer.queries), 1)
        self.assertEqual(
            freelancer.queries[0][0],
            "python data",
        )

    def test_provider_failure_is_recorded_in_run_history(self):
        coordinator, searxng, _ = self.make_coordinator()

        def fail_search(query, **kwargs):
            raise RuntimeError("provider unavailable")

        searxng.search = fail_search

        result = coordinator.discover("python")

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["query"], "python")
        self.assertIn("provider unavailable", result["error"])
        self.assertIs(coordinator.last_run, result)
        self.assertEqual(len(coordinator.runs), 1)

    def test_unknown_provider_is_rejected(self):
        coordinator, _, _ = self.make_coordinator()

        with self.assertRaisesRegex(
            ValueError,
            "Unknown search provider: missing",
        ):
            coordinator.discover(
                "python",
                provider="missing",
            )

    def test_discover_many_deduplicates_across_queries(self):
        coordinator, searxng, _ = self.make_coordinator()
        coordinator.work_discovery.work_hunter = type(
            "FakeWorkHunter", (), {"VALID_LANES": set()}
        )()
        investigated = []

        def discover_url(**kwargs):
            investigated.append(kwargs["url"])
            return {"url": kwargs["url"], "status": "investigated"}

        coordinator.work_discovery.discover_url = discover_url

        listing = {
            "url": "https://example.com/opportunity",
            "title": "Python data work",
            "source": "test",
            "source_type": "job_board",
        }

        def search(query, **kwargs):
            searxng.queries.append((query, kwargs))
            return [dict(listing)]

        searxng.search = search

        result = coordinator.discover_many(["python", "data"], max_results=5)

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["investigated_count"], 1)
        self.assertEqual(investigated, ["https://example.com/opportunity"])
        self.assertEqual(len(searxng.queries), 2)

    def test_discover_many_continues_after_one_query_fails(self):
        coordinator, searxng, _ = self.make_coordinator()
        coordinator.work_discovery.work_hunter = type(
            "FakeWorkHunter", (), {"VALID_LANES": set()}
        )()
        investigated = []

        def discover_url(**kwargs):
            investigated.append(kwargs["url"])
            return {"url": kwargs["url"], "status": "investigated"}

        coordinator.work_discovery.discover_url = discover_url

        listing = {
            "url": "https://example.com/python-work",
            "title": "Python work",
            "source": "test",
            "source_type": "job_board",
        }

        def search(query, **kwargs):
            searxng.queries.append((query, kwargs))
            if query == "python":
                raise RuntimeError("temporary search failure")
            return [dict(listing)]

        searxng.search = search

        result = coordinator.discover_many(["python", "data"], max_results=5)

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["investigated_count"], 1)
        self.assertEqual(investigated, ["https://example.com/python-work"])
        self.assertTrue(
            any("temporary search failure" in item.get("error", "")
                for item in result["failures"])
        )
        self.assertEqual(len(searxng.queries), 2)

    def test_discover_reports_partial_when_one_investigation_fails(self):
        coordinator, searxng, _ = self.make_coordinator()
        coordinator.work_discovery.work_hunter = type(
            "FakeWorkHunter", (), {"VALID_LANES": set()}
        )()

        listings = [
            {
                "url": "https://example.com/broken",
                "title": "Broken listing",
                "source": "test",
                "source_type": "job_board",
            },
            {
                "url": "https://example.com/working",
                "title": "Working listing",
                "source": "test",
                "source_type": "job_board",
            },
        ]
        searxng.search = lambda query, **kwargs: listings

        def investigate(**kwargs):
            if kwargs["url"].endswith("/broken"):
                raise RuntimeError("page collector failed")
            return {"status": "candidate_created", "url": kwargs["url"]}

        coordinator.work_discovery.discover_url = investigate

        result = coordinator.discover("data quality")

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["investigated_count"], 1)
        self.assertEqual(result["failure_count"], 1)
        self.assertIn("page collector failed", result["failures"][0]["error"])
        self.assertEqual(result["provider"], "default")

    def test_discover_fails_when_every_accepted_listing_fails(self):
        coordinator, searxng, _ = self.make_coordinator()
        coordinator.work_discovery.work_hunter = type(
            "FakeWorkHunter", (), {"VALID_LANES": set()}
        )()
        searxng.search = lambda query, **kwargs: [
            {
                "url": "https://example.com/broken",
                "title": "Broken listing",
                "source": "test",
                "source_type": "job_board",
            }
        ]
        coordinator.work_discovery.discover_url = lambda **kwargs: (
            (_ for _ in ()).throw(RuntimeError("collector unavailable"))
        )

        result = coordinator.discover("data quality")

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["investigated_count"], 0)
        self.assertEqual(result["failure_count"], 1)
        self.assertIn("All accepted listings failed", result["error"])

    def test_discover_many_deduplicates_same_url_with_different_ids(self):
        coordinator, searxng, _ = self.make_coordinator()
        coordinator.work_discovery.work_hunter = type(
            "FakeWorkHunter", (), {"VALID_LANES": set()}
        )()
        investigated = []
        coordinator.work_discovery.discover_url = lambda **kwargs: (
            investigated.append(kwargs["url"]) or {"status": "investigated"}
        )

        def search(query, **kwargs):
            return [{
                "candidate_id": "listing-" + query,
                "url": "https://example.com/shared-listing",
                "title": "Shared listing",
                "source": "test",
                "source_type": "job_board",
            }]

        searxng.search = search
        result = coordinator.discover_many(["python", "data"])

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["accepted_count"], 1)
        self.assertEqual(result["rejected_count"], 1)
        self.assertEqual(result["investigated_count"], 1)
        self.assertEqual(
            investigated,
            ["https://example.com/shared-listing"],
        )

    def test_discover_many_preserves_case_sensitive_url_paths(self):
        coordinator, searxng, _ = self.make_coordinator()
        coordinator.work_discovery.work_hunter = type(
            "FakeWorkHunter", (), {"VALID_LANES": set()}
        )()
        investigated = []
        coordinator.work_discovery.discover_url = lambda **kwargs: (
            investigated.append(kwargs["url"]) or {"status": "investigated"}
        )

        listings = [
            {
                "candidate_id": "upper",
                "url": "https://example.com/Job",
                "title": "Uppercase path listing",
                "source": "test",
                "source_type": "job_board",
            },
            {
                "candidate_id": "lower",
                "url": "https://example.com/job",
                "title": "Lowercase path listing",
                "source": "test",
                "source_type": "job_board",
            },
        ]
        searxng.search = lambda query, **kwargs: listings
        result = coordinator.discover_many(["python"])

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["investigated_count"], 2)
        self.assertEqual(
            investigated,
            [
                "https://example.com/Job",
                "https://example.com/job",
            ],
        )

    def test_status_reports_registered_providers(self):
        coordinator, _, _ = self.make_coordinator()

        providers = coordinator.status()["providers"]

        self.assertEqual(
            providers,
            ["default", "freelancer", "searxng"],
        )



    def test_real_discovery_pipeline_expands_index_into_child_opportunity(self):
        import os
        import tempfile
        import threading
        from pathlib import Path
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

        from core.evidence_engine import EvidenceEngine
        from core.global_collector import GlobalCollector
        from core.work_hunter import WorkHunter
        from core.work_opportunity_discovery import WorkOpportunityDiscovery
        from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery
        from core.work_service_matcher import WorkServiceMatcher
        from core.work_service_registry import WorkServiceRegistry

        class SilentHandler(SimpleHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

        class Provider:
            def search(self, query, **kwargs):
                return [
                    {
                        "url": self.url,
                        "title": "Python Jobs Board",
                        "source": "integration_provider",
                        "source_type": "search_engine",
                        "lane": "xyfuss_capability",
                        "metadata": {
                            "search_query": query,
                        },
                    }
                ]

        with tempfile.TemporaryDirectory() as temp_dir:
            index_path = os.path.join(temp_dir, "jobs.html")
            child_path = os.path.join(
                temp_dir,
                "jobs",
                "python-data-quality.html",
            )

            os.makedirs(os.path.dirname(child_path), exist_ok=True)

            Path(index_path).write_text(
                """
                <html>
                  <body>
                    <h1>Python Jobs Board</h1>
                    <p>Multiple remote jobs are available.</p>
                    <a href="/jobs/python-data-quality.html">
                        Python Data Quality Contract
                    </a>
                    <a href="/about.html">About</a>
                  </body>
                </html>
                """,
                encoding="utf-8",
            )

            Path(child_path).write_text(
                """
                <html>
                  <body>
                    <h1>Python Data Quality Contract</h1>
                    <p>
                      A client needs data cleaning and validation services.
                    </p>
                    <p>
                      This is a freelance project. Applications are currently open.
                    </p>
                    <p>Payment: ZAR 500.</p>
                    <p>Applications are currently open. Apply now.</p>
                  </body>
                </html>
                """,
                encoding="utf-8",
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
                    legitimacy_assessor=None,
                    file_path=os.path.join(
                        temp_dir,
                        "work_candidates.json",
                    ),
                )

                class PassingLegitimacyAssessor:
                    def assess(self, candidate):
                        return {
                            "status": "pass",
                            "risk_level": "low",
                            "confidence": "HIGH",
                            "reasons": [
                                "integration test legitimacy pass",
                            ],
                            "warning_signals": [],
                            "required_checks": [],
                            "recommendation": "approval_required",
                        }

                hunter.legitimacy_assessor = PassingLegitimacyAssessor()

                collector = GlobalCollector(
                    timeout=5,
                    max_content_bytes=50000,
                )

                work_discovery = WorkOpportunityDiscovery(
                    collector=collector,
                    work_hunter=hunter,
                    evidence_engine=evidence_engine,
                )

                provider = Provider()
                provider.url = (
                    "http://127.0.0.1:"
                    + str(server.server_port)
                    + "/jobs.html"
                )

                coordinator = WorkOpportunityDiscoveryCoordinator(
                    search_provider=provider,
                    url_discovery=WorkOpportunityURLDiscovery(),
                    work_discovery=work_discovery,
                )

                result = coordinator.discover(
                    "python data quality freelance work"
                )

                self.assertEqual(result["status"], "completed")
                self.assertEqual(result["accepted_count"], 1)
                self.assertEqual(result["investigated_count"], 1)
                self.assertEqual(result["failure_count"], 0)

                investigation = result["investigations"][0]

                self.assertEqual(
                    investigation["status"],
                    "index_expanded",
                )
                self.assertEqual(
                    investigation["child_urls"],
                    [
                        (
                            "http://127.0.0.1:"
                            + str(server.server_port)
                            + "/jobs/python-data-quality.html"
                        )
                    ],
                )

                self.assertEqual(
                    len(investigation["child_results"]),
                    1,
                )

                child_result = investigation["child_results"][0]

                self.assertEqual(
                    child_result["status"],
                    "candidate_created",
                )

                candidate = child_result["candidate"]

                self.assertEqual(
                    candidate["url"],
                    (
                        "http://127.0.0.1:"
                        + str(server.server_port)
                        + "/jobs/python-data-quality.html"
                    ),
                )

                self.assertEqual(
                    candidate["next_action"],
                    "hold",
                )

                self.assertEqual(
                    candidate["metadata"]["discovery_parent_url"],
                    (
                        "http://127.0.0.1:"
                        + str(server.server_port)
                        + "/jobs.html"
                    ),
                )

                self.assertEqual(
                    candidate["metadata"]["discovery_relation"],
                    "index_child",
                )

                self.assertEqual(
                    candidate["metadata"]["index_expansion_depth"],
                    1,
                )

                self.assertEqual(
                    len(evidence_engine.records),
                    2,
                )

            finally:
                server.shutdown()
                server.server_close()
                os.chdir(original_directory)


    def test_real_discovery_pipeline_reaches_work_hunter(self):
        import os
        import tempfile
        import threading
        from pathlib import Path
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

        from core.evidence_engine import EvidenceEngine
        from core.global_collector import GlobalCollector
        from core.work_hunter import WorkHunter
        from core.work_opportunity_discovery import WorkOpportunityDiscovery
        from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery
        from core.work_service_matcher import WorkServiceMatcher
        from core.work_service_registry import WorkServiceRegistry

        class SilentHandler(SimpleHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

        class Provider:
            def search(self, query, **kwargs):
                return [
                    {
                        "url": self.url,
                        "title": "Data Quality Contract",
                        "source": "integration_provider",
                        "source_type": "web",
                        "lane": "xyfuss_capability",
                        "category": "data",
                        "metadata": {
                            "geographic_eligibility": "unknown",
                        },
                        "skills": [
                            "data_cleaning",
                            "data_validation",
                            "data_quality",
                            "data_analysis",
                        ],
                    }
                ]

        with tempfile.TemporaryDirectory() as temp_dir:
            page_path = os.path.join(temp_dir, "opportunity.html")

            Path(page_path).write_text(
                """
                <html>
                  <body>
                    <h1>Data Quality Contract</h1>
                    <p>
                      A client needs data cleaning and validation services.
                    </p>
                    <p>
                      This is a freelance project. Applications are currently open. Contact us for the project.
                    </p>
                    <p>Payment: ZAR 500.</p>
                  </body>
                </html>
                """,
                encoding="utf-8",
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
                    legitimacy_assessor=None,
                    file_path=os.path.join(
                        temp_dir,
                        "work_candidates.json",
                    ),
                )

                class PassingLegitimacyAssessor:
                    def assess(self, candidate):
                        return {
                            "status": "pass",
                            "risk_level": "low",
                            "confidence": "HIGH",
                            "reasons": [
                                "integration test legitimacy pass"
                            ],
                            "warning_signals": [],
                            "required_checks": [],
                            "recommendation": "approval_required",
                        }

                hunter.legitimacy_assessor = (
                    PassingLegitimacyAssessor()
                )

                collector = GlobalCollector(
                    timeout=5,
                    max_content_bytes=50000,
                )

                work_discovery = WorkOpportunityDiscovery(
                    collector=collector,
                    work_hunter=hunter,
                    evidence_engine=evidence_engine,
                )

                provider = Provider()
                provider.url = (
                    "http://127.0.0.1:"
                    + str(server.server_port)
                    + "/opportunity.html"
                )

                coordinator = WorkOpportunityDiscoveryCoordinator(
                    search_provider=provider,
                    url_discovery=WorkOpportunityURLDiscovery(),
                    work_discovery=work_discovery,
                )

                result = coordinator.discover(
                    "data quality freelance work"
                )

                self.assertEqual(result["status"], "completed")
                self.assertEqual(result["accepted_count"], 1)
                self.assertEqual(result["investigated_count"], 1)
                self.assertEqual(result["failure_count"], 0)

                investigation = result["investigations"][0]
                self.assertEqual(
                    investigation["status"],
                    "candidate_created",
                )

                candidate = investigation["candidate"]

                self.assertEqual(
                    candidate["metadata"]["geographic_eligibility"],
                    "unknown",
                )
                self.assertEqual(
                    candidate["lane"],
                    "xyfuss_capability",
                )
                self.assertTrue(
                    candidate["service_match"]["match"]
                )
                self.assertEqual(
                    candidate["next_action"],
                    "hold",
                )

                compensation = candidate["metadata"]["compensation"]
                self.assertEqual(compensation["status"], "known")
                self.assertEqual(compensation["amount_min"], 500)
                self.assertEqual(compensation["amount_max"], 500)
                self.assertEqual(compensation["currency"], "ZAR")

                self.assertEqual(
                    len(evidence_engine.records),
                    1,
                )
            finally:
                server.shutdown()
                server.server_close()
                os.chdir(original_directory)


if __name__ == "__main__":
    unittest.main()
