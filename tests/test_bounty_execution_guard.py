import unittest

from core.work_execution_safety import is_bounty_opportunity
from core.work_execution_coordinator import WorkExecutionCoordinator
from core.work_execution_policy import WorkExecutionPolicy


class FakeRegistry:
    def __init__(self, value=None):
        self.value = value

    def get(self, name):
        return self.value


class FakeRuntimeAuthorization:
    def __init__(self):
        self.calls = []

    def validate(self, **kwargs):
        self.calls.append(kwargs)
        return {"authorized": True, "authorization_id": "test"}


class FakeApprovalService:
    def __init__(self):
        self.calls = []

    def consume(self, **kwargs):
        self.calls.append(kwargs)
        return {"consumed": True}


class FakeExecutor:
    def __init__(self):
        self.calls = []

    def run(self, **kwargs):
        self.calls.append(kwargs)
        return {"status": "COMPLETED"}


class TestBountyExecutionGuard(unittest.TestCase):
    def setUp(self):
        self.bounty = {
            "opportunity_id": "bounty-001",
            "status": "accepted",
            "lane": "bounty",
            "metadata": {
                "work_hunter_lane": "bounty",
                "opportunity_type_classification": {
                    "opportunity_type": "bounty",
                },
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "test_executor",
                },
                "geographic_eligibility": "eligible",
                "legitimacy_assessment": {"status": "pass"},
                "evidence_assessment": {"status": "supported"},
            },
        }
        self.executor = FakeExecutor()
        self.approval = FakeApprovalService()
        self.runtime_authorization = FakeRuntimeAuthorization()
        self.coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeRegistry({
                "status": "available",
                "executor": "test_executor",
            }),
            service_registry=FakeRegistry(self.executor),
            approval_service=self.approval,
            runtime_authorization=self.runtime_authorization,
        )

    def test_bounty_is_recognised_from_lane_or_type_metadata(self):
        variants = [
            {"lane": "bounty"},
            {"metadata": {"work_hunter_lane": "bounty"}},
            {"metadata": {"opportunity_type": "bounty"}},
            {"metadata": {"opportunity_type_classification": {"opportunity_type": "bounty"}}},
            {"opportunity_type": "bug bounty"},
        ]
        for variant in variants:
            self.assertTrue(is_bounty_opportunity(variant), variant)

    def test_human_approved_execution_is_blocked_before_consuming_approval(self):
        result = self.coordinator.execute(
            self.bounty,
            approved=True,
            approval_id="approval-001",
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["opportunity_id"], "bounty-001")
        self.assertEqual(self.approval.calls, [])
        self.assertEqual(self.executor.calls, [])

    def test_runtime_authorization_is_blocked_before_token_validation(self):
        result = self.coordinator.authorize_runtime_execution(
            token="runtime-token",
            opportunity=self.bounty,
            service="data_quality",
            executor="test_executor",
            inputs={},
        )
        self.assertFalse(result["authorized"])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(self.runtime_authorization.calls, [])

    def test_execution_policy_holds_bounty_even_when_other_gates_pass(self):
        policy = WorkExecutionPolicy(
            configuration={
                "continuous_runtime_enabled": True,
                "work_execution_enabled": True,
                "automatic_work_execution_enabled": True,
                "maximum_automatic_work_risk": "low",
            },
            work_service_registry=FakeRegistry({
                "status": "available",
                "risk_level": "low",
                "autonomy": "automatic",
            }),
        )
        result = policy.decide(self.bounty)
        self.assertEqual(result["decision"], WorkExecutionPolicy.HOLD)
        self.assertEqual(result["opportunity_id"], "bounty-001")

    def test_normal_opportunity_is_not_misclassified_as_bounty(self):
        self.assertFalse(is_bounty_opportunity({
            "opportunity_id": "coding-001",
            "lane": "coding",
            "metadata": {"work_hunter_lane": "coding"},
        }))


if __name__ == "__main__":
    unittest.main()
