import tempfile
import unittest
from pathlib import Path

from core.runtime_authorization import RuntimeAuthorization
from core.runtime_path_policy import RuntimePathPolicy
from core.work_execution_coordinator import WorkExecutionCoordinator


class RealRuntimeConfiguration:
    def __init__(self):
        self.settings = {
            "maximum_automatic_work_risk": "low",
            "continuous_runtime_enabled": True,
            "work_execution_enabled": True,
            "automatic_work_execution_enabled": True,
        }

    def get(self, key, default=None):
        return self.settings.get(key, default)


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


class FakeRuntimeAuthorization:
    def __init__(self, authorized=True):
        self.authorized = authorized
        self.calls = []

    def validate(
        self,
        token,
        opportunity_id,
        action,
        service,
        executor,
        inputs,
    ):
        self.calls.append(
            {
                "token": token,
                "opportunity_id": opportunity_id,
                "action": action,
                "service": service,
                "executor": executor,
                "inputs": inputs,
            }
        )

        if not self.authorized:
            return {
                "authorized": False,
                "reason": "Runtime authorization was not granted.",
            }

        return {
            "authorized": True,
            "authorization_id": "runtime_auth_test_001",
            "service": service,
            "executor": executor,
            "inputs": inputs,
            "risk_level": "low",
        }

    def consume(self, authorization_id):
        if authorization_id != "runtime_auth_test_001":
            return {
                "consumed": False,
                "reason": "Unknown runtime authorization.",
            }

        return {
            "consumed": True,
            "authorization_id": authorization_id,
        }


class TestWorkExecutionCoordinator(unittest.TestCase):

    def setUp(self):
        self.evidence_engine = FakeEvidenceEngine()

        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "runtime_workspace"
        self.workspace.mkdir()

        self.runtime_path_policy = RuntimePathPolicy(
            workspace_path=self.workspace
        )
        self.input_path = self.workspace / "example.csv"

        self.coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
        )

        self.opportunity = {
            "opportunity_id": "opp_test_001",
            "status": "accepted",
            "legitimacy_assessment": {"status": "pass"},
            "evidence_assessment": {"status": "supported"},
            "metadata": {
                "geographic_eligibility": "eligible",
                "service_match": {
                    "match": True,
                    "service": "data_quality",
                    "executor": "data_job_orchestrator",
                }
            },
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_runtime_authorization_validation_does_not_execute(self):
        runtime_authorization = FakeRuntimeAuthorization()

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.authorize_runtime_execution(
            token="runtime-token",
            opportunity=self.opportunity,
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": str(self.input_path)},
        )

        self.assertTrue(result["authorized"])
        self.assertEqual(
            result["authorization_id"],
            "runtime_auth_test_001",
        )
        self.assertEqual(
            runtime_authorization.calls[0]["action"],
            "execute_work",
        )
        self.assertIsNone(coordinator.last_execution)
        self.assertEqual(
            len(self.evidence_engine.records),
            0,
        )

    def test_runtime_authorization_denial_does_not_execute(self):
        runtime_authorization = FakeRuntimeAuthorization(
            authorized=False
        )

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.authorize_runtime_execution(
            token="runtime-token",
            opportunity=self.opportunity,
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": str(self.input_path)},
        )

        self.assertFalse(result["authorized"])
        self.assertIsNone(coordinator.last_execution)
        self.assertEqual(
            len(self.evidence_engine.records),
            0,
        )

    def test_runtime_execution_runs_only_after_authorization(self):
        runtime_authorization = FakeRuntimeAuthorization()

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.execute_runtime(
            token="runtime-token",
            opportunity=self.opportunity,
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": "example.csv"},
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            result["authorization_type"],
            "runtime",
        )
        self.assertEqual(
            result["authorization_id"],
            "runtime_auth_test_001",
        )
        self.assertEqual(
            result["result"]["status"],
            "COMPLETED",
        )
        self.assertEqual(
            runtime_authorization.calls[0]["action"],
            "execute_work",
        )

    def test_runtime_execution_denial_does_not_execute(self):
        runtime_authorization = FakeRuntimeAuthorization(
            authorized=False
        )

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.execute_runtime(
            token="runtime-token",
            opportunity=self.opportunity,
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": "example.csv"},
        )

        self.assertEqual(
            result["status"],
            "authorization_required",
        )
        self.assertIsNone(coordinator.last_execution)
        self.assertEqual(
            len(self.evidence_engine.records),
            0,
        )

    def test_runtime_execution_rejects_changed_inputs(self):
        configuration = RealRuntimeConfiguration()

        registry = FakeWorkServiceRegistry()
        registry.services["data_quality"]["risk_level"] = "low"
        registry.services["data_quality"]["autonomy"] = "automatic"

        runtime_authorization = RuntimeAuthorization(
            configuration=configuration,
            work_service_registry=registry,
            runtime_path_policy=self.runtime_path_policy,
        )

        created = runtime_authorization.create(
            opportunity_id=self.opportunity["opportunity_id"],
            action="execute_work",
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": str(self.input_path)},
            risk_level="low",
        )

        coordinator = WorkExecutionCoordinator(
            work_service_registry=registry,
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.execute_runtime(
            token=created["token"],
            opportunity=self.opportunity,
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": str(self.workspace / "different.csv")},
        )

        self.assertEqual(
            result["status"],
            "authorization_required",
        )
        self.assertEqual(
            result["reason"],
            "Runtime authorization scope does not match.",
        )
        self.assertIsNone(coordinator.last_execution)
        self.assertEqual(
            len(self.evidence_engine.records),
            0,
        )

    def test_runtime_execution_with_real_authorization(self):
        configuration = RealRuntimeConfiguration()

        registry = FakeWorkServiceRegistry()
        registry.services["data_quality"]["risk_level"] = "low"
        registry.services["data_quality"]["autonomy"] = "automatic"

        runtime_authorization = RuntimeAuthorization(
            configuration=configuration,
            work_service_registry=registry,
            runtime_path_policy=self.runtime_path_policy,
        )

        created = runtime_authorization.create(
            opportunity_id=self.opportunity["opportunity_id"],
            action="execute_work",
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": str(self.input_path)},
            risk_level="low",
        )

        coordinator = WorkExecutionCoordinator(
            work_service_registry=registry,
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )

        result = coordinator.execute_runtime(
            token=created["token"],
            opportunity=self.opportunity,
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": str(self.input_path)},
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            result["authorization_type"],
            "runtime",
        )
        self.assertEqual(
            result["authorization_id"],
            created["authorization_id"],
        )
        self.assertEqual(
            result["result"]["status"],
            "COMPLETED",
        )
        self.assertEqual(
            runtime_authorization.authorizations[
                created["authorization_id"]
            ]["status"],
            RuntimeAuthorization.STATUS_CONSUMED,
        )

    def test_runtime_execution_blocks_unpassed_assessments(self):
        runtime_authorization = FakeRuntimeAuthorization()
        executor_calls = []

        class TrackingExecutor:
            def run(self, **inputs):
                executor_calls.append(inputs)
                return {"status": "COMPLETED", "inputs": inputs}

        service_registry = FakeServiceRegistry()
        service_registry.services["data_job_orchestrator"] = TrackingExecutor()
        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=service_registry,
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )
        opportunity = dict(self.opportunity)
        opportunity["legitimacy_assessment"] = {"status": "review"}

        result = coordinator.execute_runtime(
            token="runtime-token",
            opportunity=opportunity,
            service="data_quality",
            executor="data_job_orchestrator",
            inputs={"input_path": "example.csv"},
        )

        self.assertEqual(result["status"], "authorization_required")
        self.assertIn("legitimacy", result["reason"].lower())
        self.assertEqual(runtime_authorization.calls, [])
        self.assertEqual(executor_calls, [])
        self.assertIsNone(coordinator.last_execution)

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


    def test_callback_denial_prevents_executor_from_running(self):
        approval_service = FakeApprovalService()
        executor_calls = []

        class TrackingExecutor:
            def run(self, **inputs):
                executor_calls.append(inputs)
                return {"status": "COMPLETED", "inputs": inputs}

        service_registry = FakeServiceRegistry()
        service_registry.services["data_job_orchestrator"] = TrackingExecutor()

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=service_registry,
            evidence_engine=self.evidence_engine,
            approval_service=approval_service,
        )

        result = coordinator.execute(
            self.opportunity,
            approved=True,
            approval_id="approval_test_001",
            execution_started_callback=lambda: {
                "started": False,
                "reason": "Test transition denial.",
            },
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "execution_failed")
        self.assertEqual(result["reason"], "Test transition denial.")
        self.assertTrue(result["approval_consumed"])
        self.assertEqual(len(approval_service.consumed), 1)
        self.assertEqual(executor_calls, [])
        self.assertIsNone(coordinator.last_execution)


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

    def test_unknown_geographic_eligibility_blocks_direct_execution(self):
        self.opportunity["metadata"]["geographic_eligibility"] = "unknown"

        result = self.coordinator.execute(
            self.opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertIn("Geographic eligibility", result["reason"])
        self.assertEqual(self.evidence_engine.records, [])

    def test_ineligible_geography_blocks_direct_execution(self):
        self.opportunity["metadata"]["geographic_eligibility"] = "ineligible"

        result = self.coordinator.execute(
            self.opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertIn("Geographic eligibility", result["reason"])
        self.assertEqual(self.evidence_engine.records, [])

    def test_missing_geographic_eligibility_blocks_direct_execution(self):
        self.opportunity["metadata"].pop("geographic_eligibility", None)

        result = self.coordinator.execute(
            self.opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "not_executable")
        self.assertIn("Geographic eligibility", result["reason"])
        self.assertEqual(self.evidence_engine.records, [])

    def _assert_assessment_blocks_direct_execution(
        self,
        assessment_field,
        assessment,
        expected_status,
    ):
        opportunity = dict(self.opportunity)
        if assessment is None:
            opportunity.pop(assessment_field, None)
        else:
            opportunity[assessment_field] = assessment

        approval_service = FakeApprovalService()
        executor_calls = []

        class TrackingExecutor:
            def run(self, **inputs):
                executor_calls.append(inputs)
                return {"status": "COMPLETED", "inputs": inputs}

        service_registry = FakeServiceRegistry()
        service_registry.services["data_job_orchestrator"] = TrackingExecutor()

        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=service_registry,
            evidence_engine=self.evidence_engine,
            approval_service=approval_service,
        )

        result = coordinator.execute(
            opportunity,
            approved=True,
            approval_id="approval_test_001",
            input_path="example.csv",
        )

        self.assertEqual(result["status"], expected_status)
        self.assertEqual(approval_service.consumed, [])
        self.assertEqual(executor_calls, [])
        self.assertIsNone(coordinator.last_execution)

    def test_missing_legitimacy_assessment_blocks_execution(self):
        self._assert_assessment_blocks_direct_execution(
            "legitimacy_assessment",
            None,
            "hold",
        )

    def test_review_legitimacy_assessment_blocks_execution(self):
        self._assert_assessment_blocks_direct_execution(
            "legitimacy_assessment",
            {"status": "review"},
            "approval_required",
        )

    def test_missing_evidence_assessment_blocks_execution(self):
        self._assert_assessment_blocks_direct_execution(
            "evidence_assessment",
            None,
            "hold",
        )

    def test_unsupported_evidence_assessment_blocks_execution(self):
        self._assert_assessment_blocks_direct_execution(
            "evidence_assessment",
            {"status": "unsupported"},
            "approval_required",
        )

    def test_runtime_authorization_blocks_unpassed_assessments(self):
        runtime_authorization = FakeRuntimeAuthorization()
        coordinator = WorkExecutionCoordinator(
            work_service_registry=FakeWorkServiceRegistry(),
            service_registry=FakeServiceRegistry(),
            evidence_engine=self.evidence_engine,
            runtime_authorization=runtime_authorization,
        )

        invalid_opportunities = []
        missing_legitimacy = dict(self.opportunity)
        missing_legitimacy.pop("legitimacy_assessment")
        invalid_opportunities.append(missing_legitimacy)

        review_legitimacy = dict(self.opportunity)
        review_legitimacy["legitimacy_assessment"] = {"status": "review"}
        invalid_opportunities.append(review_legitimacy)

        missing_evidence = dict(self.opportunity)
        missing_evidence.pop("evidence_assessment")
        invalid_opportunities.append(missing_evidence)

        unsupported_evidence = dict(self.opportunity)
        unsupported_evidence["evidence_assessment"] = {
            "status": "unsupported"
        }
        invalid_opportunities.append(unsupported_evidence)

        for opportunity in invalid_opportunities:
            with self.subTest(opportunity=opportunity):
                result = coordinator.authorize_runtime_execution(
                    token="runtime-token",
                    opportunity=opportunity,
                    service="data_quality",
                    executor="data_job_orchestrator",
                    inputs={"input_path": "example.csv"},
                )
                self.assertFalse(result["authorized"])
                self.assertTrue(
                    any(
                        term in result["reason"].lower()
                        for term in ("legitimacy", "evidence")
                    )
                )

        self.assertEqual(runtime_authorization.calls, [])
        self.assertIsNone(coordinator.last_execution)

    def test_approved_execution_reads_assessments_from_metadata(self):
        opportunity = dict(self.opportunity)
        legitimacy = opportunity.pop("legitimacy_assessment")
        evidence = opportunity.pop("evidence_assessment")
        opportunity["metadata"]["legitimacy_assessment"] = legitimacy
        opportunity["metadata"]["evidence_assessment"] = evidence

        result = self.coordinator.execute(
            opportunity,
            approved=True,
            input_path="example.csv",
        )

        self.assertEqual(result["status"], "completed")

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
