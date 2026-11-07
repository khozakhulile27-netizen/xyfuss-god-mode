import copy
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock

from core.kernel import XyfussKernel


class FakeConfiguration:
    def __init__(
        self,
        searxng_enabled=False,
        freelancer_enabled=False,
        himalayas_enabled=False,
    ):
        self.searxng_enabled = searxng_enabled
        self.freelancer_enabled = freelancer_enabled
        self.himalayas_enabled = himalayas_enabled

    def get(self, key, default=None):
        if key == "searxng_enabled":
            return self.searxng_enabled
        if key == "freelancer_enabled":
            return self.freelancer_enabled
        if key == "himalayas_enabled":
            return self.himalayas_enabled if self.himalayas_enabled is not None else default
        return default


class TestKernelLiveWorkDiscovery(unittest.TestCase):
    def setUp(self):
        self.kernel = XyfussKernel.__new__(XyfussKernel)
        self.kernel.configuration = FakeConfiguration(
            searxng_enabled=False
        )
        self.kernel.work_discovery_policy = Mock()
        self.kernel.work_discovery_policy.available_queries.return_value = [
            "Python",
            "data analyst",
            "data cleaning",
            "remote developer",
            "ecommerce",
            "digital marketing",
        ]
        self.kernel.work_opportunity_discovery_coordinator = Mock()

    def test_manual_discovery_uses_queries_from_available_services(self):
        self.kernel.work_discovery_policy.available_queries.return_value = [
            "legitimate remote Python debugging freelance work",
            "legitimate remote CSV data cleaning freelance work",
        ]
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = {
            "status": "completed",
            "investigations": [],
        }

        with redirect_stdout(io.StringIO()):
            self.kernel.discover_live_work_leads()

        self.kernel.work_opportunity_discovery_coordinator.discover_many.assert_called_once_with(
            [
                "legitimate remote Python debugging freelance work",
                "legitimate remote CSV data cleaning freelance work",
            ],
            provider="arbeitnow",
            max_results=5,
        )

    def test_manual_discovery_stops_when_no_supported_services_exist(self):
        self.kernel.work_discovery_policy.available_queries.return_value = []

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        self.assertIsNone(result)
        self.kernel.work_opportunity_discovery_coordinator.discover_many.assert_not_called()
        self.assertIn(
            "No supported production work services are available",
            output.getvalue(),
        )

    def test_manual_discovery_stops_when_policy_is_missing(self):
        del self.kernel.work_discovery_policy

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        self.assertIsNone(result)
        self.kernel.work_opportunity_discovery_coordinator.discover_many.assert_not_called()
        self.assertIn(
            "capability-based discovery policy is not connected",
            output.getvalue(),
        )

    def test_disabled_searxng_uses_arbeitnow_fallback(self):
        report = {
            "status": "completed",
            "searched_count": 2,
            "accepted_count": 1,
            "rejected_count": 1,
            "investigated_count": 1,
            "failure_count": 0,
            "investigations": [],
            "failures": [],
        }
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        self.assertIs(result, report)
        self.kernel.work_opportunity_discovery_coordinator.discover_many.assert_called_once_with(
            [
                "Python",
                "data analyst",
                "data cleaning",
                "remote developer",
                "ecommerce",
                "digital marketing",
            ],
            provider="arbeitnow",
            max_results=5,
        )
        message = output.getvalue().lower()
        self.assertIn("using arbeitnow", message)
        self.assertIn(
            "no applications were submitted",
            message,
        )
        self.assertIn(
            "no jobs were accepted automatically",
            message,
        )

    def test_enabled_freelancer_provider_is_selected(self):
        self.kernel.configuration = FakeConfiguration(
            freelancer_enabled=True
        )
        report = {
            "status": "completed",
            "searched_count": 1,
            "accepted_count": 1,
            "rejected_count": 0,
            "investigated_count": 1,
            "failure_count": 0,
            "investigations": [],
            "failures": [],
        }
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        self.assertIs(result, report)
        self.kernel.work_opportunity_discovery_coordinator.discover_many.assert_called_once_with(
            [
                "Python",
                "data analyst",
                "data cleaning",
                "remote developer",
                "ecommerce",
                "digital marketing",
            ],
            provider="freelancer",
            max_results=5,
        )
        self.assertIn("using freelancer", output.getvalue().lower())

    def test_freelancer_provider_takes_precedence_when_both_are_enabled(self):
        self.kernel.configuration = FakeConfiguration(
            searxng_enabled=True,
            freelancer_enabled=True,
        )
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = {
            "status": "completed",
            "investigations": [],
        }

        with redirect_stdout(io.StringIO()):
            self.kernel.discover_live_work_leads()

        self.assertEqual(
            self.kernel.work_opportunity_discovery_coordinator.discover_many.call_args.kwargs["provider"],
            "freelancer",
        )

    def test_himalayas_is_default_remote_jobs_provider_when_enabled(self):
        self.kernel.configuration = FakeConfiguration(
            himalayas_enabled=True
        )
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = {
            "status": "completed",
            "investigations": [],
        }

        with redirect_stdout(io.StringIO()):
            self.kernel.discover_live_work_leads()

        self.assertEqual(
            self.kernel.work_opportunity_discovery_coordinator.discover_many.call_args.kwargs["provider"],
            "himalayas",
        )

    def test_disabled_himalayas_falls_back_to_arbeitnow(self):
        self.kernel.configuration = FakeConfiguration(
            himalayas_enabled=False
        )
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = {
            "status": "completed",
            "investigations": [],
        }

        with redirect_stdout(io.StringIO()):
            self.kernel.discover_live_work_leads()

        self.assertEqual(
            self.kernel.work_opportunity_discovery_coordinator.discover_many.call_args.kwargs["provider"],
            "arbeitnow",
        )

    def test_enabled_search_returns_coordinator_report(self):
        self.kernel.configuration = FakeConfiguration(
            searxng_enabled=True
        )
        report = {
            "status": "completed",
            "searched_count": 2,
            "accepted_count": 1,
            "rejected_count": 1,
            "investigated_count": 1,
            "failure_count": 0,
            "investigations": [],
            "failures": [],
        }
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        self.assertIs(result, report)
        self.kernel.work_opportunity_discovery_coordinator.discover_many.assert_called_once_with(
            [
                "Python",
                "data analyst",
                "data cleaning",
                "remote developer",
                "ecommerce",
                "digital marketing",
            ],
            provider="searxng",
            max_results=5,
        )
        self.assertIn("Discovery status: completed", output.getvalue())


    def test_live_report_summarizes_geography_and_compensation(self):
        report = {
            "status": "completed",
            "searched_count": 3,
            "accepted_count": 3,
            "rejected_count": 0,
            "investigated_count": 3,
            "failure_count": 0,
            "investigations": [
                {
                    "candidate": {
                        "metadata": {
                            "geographic_eligibility": "eligible",
                            "compensation": {"status": "known"},
                        }
                    }
                },
                {
                    "candidate": {
                        "metadata": {
                            "geographic_eligibility": "ineligible",
                            "compensation": {"status": "unknown_currency"},
                        }
                    }
                },
                {
                    "candidate": {
                        "metadata": {
                            "geographic_eligibility": "unknown",
                            "compensation": {"status": "unknown"},
                        }
                    }
                },
            ],
            "failures": [],
        }
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.discover_live_work_leads()

        message = output.getvalue()
        self.assertIn("Geographic eligibility — eligible: 1", message)
        self.assertIn("Geographic eligibility — ineligible: 1", message)
        self.assertIn("Geographic eligibility — unknown: 1", message)
        self.assertIn("Compensation status — known: 1", message)
        self.assertIn("Compensation status — unknown_currency: 1", message)
        self.assertIn("Compensation status — unknown: 1", message)

    def test_live_report_summarizes_assessment_state(self):
        report = {
            "status": "completed",
            "searched_count": 3,
            "accepted_count": 3,
            "rejected_count": 0,
            "investigated_count": 3,
            "failure_count": 0,
            "investigations": [
                {
                    "candidate": {
                        "legitimacy_assessment": {
                            "status": "review",
                            "risk_level": "medium",
                            "reasons": ["Payment terms need verification"],
                        },
                        "evidence_assessment": {"status": "supported"},
                        "investigation_confidence": "MEDIUM",
                        "unknown_requirements": ["Confirm delivery deadline"],
                    }
                },
                {
                    "candidate": {
                        "legitimacy_assessment": {
                            "status": "blocked",
                            "risk_level": "high",
                        },
                        "evidence_assessment": {"status": "insufficient"},
                        "investigation_confidence": "LOW",
                        "unknown_requirements": [],
                    }
                },
                {
                    "candidate": {
                        "legitimacy_assessment": {
                            "status": "unknown",
                            "risk_level": "unknown",
                        },
                        "evidence_assessment": {"status": "unknown"},
                        "investigation_confidence": "unknown",
                        "unknown_requirements": ["Confirm payment terms"],
                    }
                },
            ],
            "failures": [],
        }

        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.discover_live_work_leads()

        message = output.getvalue()

        self.assertIn("Legitimacy — review: 1", message)
        self.assertIn("Legitimacy — blocked: 1", message)
        self.assertIn("Legitimacy — unknown: 1", message)

        self.assertIn("Risk level — medium: 1", message)
        self.assertIn("Risk level — high: 1", message)
        self.assertIn("Risk level — unknown: 1", message)

        self.assertIn("Evidence assessment — supported: 1", message)
        self.assertIn("Evidence assessment — insufficient: 1", message)
        self.assertIn("Evidence assessment — unknown: 1", message)

        self.assertIn("Investigation confidence — MEDIUM: 1", message)
        self.assertIn("Investigation confidence — LOW: 1", message)
        self.assertIn("Investigation confidence — unknown: 1", message)

        self.assertIn("Unknown requirements — with unknowns: 2", message)
        self.assertIn("Unknown requirements — none recorded: 1", message)

    def test_live_report_normalizes_partial_evidence_status(self):
        report = {
            "status": "completed",
            "searched_count": 1,
            "accepted_count": 1,
            "rejected_count": 0,
            "investigated_count": 1,
            "failure_count": 0,
            "investigations": [
                {
                    "candidate": {
                        "legitimacy_assessment": {
                            "status": "review",
                            "risk_level": "medium",
                        },
                        "evidence_assessment": {
                            "status": "partial",
                        },
                        "investigation_confidence": "MEDIUM",
                        "unknown_requirements": [],
                    }
                }
            ],
            "failures": [],
        }

        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.discover_live_work_leads()

        message = output.getvalue()

        self.assertIn("Evidence assessment — partially_supported: 1", message)
        self.assertNotIn("Evidence assessment — unknown: 1", message)

    def test_live_report_counts_explicit_qualification_results(self):
        report = {
            "status": "completed",
            "searched_count": 3,
            "accepted_count": 3,
            "rejected_count": 0,
            "investigated_count": 3,
            "failure_count": 0,
            "investigations": [
                {
                    "status": "candidate_created",
                    "candidate": {
                        "metadata": {
                            "qualification": {"qualified": True}
                        }
                    },
                },
                {
                    "status": "not_work_opportunity",
                    "qualification": {"qualified": False},
                },
                {
                    "status": "lane_unclassified",
                    "candidate": {"metadata": {}},
                },
            ],
            "failures": [],
        }
        self.kernel.work_opportunity_discovery_coordinator.discover_many.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        message = output.getvalue()
        self.assertIs(result, report)
        self.assertIn("Explicitly qualified: 1", message)
        self.assertIn("Explicitly unqualified: 1", message)
        self.assertIn("Qualification unresolved: 1", message)
        self.assertIn("No applications were submitted", message)

    def test_show_work_candidates_displays_saved_candidate_without_approval(self):
        candidate = {
            "candidate_id": "test-candidate-001",
            "title": "Python Data Quality Contract",
            "source": "Test Source",
            "url": "https://example.invalid/job",
            "status": "candidate",
            "next_action": "hold",
            "estimated_amount": 500,
            "currency": "ZAR",
            "metadata": {
                "geographic_eligibility": "eligible",
                "source_url": "https://himalayas.app",
            },
            "qualification": {
                "qualified": True,
                "reasons": ["Required skills identified"],
            },
            "legitimacy_assessment": {
                "status": "review",
                "risk_level": "medium",
                "reasons": ["Payment terms need verification"],
            },
            "investigation_status": "completed",
            "investigation_confidence": "MEDIUM",
            "unknown_requirements": ["Confirm delivery deadline"],
        }
        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = [candidate]

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_candidates()

        message = output.getvalue()
        self.assertIn("test-candidate-001", message)
        self.assertIn("Python Data Quality Contract", message)
        self.assertIn("Test Source", message)
        self.assertIn("Next action: hold", message)
        self.assertIn("500 ZAR", message)
        self.assertIn("Geographic eligibility: eligible", message)
        self.assertIn("Source site: https://himalayas.app", message)
        self.assertIn("not proof of genuine", message.lower())
        self.assertIn("Qualification: qualified", message)
        self.assertIn("Legitimacy: review", message)
        self.assertIn("Risk level: medium", message)
        self.assertIn("Investigation status: completed", message)
        self.assertIn("Investigation confidence: MEDIUM", message)
        self.assertIn("Confirm delivery deadline", message)
        self.assertIn("Payment terms need verification", message)
        self.kernel.work_hunter.request_candidate_promotion.assert_not_called()


    def test_prepare_work_mission_calls_runner_for_selected_existing_id(self):
        self.kernel.autonomous_work_orchestrator = Mock()
        self.kernel.autonomous_work_orchestrator.missions = [
            {
                "mission_id": "mission-test-001",
                "opportunity_id": "opp-test-001",
                "lane": "coding",
                "state": "QUALIFIED",
                "next_action": "prepare mission",
            }
        ]
        self.kernel.autonomous_work_mission_runner = Mock()
        self.kernel.autonomous_work_mission_runner.prepare_mission.return_value = {
            "status": "prepared",
            "mission": {
                "mission_id": "mission-test-001",
                "state": "MISSION_PREPARED",
                "next_action": "request approval",
            },
        }

        from unittest.mock import patch
        output = io.StringIO()
        with patch("builtins.input", return_value="mission-test-001"):
            with redirect_stdout(output):
                self.kernel.prepare_work_mission_interactively()

        self.kernel.autonomous_work_mission_runner.prepare_mission.assert_called_once_with(
            "mission-test-001"
        )
        self.assertIn("Preparation status: prepared", output.getvalue())
        self.assertIn("Human approval is still required", output.getvalue())

    def test_prepare_work_mission_handles_no_existing_missions(self):
        self.kernel.autonomous_work_orchestrator = Mock()
        self.kernel.autonomous_work_orchestrator.missions = []
        self.kernel.autonomous_work_mission_runner = Mock()

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.prepare_work_mission_interactively()

        self.kernel.autonomous_work_mission_runner.prepare_mission.assert_not_called()
        self.assertIn("No existing missions were found", output.getvalue())

    def test_show_qualified_opportunities_filters_and_displays_saved_records(self):
        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = [
            {
                "candidate_id": "qualified-001",
                "title": "Data Quality Contract",
                "source": "Test Source",
                "estimated_amount": 500,
                "currency": "ZAR",
                "qualification": {
                    "qualified": True,
                    "reason": "Saved work evidence supports qualification.",
                    "certificate_requirement": {
                        "status": "not_required",
                        "basis": "explicit_listing_statement",
                        "evidence": [
                            "No certificate is required for this work."
                        ],
                    },
                },
                "legitimacy_assessment": {
                    "status": "review",
                    "risk_level": "medium",
                    "reasons": ["Payment terms need checking"],
                },
                "evidence_assessment": {"status": "supported"},
                "service_match": {
                    "match": True,
                    "service": "Data Cleaning",
                    "matched_skills": ["data_cleaning"],
                    "missing_skills": ["client-specific format"],
                },
                "investigation_status": "completed",
                "investigation_confidence": "MEDIUM",
                "next_action": "hold",
                "unknown_requirements": ["Confirm delivery deadline"],
            },
            {
                "candidate_id": "unqualified-002",
                "title": "Unqualified candidate",
                "qualification": {"qualified": False},
            },
            {
                "candidate_id": "unknown-003",
                "title": "Unknown qualification",
            },
        ]

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_qualified_work_opportunities()

        message = output.getvalue()
        self.assertIn("qualified-001", message)
        self.assertIn("Data Quality Contract", message)
        self.assertIn("Qualification: qualified", message)
        self.assertIn("Qualification reason:", message)
        self.assertIn("Certificate requirement: not_required", message)
        self.assertIn(
            "Certificate evidence basis: explicit_listing_statement", message
        )
        self.assertIn(
            "Certificate evidence: No certificate is required for this work.",
            message,
        )
        self.assertIn("Legitimacy: review", message)
        self.assertIn("Risk level: medium", message)
        self.assertIn("Evidence assessment: supported", message)
        self.assertIn("Capability match: True", message)
        self.assertIn("Missing skills: client-specific format", message)
        self.assertIn("Next action: hold", message)
        self.assertIn("Confirm delivery deadline", message)
        self.assertNotIn("unqualified-002", message)
        self.assertNotIn("unknown-003", message)
        self.kernel.work_hunter.request_candidate_promotion.assert_not_called()

    def test_show_qualified_opportunities_supports_legacy_metadata(self):
        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = [
            {
                "candidate_id": "legacy-qualified",
                "metadata": {
                    "qualification": {
                        "qualified": True,
                        "reason": "Legacy saved qualification",
                    },
                },
                "next_action": "hold",
            },
        ]

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_qualified_work_opportunities()

        self.assertIn("legacy-qualified", output.getvalue())
        self.assertIn("Legacy saved qualification", output.getvalue())

    def test_show_qualified_opportunities_empty_list_is_read_only(self):
        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = [
            {"candidate_id": "not-qualified", "qualification": {"qualified": False}},
        ]

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_qualified_work_opportunities()

        self.assertIn("No explicitly qualified", output.getvalue())
        self.assertIn("No candidate was changed, approved, or executed.", output.getvalue())
        self.kernel.work_hunter.request_candidate_promotion.assert_not_called()

    def test_show_work_requirements_is_read_only(self):

        candidates = [
            {
                "candidate_id": "requirements-test-001",
                "title": "Sample Data Cleaning",
                "source": "Test Source",
                "url": "https://example.invalid/job",
                "metadata": {
                    "requirement_specification": {
                        "investigation_status": "needs_clarification",
                        "confidence": "partial",
                        "requested_tasks": ["Clean duplicate rows"],
                        "required_deliverables": ["Cleaned CSV"],
                        "unknowns": ["Deadline not provided"],
                        "evidence": [],
                    }
                },
            },
            {
                "candidate_id": "requirements-test-002",
                "title": "Missing Specification",
                "source": "Test Source",
                "url": "",
                "metadata": {},
                "unknown_requirements": ["Confirm output format"],
            },
        ]
        original = copy.deepcopy(candidates)

        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = candidates
        self.kernel.work_requirement_investigator = Mock()

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_requirements()

        message = output.getvalue()
        self.assertIn("WORK REQUIREMENTS REVIEW", message)
        self.assertIn("Clean duplicate rows", message)
        self.assertIn("Cleaned CSV", message)
        self.assertIn("Deadline not provided", message)
        self.assertIn("Requirement specification unavailable", message)
        self.assertIn("Confirm output format", message)
        self.assertIn("No candidate was changed", message)
        self.assertEqual(candidates, original)
        self.kernel.work_requirement_investigator.investigate.assert_not_called()


    def test_show_work_capability_matches_is_read_only(self):
        candidates = [
            {
                "candidate_id": "match-test-001",
                "title": "Python Data Quality Contract",
                "source": "Test Source",
                "skills": ["data_cleaning"],
                "metadata": {},
                "status": "candidate",
            }
        ]
        original = copy.deepcopy(candidates)

        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = candidates

        self.kernel.work_service_matcher = Mock()
        self.kernel.work_service_matcher.status.return_value = {
            "service_count": 1,
            "services": ["Data Cleaning"],
        }
        self.kernel.work_service_matcher.match_opportunity.return_value = [
            {
                "service": "Data Cleaning",
                "capability": "data_quality",
                "coverage": 1.0,
                "matched_skills": ["data_cleaning"],
                "missing_skills": [],
                "input_compatibility": {
                    "status": "not_available",
                    "compatible": True,
                    "reason": "Requirement specification is not available.",
                },
                "risk_level": "medium",
                "autonomy": "approval_required",
                "match": True,
            }
        ]

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_capability_matches()

        message = output.getvalue()
        self.assertIn("WORK CAPABILITY MATCH REVIEW", message)
        self.assertIn("Data Cleaning", message)
        self.assertIn("unconfirmed", message.lower())
        self.assertIn("requirement specification unavailable", message.lower())
        self.assertIn("No candidate was changed, approved, or executed", message)
        self.assertEqual(candidates, original)
        self.kernel.work_service_matcher.match_opportunity.assert_called_once_with(
            candidates[0]
        )
        self.kernel.work_hunter.request_candidate_promotion.assert_not_called()

    def test_show_work_capability_matches_reports_missing_matcher(self):
        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = [
            {
                "candidate_id": "match-test-002",
                "title": "Unmatched Candidate",
                "skills": ["data_cleaning"],
            }
        ]
        self.kernel.work_service_matcher = None

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_capability_matches()

        message = output.getvalue()
        self.assertIn("WorkServiceMatcher is not configured", message)
        self.assertIn("No candidate was changed, approved, or executed", message)

    def test_show_work_capability_matches_displays_confirmed_declared_match(self):
        candidate = {
            "candidate_id": "match-test-003",
            "title": "Declared Requirements Candidate",
            "skills": ["data_cleaning"],
            "metadata": {
                "requirement_specification": {
                    "investigation_status": "completed",
                    "required_inputs": ["source_csv"],
                    "unknowns": [],
                }
            },
        }
        self.kernel.work_hunter = Mock()
        self.kernel.work_hunter.candidates = [candidate]

        self.kernel.work_service_matcher = Mock()
        self.kernel.work_service_matcher.status.return_value = {
            "service_count": 1,
            "services": ["Data Cleaning"],
        }
        self.kernel.work_service_matcher.match_opportunity.return_value = [
            {
                "service": "Data Cleaning",
                "capability": "data_quality",
                "coverage": 1.0,
                "matched_skills": ["data_cleaning"],
                "missing_skills": [],
                "input_compatibility": {
                    "status": "compatible",
                    "compatible": True,
                    "reason": "Declared client inputs are compatible with the service contract.",
                },
                "risk_level": "medium",
                "autonomy": "approval_required",
                "match": True,
            }
        ]

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_capability_matches()

        message = output.getvalue()
        self.assertIn("Input compatibility: compatible", message)
        self.assertIn("potential match — declared skills and inputs align; competence not verified", message)
        self.kernel.work_service_matcher.match_opportunity.assert_called_once_with(
            candidate
        )
        self.kernel.work_hunter.request_candidate_promotion.assert_not_called()





class TestKernelWorkResults(unittest.TestCase):
    def setUp(self):
        self.kernel = XyfussKernel.__new__(XyfussKernel)

        self.record = {
            "id": "result-test-001",
            "classification": "result",
            "related_decision": "opp-test-001",
            "source": "FakeExecutor",
            "timestamp": "2026-10-20T10:00:00",
            "verification": "verified",
            "observation": "{'status': 'completed', 'result': {'test': True}}",
        }

        self.evidence_engine = Mock()
        self.evidence_engine.get_records.return_value = [self.record]

        self.opportunity_intelligence = Mock()
        self.opportunity_intelligence.list_opportunities.return_value = [
            {
                "opportunity_id": "opp-test-001",
                "title": "Synthetic Test Opportunity",
                "status": "accepted",
            }
        ]

        self.kernel.evidence_engine = self.evidence_engine
        self.kernel.opportunity_intelligence = self.opportunity_intelligence

    def test_show_work_results_displays_saved_evidence_read_only(self):
        records_before = copy.deepcopy(
            self.evidence_engine.get_records.return_value
        )
        opportunities_before = copy.deepcopy(
            self.opportunity_intelligence.list_opportunities.return_value
        )

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_results()

        message = output.getvalue()
        self.assertIn("RECORDED WORK RESULTS", message)
        self.assertIn("opp-test-001", message)
        self.assertIn("Synthetic Test Opportunity", message)
        self.assertIn("FakeExecutor", message)
        self.assertIn("verified", message)
        self.assertIn("Delivery verification was not rerun", message)

        self.assertEqual(
            self.evidence_engine.get_records.return_value,
            records_before,
        )
        self.assertEqual(
            self.opportunity_intelligence.list_opportunities.return_value,
            opportunities_before,
        )
        self.evidence_engine.create_record.assert_not_called()

    def test_show_work_results_reports_when_no_results_exist(self):
        self.evidence_engine.get_records.return_value = []
        output = io.StringIO()

        with redirect_stdout(output):
            self.kernel.show_work_results()

        self.assertIn(
            "No saved execution-result evidence was found",
            output.getvalue(),
        )
        self.evidence_engine.create_record.assert_not_called()



class TestKernelWorkDeliveryStatus(unittest.TestCase):
    def setUp(self):
        self.kernel = XyfussKernel.__new__(XyfussKernel)
        self.evidence_engine = Mock()
        self.opportunity_intelligence = Mock()

        self.opportunity = {
            "opportunity_id": "opp-delivery-test",
            "title": "Synthetic Delivery Test",
            "status": "accepted",
        }
        self.opportunity_intelligence.list_opportunities.return_value = [
            self.opportunity
        ]

        self.kernel.evidence_engine = self.evidence_engine
        self.kernel.opportunity_intelligence = self.opportunity_intelligence

    def test_execution_evidence_alone_does_not_prove_delivery(self):
        record = {
            "classification": "result",
            "related_decision": "opp-delivery-test",
            "verification": "verified",
            "observation": (
                "{'status': 'completed', "
                "'result': {'test': True}}"
            ),
        }
        self.evidence_engine.get_records.return_value = [record]

        before_record = copy.deepcopy(record)
        before_opportunities = copy.deepcopy(
            self.opportunity_intelligence.list_opportunities.return_value
        )

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_delivery_status()

        rendered = output.getvalue()
        self.assertIn("Delivery status: NOT VERIFIED / UNKNOWN", rendered)
        self.assertNotIn("Delivery status: RECORDED AS VERIFIED", rendered)
        self.assertEqual(record, before_record)
        self.assertEqual(
            self.opportunity_intelligence.list_opportunities.return_value,
            before_opportunities,
        )
        self.evidence_engine.create_record.assert_not_called()
        self.opportunity_intelligence.update_status.assert_not_called()

    def test_matching_explicit_delivery_verification_is_reported(self):
        verification_result = {
            "verified": True,
            "opportunity_id": "opp-delivery-test",
            "service": "synthetic_test_service",
            "deliverables": {"report.txt": True},
            "verification": {"file_exists": True, "content_valid": True},
            "summary": {"verified": True},
        }
        record = {
            "classification": "result",
            "related_decision": "opp-delivery-test",
            "source": "SyntheticVerifier",
            "timestamp": "2026-10-20T10:00:00",
            "verification": "verified",
            "observation": str(verification_result),
        }
        self.evidence_engine.get_records.return_value = [record]

        before_record = copy.deepcopy(record)
        before_opportunities = copy.deepcopy(
            self.opportunity_intelligence.list_opportunities.return_value
        )

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_delivery_status()

        rendered = output.getvalue()
        self.assertIn("Delivery status: RECORDED AS VERIFIED", rendered)
        self.assertIn("synthetic_test_service", rendered)
        self.assertIn("report.txt", rendered)
        self.assertEqual(record, before_record)
        self.assertEqual(
            self.opportunity_intelligence.list_opportunities.return_value,
            before_opportunities,
        )
        self.evidence_engine.create_record.assert_not_called()
        self.opportunity_intelligence.update_status.assert_not_called()

    def test_failed_verification_check_does_not_prove_delivery(self):
        verification_result = {
            "verified": True,
            "opportunity_id": "opp-delivery-test",
            "service": "synthetic_test_service",
            "deliverables": {"report.txt": True},
            "verification": {"file_exists": True, "content_valid": False},
            "summary": {"verified": True},
        }
        self.evidence_engine.get_records.return_value = [{
            "classification": "result",
            "related_decision": "opp-delivery-test",
            "observation": str(verification_result),
        }]

        output = io.StringIO()
        with redirect_stdout(output):
            self.kernel.show_work_delivery_status()

        self.assertIn(
            "Delivery status: NOT VERIFIED / UNKNOWN",
            output.getvalue(),
        )
        self.evidence_engine.create_record.assert_not_called()
        self.opportunity_intelligence.update_status.assert_not_called()



class TestWorkCompensationFormatter(unittest.TestCase):
    def setUp(self):
        self.kernel = XyfussKernel.__new__(XyfussKernel)

    def test_unknown_compensation_is_not_reported_as_zero(self):
        result = self.kernel._format_work_compensation({
            "estimated_amount": 0,
            "metadata": {
                "compensation": {
                    "status": "unknown",
                    "amount_min": None,
                    "amount_max": None,
                }
            },
        })
        self.assertEqual(result, "Unknown / not disclosed")
        self.assertNotIn("0 ZAR", result)

    def test_known_compensation_displays_pay_range_and_currency(self):
        result = self.kernel._format_work_compensation({
            "metadata": {
                "compensation": {
                    "status": "known",
                    "amount_min": 500,
                    "amount_max": 1000,
                    "currency": "ZAR",
                }
            }
        })
        self.assertEqual(result, "500–1000 ZAR")

    def test_ambiguous_currency_is_not_presented_as_verified(self):
        result = self.kernel._format_work_compensation({
            "estimated_amount": 500,
            "metadata": {
                "compensation": {
                    "status": "ambiguous_currency",
                    "amount_min": 500,
                    "amount_max": None,
                }
            }
        })
        self.assertEqual(result, "500 (currency ambiguous)")

    def test_legacy_record_preserves_known_positive_amount(self):
        result = self.kernel._format_work_compensation({
            "estimated_amount": 500,
            "currency": "ZAR",
        })
        self.assertEqual(result, "500 ZAR")



class TestOpportunityStatusReport(unittest.TestCase):
    def setUp(self):
        self.kernel = XyfussKernel.__new__(XyfussKernel)
        self.kernel.work_hunter = Mock()
        self.kernel.opportunity_intelligence = Mock()

        self.kernel.work_hunter.status.return_value = {
            "candidate_count": 223,
            "mode": "discovery_and_matching_only",
        }
        self.kernel.opportunity_intelligence.status.return_value = {
            "available": True,
            "total": 0,
            "by_status": {},
        }

    def test_displays_candidates_separately_from_registered_opportunities(self):
        output = io.StringIO()

        with redirect_stdout(output):
            self.kernel.show_opportunity_status()

        report = output.getvalue()
        self.assertIn("223", report)
        self.assertIn("candidate_count", report)
        self.assertIn("'total': 0", report)
        self.kernel.work_hunter.status.assert_called_once_with()
        self.kernel.opportunity_intelligence.status.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
