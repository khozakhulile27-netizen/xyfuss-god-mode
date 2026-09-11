import unittest

from core.work_execution_coordinator import WorkExecutionCoordinator


class FakeWorkServiceRegistry:
    def __init__(self):
        self.services = {
            "data_quality": {
                "name": "data_quality",
                "status": "available",
                "executor": "data_job_orchestrator",
            }
        }

    def get(self, name):
        return self.services.get(name)


class FakeServiceRegistry:
    def __init__(self):
        self.services = {
            "data_job_orchestrator": object()
        }

    def get(self, name):
        return self.services.get(name)


class TestWorkExecutionCoordinator(unittest.TestCase):

    def setUp(self):
        self.coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
        )

        self.opportunity = {
            "opportunity_id": "opp_test_001",
            "status": "accepted",
            "metadata": {
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "data_job_orchestrator",
                }
            },
        }

    def test_requires_approval(self):
        result = self.coordinator.execute(
            self.opportunity,
            approved=False,
        )

        self.assertEqual(
            result["status"],
            "approval_required",
        )

    def test_rejects_unaccepted_opportunity(self):
        opportunity = dict(self.opportunity)
        opportunity["status"] = "discovered"

        result = self.coordinator.execute(
            opportunity,
            approved=True,
        )

        self.assertEqual(
            result["status"],
            "not_executable",
        )

    def test_valid_approved_opportunity_is_ready(self):
        result = self.coordinator.execute(
            self.opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "ready")
        self.assertEqual(
            result["service"],
            "data_quality",
        )
        self.assertEqual(
            result["executor"],
            "data_job_orchestrator",
        )
        self.assertEqual(
            result["inputs"]["input_path"],
            "example.csv",
        )

    def test_rejects_missing_service_match(self):
        opportunity = dict(self.opportunity)
        opportunity["metadata"] = {}

        result = self.coordinator.execute(
            opportunity,
            approved=True,
        )

        self.assertEqual(
            result["status"],
            "not_executable",
        )


if __name__ == "__main__":
    unittest.main()
