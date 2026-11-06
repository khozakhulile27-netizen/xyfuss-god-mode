import unittest

from core.work_execution_policy import WorkExecutionPolicy


class FakeConfiguration:
    def __init__(self):
        self.settings = {
            "continuous_runtime_enabled": True,
            "work_execution_enabled": True,
            "automatic_work_execution_enabled": True,
            "maximum_automatic_work_risk": "low",
        }

    def get(self, key, default=None):
        return self.settings.get(key, default)


class FakeWorkServiceRegistry:
    def get(self, name):
        if name != "data_quality":
            return None
        return {
            "status": "available",
            "risk_level": "low",
            "autonomy": "automatic",
        }


class TestWorkExecutionPolicyAssessmentMetadata(unittest.TestCase):
    def setUp(self):
        self.policy = WorkExecutionPolicy(
            configuration=FakeConfiguration(),
            work_service_registry=FakeWorkServiceRegistry(),
        )
        self.opportunity = {
            "opportunity_id": "opp_policy_metadata_001",
            "status": "accepted",
            "metadata": {
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                },
                "legitimacy_assessment": {"status": "pass"},
                "evidence_assessment": {"status": "supported"},
            },
        }

    def test_passed_assessments_in_metadata_allow_policy_decision(self):
        result = self.policy.decide(self.opportunity)

        self.assertEqual(
            result["decision"],
            WorkExecutionPolicy.AUTO_EXECUTE,
        )

    def test_review_legitimacy_in_metadata_requires_approval(self):
        self.opportunity["metadata"]["legitimacy_assessment"] = {
            "status": "review"
        }

        result = self.policy.decide(self.opportunity)

        self.assertEqual(
            result["decision"],
            WorkExecutionPolicy.APPROVAL_REQUIRED,
        )
        self.assertEqual(result["legitimacy_status"], "review")

    def test_missing_legitimacy_in_metadata_holds(self):
        self.opportunity["metadata"].pop("legitimacy_assessment")

        result = self.policy.decide(self.opportunity)

        self.assertEqual(
            result["decision"],
            WorkExecutionPolicy.HOLD,
        )

    def test_unsupported_evidence_in_metadata_requires_approval(self):
        self.opportunity["metadata"]["evidence_assessment"] = {
            "status": "unsupported"
        }

        result = self.policy.decide(self.opportunity)

        self.assertEqual(
            result["decision"],
            WorkExecutionPolicy.APPROVAL_REQUIRED,
        )
        self.assertEqual(result["evidence_status"], "unsupported")

    def test_missing_evidence_in_metadata_holds(self):
        self.opportunity["metadata"].pop("evidence_assessment")

        result = self.policy.decide(self.opportunity)

        self.assertEqual(
            result["decision"],
            WorkExecutionPolicy.HOLD,
        )


if __name__ == "__main__":
    unittest.main()
