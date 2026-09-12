import unittest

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
                "output_path": "cleaned.csv",
                "report_path": "report.json",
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

    def test_successful_delivery_is_verified_and_marked_delivered(self):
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
                    "status": "delivered",
                }
            ],
        )

        self.assertEqual(len(self.evidence_engine.records), 1)
        self.assertEqual(
            self.evidence_engine.records[0]["verification"],
            "verified",
        )


if __name__ == "__main__":
    unittest.main()
