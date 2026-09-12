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


class FakeExecutor:
    def run(self, **inputs):
        return {
            "status": "COMPLETED",
            "inputs": inputs,
        }


class FakeEvidenceEngine:
    def __init__(self):
        self.records = []

    def create_record(self, **kwargs):
        self.records.append(kwargs)
        return kwargs


class FailingExecutor:
    def run(self, **inputs):
        raise RuntimeError("simulated executor failure")


class FakeApprovalService:
    def __init__(self):
        self.consumed = []
        self.should_consume = True

    def consume(self, approval_id, action, opportunity_id=""):
        self.consumed.append(
            {
                "approval_id": approval_id,
                "action": action,
                "opportunity_id": opportunity_id,
            }
        )

        if not self.should_consume:
            return {
                "consumed": False,
                "reason": "Approval was not granted.",
            }

        return {
            "consumed": True,
            "approval_id": approval_id,
            "action": action,
            "opportunity_id": opportunity_id,
        }


class FakeServiceRegistry:
    def __init__(self):
        self.services = {
            "data_job_orchestrator": FakeExecutor()
        }

    def get(self, name):
        return self.services.get(name)


class TestWorkExecutionCoordinator(unittest.TestCase):

    def setUp(self):
        self.evidence_engine = FakeEvidenceEngine()

        self.coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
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

    def test_structured_approval_is_required_and_consumed(self):
        approval_service = FakeApprovalService()

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            approval_service=approval_service,
        )

        blocked = coordinator.execute(
            self.opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(
            blocked["status"],
            "approval_required",
        )
        self.assertEqual(
            approval_service.consumed,
            [],
        )

        completed = coordinator.execute(
            self.opportunity,
            approved=True,
            approval_id="approval_test_001",
            input_path="example.csv",
        )

        self.assertEqual(
            completed["status"],
            "completed",
        )
        self.assertEqual(
            approval_service.consumed,
            [
                {
                    "approval_id": "approval_test_001",
                    "action": "execute_work",
                    "opportunity_id": "opp_test_001",
                }
            ],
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

    def test_valid_approved_opportunity_executes(self):
        result = self.coordinator.execute(
            self.opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "completed")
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
        self.assertEqual(len(self.evidence_engine.records), 1)
        self.assertEqual(
            self.evidence_engine.records[0]["classification"],
            "result",
        )
        self.assertEqual(
            self.evidence_engine.records[0]["verification"],
            "verified",
        )
        self.assertEqual(
            self.evidence_engine.records[0]["related_decision"],
            "opp_test_001",
        )

    def test_validation_errors_are_not_verified(self):
        class ValidationErrorExecutor:
            def run(self, **inputs):
                return {
                    "status": "COMPLETED_WITH_VALIDATION_ERRORS",
                    "inputs": inputs,
                }

        registry = FakeServiceRegistry()
        registry.services["data_job_orchestrator"] = ValidationErrorExecutor()

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=registry,
            evidence_engine=self.evidence_engine,
        )

        result = coordinator.execute(
            self.opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            self.evidence_engine.records[0]["verification"],
            "unverified",
        )

    def test_executor_failure_is_recorded(self):
        failing_registry = FakeServiceRegistry()
        failing_registry.services["data_job_orchestrator"] = FailingExecutor()

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=failing_registry,
            evidence_engine=self.evidence_engine,
        )

        with self.assertRaises(RuntimeError):
            coordinator.execute(
                self.opportunity,
                approved=True,
                input_path="example.csv",
            )

        self.assertEqual(len(self.evidence_engine.records), 1)
        self.assertEqual(
            self.evidence_engine.records[0]["verification"],
            "unverified",
        )
        self.assertEqual(
            self.evidence_engine.records[0]["related_decision"],
            "opp_test_001",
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
