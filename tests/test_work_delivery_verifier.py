import tempfile
import unittest
from pathlib import Path

from core.work_delivery_verifier import WorkDeliveryVerifier


class FakeWorkServiceRegistry:
    def __init__(self):
        self.services = {
            "data_quality": {
                "name": "data_quality",
                "status": "available",
                "deliverables": [
                    "cleaned dataset",
                    "data quality report",
                ],
                "verification": [
                    "validation",
                    "quality scoring",
                    "anomaly detection",
                    "source preservation",
                ],
            }
        }

    def get(self, name):
        return self.services.get(name)


class FakeCodingWorkServiceRegistry:
    def __init__(self):
        self.services = {
            "coding_work": {
                "name": "coding_work",
                "status": "available",
                "deliverables": [
                    "modified project workspace",
                    "verification report",
                    "test evidence",
                ],
                "verification": [
                    "Python syntax verification",
                    "project tests",
                    "evidence evaluation",
                    "verification record",
                    "learning eligibility",
                ],
            }
        }

    def get(self, name):
        return self.services.get(name)


class FakeEvidenceEngine:
    def __init__(self):
        self.records = []

    def create_record(self, **kwargs):
        self.records.append(kwargs)
        return kwargs


class FakeOpportunityIntelligence:
    def __init__(self):
        self.updates = []

    def update_status(self, opportunity_id, status):
        self.updates.append(
            {
                "opportunity_id": opportunity_id,
                "status": status,
            }
        )
        return {
            "opportunity_id": opportunity_id,
            "status": status,
        }


class TestWorkDeliveryVerifier(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        temp_root = Path(self.temp_dir.name)
        self.cleaned_path = temp_root / "cleaned.csv"
        self.report_path = temp_root / "report.json"
        self.cleaned_path.write_text("name,value\nAlpha,10\n")
        self.report_path.write_text('{"status": "COMPLETED"}\n')
        self.evidence_engine = FakeEvidenceEngine()
        self.opportunity_intelligence = FakeOpportunityIntelligence()

        self.verifier = WorkDeliveryVerifier(
            work_service_registry=FakeWorkServiceRegistry(),
            evidence_engine=self.evidence_engine,
            opportunity_intelligence=self.opportunity_intelligence,
        )

        self.opportunity = {
            "opportunity_id": "opp_delivery_001",
            "status": "accepted",
            "metadata": {
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "data_job_orchestrator",
                }
            },
        }

        self.execution = {
            "status": "completed",
            "opportunity_id": "opp_delivery_001",
            "service": "data_quality",
            "executor": "data_job_orchestrator",
            "result": {
                "status": "COMPLETED",
                "output_path": str(self.cleaned_path),
                "report_path": str(self.report_path),
                "summary": {
                    "quality_score": 100.0,
                    "validation_passed": True,
                    "anomalies_detected": 0,
                    "source_preserved": True,
                },
            },
        }

    def test_missing_deliverable_does_not_mark_delivered(self):
        execution = {
            **self.execution,
            "result": {
                **self.execution["result"],
                "output_path": "",
            },
        }

        with self.assertRaises(ValueError):
            self.verifier.verify(
                opportunity=self.opportunity,
                execution=execution,
            )

        self.assertEqual(self.opportunity_intelligence.updates, [])
        self.assertEqual(self.evidence_engine.records, [])

    def test_failed_validation_does_not_mark_delivered(self):
        execution = {
            **self.execution,
            "result": {
                **self.execution["result"],
                "summary": {
                    **self.execution["result"]["summary"],
                    "validation_passed": False,
                },
            },
        }

        with self.assertRaises(ValueError):
            self.verifier.verify(
                opportunity=self.opportunity,
                execution=execution,
            )

        self.assertEqual(self.opportunity_intelligence.updates, [])
        self.assertEqual(self.evidence_engine.records, [])

    def test_quality_score_dictionary_is_accepted(self):
        execution = {
            **self.execution,
            "result": {
                **self.execution["result"],
                "summary": {
                    **self.execution["result"]["summary"],
                    "quality_score": {
                        "score": 85,
                        "grade": "good",
                    },
                },
            },
        }

        result = self.verifier.verify(
            opportunity=self.opportunity,
            execution=execution,
        )

        self.assertTrue(result["verified"])
        self.assertEqual(
            result["summary"]["quality_score"]["score"],
            85,
        )

    def test_invalid_quality_scores_do_not_mark_delivered(self):
        invalid_scores = [
            None,
            "100",
            -1,
            101,
            True,
            float("nan"),
            float("inf"),
            {},
            {"score": True},
            {"score": -1},
            {"score": 101},
        ]

        for score in invalid_scores:
            with self.subTest(quality_score=repr(score)):
                self.opportunity_intelligence.updates.clear()
                self.evidence_engine.records.clear()

                execution = {
                    **self.execution,
                    "result": {
                        **self.execution["result"],
                        "summary": {
                            **self.execution["result"]["summary"],
                            "quality_score": score,
                        },
                    },
                }

                with self.assertRaisesRegex(
                    ValueError,
                    "quality scoring",
                ):
                    self.verifier.verify(
                        opportunity=self.opportunity,
                        execution=execution,
                    )

                self.assertEqual(
                    self.opportunity_intelligence.updates,
                    [],
                )
                self.assertEqual(
                    self.evidence_engine.records,
                    [],
                )

    def test_anomaly_detection_accepts_numeric_counts_and_lists(self):
        valid_values = [
            0,
            3,
            [],
            [{"column": "age", "value": -1}],
        ]

        for value in valid_values:
            with self.subTest(anomalies_detected=value):
                opportunity = {
                    **self.opportunity,
                    "metadata": {
                        **self.opportunity["metadata"],
                        "service_match": {
                            **self.opportunity["metadata"]["service_match"],
                        },
                    },
                }
                execution = {
                    **self.execution,
                    "result": {
                        **self.execution["result"],
                        "summary": {
                            **self.execution["result"]["summary"],
                            "anomalies_detected": value,
                        },
                    },
                }

                result = self.verifier.verify(
                    opportunity=opportunity,
                    execution=execution,
                )

                self.assertTrue(result["verified"])

                self.opportunity_intelligence.updates.clear()
                self.evidence_engine.records.clear()

    def test_invalid_anomaly_summaries_do_not_mark_delivered(self):
        invalid_values = [
            None,
            "unknown",
            -1,
            True,
            float("nan"),
            float("inf"),
            {},
        ]

        for value in invalid_values:
            with self.subTest(anomalies_detected=value):
                opportunity = {
                    **self.opportunity,
                    "metadata": {
                        **self.opportunity["metadata"],
                        "service_match": {
                            **self.opportunity["metadata"]["service_match"],
                        },
                    },
                }
                execution = {
                    **self.execution,
                    "result": {
                        **self.execution["result"],
                        "summary": {
                            **self.execution["result"]["summary"],
                            "anomalies_detected": value,
                        },
                    },
                }

                with self.assertRaisesRegex(
                    ValueError,
                    "anomaly detection",
                ):
                    self.verifier.verify(
                        opportunity=opportunity,
                        execution=execution,
                    )

                self.assertEqual(
                    self.opportunity_intelligence.updates,
                    [],
                )
                self.assertEqual(self.evidence_engine.records, [])

    def test_missing_anomaly_summary_does_not_mark_delivered(self):
        opportunity = {
            **self.opportunity,
            "metadata": {
                **self.opportunity["metadata"],
                "service_match": {
                    **self.opportunity["metadata"]["service_match"],
                },
            },
        }
        summary = {
            **self.execution["result"]["summary"],
        }
        summary.pop("anomalies_detected")

        execution = {
            **self.execution,
            "result": {
                **self.execution["result"],
                "summary": summary,
            },
        }

        with self.assertRaisesRegex(ValueError, "anomaly detection"):
            self.verifier.verify(
                opportunity=opportunity,
                execution=execution,
            )

        self.assertEqual(self.opportunity_intelligence.updates, [])
        self.assertEqual(self.evidence_engine.records, [])

    def test_successful_delivery_is_verified_and_marked_ready_for_customer_delivery(self):
        result = self.verifier.verify(
            opportunity=self.opportunity,
            execution=self.execution,
        )

        self.assertTrue(result["verified"])
        self.assertEqual(
            result["opportunity_id"],
            "opp_delivery_001",
        )
        self.assertEqual(
            result["service"],
            "data_quality",
        )

        self.assertEqual(
            self.opportunity_intelligence.updates,
            [
                {
                    "opportunity_id": "opp_delivery_001",
                    "status": "verified_ready_for_delivery",
                }
            ],
        )

        self.assertEqual(len(self.evidence_engine.records), 1)
        self.assertEqual(
            self.evidence_engine.records[0]["verification"],
            "verified",
        )

    def _make_temp_file(self, name, content):
        artifact = Path(self.temp_dir.name) / name
        artifact.write_text(content)
        return artifact

    def test_web_data_extraction_delivery_is_verified_and_marked_delivered(self):
        class FakeWebDataExtractionServiceRegistry:
            def get(self, name):
                if name != "web_data_extraction":
                    return None
                return {
                    "name": "web_data_extraction",
                    "status": "available",
                    "deliverables": [
                        "cleaned dataset",
                        "data quality report",
                    ],
                    "verification": [
                        "source preservation",
                        "validation",
                        "quality scoring",
                        "anomaly detection",
                    ],
                }

        verifier = WorkDeliveryVerifier(
            work_service_registry=FakeWebDataExtractionServiceRegistry(),
            evidence_engine=self.evidence_engine,
            opportunity_intelligence=self.opportunity_intelligence,
        )

        opportunity = {
            "opportunity_id": "opp_web_extract_001",
            "status": "accepted",
            "metadata": {
                "service_match": {
                    "match": True,
                    "service": "web_data_extraction",
                    "executor": "web_data_extraction_executor",
                }
            },
        }

        execution = {
            "status": "completed",
            "opportunity_id": "opp_web_extract_001",
            "service": "web_data_extraction",
            "executor": "web_data_extraction_executor",
            "result": {
                "status": "COMPLETED",
                "output_path": str(self._make_temp_file("web_data_cleaned.json", "[]")),
                "report_path": str(self._make_temp_file("web_data_job.json", "{}")),
                "summary": {
                    "quality_score": 1.0,
                    "validation_passed": True,
                    "anomalies_detected": 0,
                    "source_preserved": True,
                },
            },
        }

        result = verifier.verify(
            opportunity=opportunity,
            execution=execution,
        )

        self.assertTrue(result["verified"])
        self.assertEqual(
            result["opportunity_id"],
            "opp_web_extract_001",
        )
        self.assertEqual(
            result["service"],
            "web_data_extraction",
        )
        self.assertEqual(
            self.opportunity_intelligence.updates,
            [
                {
                    "opportunity_id": "opp_web_extract_001",
                    "status": "verified_ready_for_delivery",
                }
            ],
        )
        self.assertEqual(len(self.evidence_engine.records), 1)
        self.assertEqual(
            self.evidence_engine.records[0]["verification"],
            "verified",
        )

    def test_coding_verified_result_is_ready_for_customer_delivery(self):
        verifier = WorkDeliveryVerifier(
            work_service_registry=FakeCodingWorkServiceRegistry(),
            evidence_engine=self.evidence_engine,
            opportunity_intelligence=self.opportunity_intelligence,
        )

        opportunity = {
            "opportunity_id": "opp_coding_001",
            "status": "accepted",
            "metadata": {
                "service_match": {
                    "match": True,
                    "service": "coding_work",
                    "executor": "coding_work_executor",
                }
            },
        }

        execution = {
            "status": "completed",
            "opportunity_id": "opp_coding_001",
            "service": "coding_work",
            "executor": "coding_work_executor",
            "result": {
                "status": "COMPLETED_VERIFIED",
                "modified project workspace": "project",
                "verification report": "verification.json",
                "test evidence": "tests.json",
                "summary": {
                    "python_syntax_verification": True,
                    "project_tests": True,
                    "evidence_evaluation": True,
                    "verification_record": True,
                    "learning_eligibility": True,
                },
            },
        }

        result = verifier.verify(
            opportunity=opportunity,
            execution=execution,
        )

        self.assertTrue(result["verified"])
        self.assertEqual(
            result["service"],
            "coding_work",
        )
        self.assertEqual(
            self.opportunity_intelligence.updates,
            [
                {
                    "opportunity_id": "opp_coding_001",
                    "status": "verified_ready_for_delivery",
                }
            ],
        )

    def test_coding_unverified_result_is_not_delivered(self):
        verifier = WorkDeliveryVerifier(
            work_service_registry=FakeCodingWorkServiceRegistry(),
            evidence_engine=self.evidence_engine,
            opportunity_intelligence=self.opportunity_intelligence,
        )

        opportunity = {
            "opportunity_id": "opp_coding_002",
            "status": "accepted",
            "metadata": {
                "service_match": {
                    "match": True,
                    "service": "coding_work",
                    "executor": "coding_work_executor",
                }
            },
        }

        execution = {
            "status": "completed",
            "opportunity_id": "opp_coding_002",
            "service": "coding_work",
            "executor": "coding_work_executor",
            "result": {
                "status": "COMPLETED_WITH_TEST_FAILURE",
                "modified project workspace": "project",
                "verification report": "verification.json",
                "test evidence": "tests.json",
                "summary": {
                    "python_syntax_verification": True,
                    "project_tests": False,
                    "evidence_evaluation": False,
                    "verification_record": False,
                    "learning_eligibility": False,
                },
            },
        }

        with self.assertRaises(ValueError):
            verifier.verify(
                opportunity=opportunity,
                execution=execution,
            )

        self.assertEqual(self.opportunity_intelligence.updates, [])
        self.assertEqual(self.evidence_engine.records, [])


if __name__ == "__main__":
    unittest.main()
