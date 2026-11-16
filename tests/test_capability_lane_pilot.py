import csv
import os
import tempfile
import unittest

from openpyxl import Workbook, load_workbook

from core.data_anomaly_detector import DataAnomalyDetector
from core.data_cleaner import DataCleaner
from core.data_job_orchestrator import DataJobOrchestrator
from core.data_profiler import DataProfiler
from core.data_validator import DataValidator
from core.work_delivery_verifier import WorkDeliveryVerifier
from core.work_execution_coordinator import WorkExecutionCoordinator


class FakeWorkServiceRegistry:
    def __init__(self):
        self.services = {
            "data_quality": {
                "name": "data_quality",
                "status": "available",
                "executor": "data_job_orchestrator",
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


class FakeServiceRegistry:
    def __init__(self, executor):
        self.executor = executor

    def get(self, name):
        if name == "data_job_orchestrator":
            return self.executor
        return None


class FakeRuntimeAuthorization:
    def authorize(self, **kwargs):
        return {
            "authorized": True,
            "authorization_id": "runtime_test_001",
            "opportunity_id": kwargs["opportunity"].get("opportunity_id"),
            "service": kwargs["service"],
            "executor": kwargs["executor"],
            "inputs": kwargs["inputs"],
            "risk_level": "low",
        }

    def validate(self, **kwargs):
        return {
            "authorized": True,
            "authorization_id": "runtime_test_001",
            "opportunity_id": kwargs["opportunity_id"],
            "service": kwargs["service"],
            "executor": kwargs["executor"],
            "inputs": kwargs["inputs"],
            "risk_level": "low",
        }

    def consume(self, authorization_id):
        return {
            "consumed": True,
            "authorization_id": authorization_id,
        }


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


class TestCapabilityLanePilot(unittest.TestCase):
    def test_real_data_quality_service_executes_and_delivers(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "source.csv")
            output_path = os.path.join(temp_dir, "cleaned.csv")
            report_path = os.path.join(temp_dir, "report.json")

            with open(
                input_path,
                "w",
                encoding="utf-8",
                newline="",
            ) as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=["name", "value"],
                )
                writer.writeheader()
                writer.writerow({"name": " Alpha ", "value": "10"})
                writer.writerow({"name": " Alpha ", "value": "10"})
                writer.writerow({"name": "Beta", "value": "20"})

            audit_log = type(
                "FakeAuditLog",
                (),
                {
                    "record": lambda self, *args, **kwargs: None,
                },
            )()

            executor = DataJobOrchestrator(
                profiler=DataProfiler(),
                cleaner=DataCleaner(),
                validator=DataValidator(),
                anomaly_detector=DataAnomalyDetector(),
                audit_log=audit_log,
            )

            work_service_registry = FakeWorkServiceRegistry()
            service_registry = FakeServiceRegistry(executor)
            evidence_engine = FakeEvidenceEngine()
            opportunity_intelligence = FakeOpportunityIntelligence()

            execution_coordinator = WorkExecutionCoordinator(
                work_service_registry=work_service_registry,
                service_registry=service_registry,
                evidence_engine=evidence_engine,
                runtime_authorization=FakeRuntimeAuthorization(),
            )

            opportunity = {
                "opportunity_id": "opp_capability_pilot_001",
                "status": "accepted",
                "metadata": {
                    "lane": "xyfuss_capability",
                    "legitimacy_assessment": {"status": "pass"},
                    "evidence_assessment": {"status": "supported"},
                    "service_match": {
                        "match": True,
                        "service": "data_quality",
                        "executor": "data_job_orchestrator",
                    },
                },
            }

            inputs = {
                "input_path": input_path,
                "output_path": output_path,
                "report_path": report_path,
            }

            execution = execution_coordinator.execute_runtime(
                token="runtime-token-001",
                opportunity=opportunity,
                service="data_quality",
                executor="data_job_orchestrator",
                inputs=inputs,
            )

            self.assertEqual(execution["status"], "completed")
            self.assertEqual(
                execution["result"]["status"],
                "COMPLETED",
            )
            self.assertTrue(os.path.exists(output_path))
            self.assertTrue(os.path.exists(report_path))

            verifier = WorkDeliveryVerifier(
                work_service_registry=work_service_registry,
                evidence_engine=evidence_engine,
                opportunity_intelligence=opportunity_intelligence,
            )

            verification = verifier.verify(
                opportunity=opportunity,
                execution=execution,
            )

            self.assertTrue(verification["verified"])
            self.assertEqual(
                verification["service"],
                "data_quality",
            )
            self.assertEqual(
                opportunity_intelligence.updates,
                [
                    {
                        "opportunity_id": "opp_capability_pilot_001",
                        "status": "verified_ready_for_delivery",
                    }
                ],
            )
            self.assertTrue(
                any(
                    record.get("verification") == "verified"
                    for record in evidence_engine.records
                )
            )


    def test_real_xlsx_data_quality_service_executes_and_delivers(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "source.xlsx")
            output_path = os.path.join(temp_dir, "cleaned.xlsx")
            report_path = os.path.join(temp_dir, "report.json")

            workbook = Workbook()
            worksheet = workbook.active
            worksheet.append(["name", "value"])
            worksheet.append([" Alpha ", 10])
            worksheet.append([" Alpha ", 10])
            worksheet.append(["Beta", 20])
            workbook.save(input_path)
            workbook.close()

            audit_log = type(
                "FakeAuditLog",
                (),
                {
                    "record": lambda self, *args, **kwargs: None,
                },
            )()

            executor = DataJobOrchestrator(
                profiler=DataProfiler(),
                cleaner=DataCleaner(),
                validator=DataValidator(),
                anomaly_detector=DataAnomalyDetector(),
                audit_log=audit_log,
            )

            work_service_registry = FakeWorkServiceRegistry()
            service_registry = FakeServiceRegistry(executor)
            evidence_engine = FakeEvidenceEngine()
            opportunity_intelligence = FakeOpportunityIntelligence()

            execution_coordinator = WorkExecutionCoordinator(
                work_service_registry=work_service_registry,
                service_registry=service_registry,
                evidence_engine=evidence_engine,
                runtime_authorization=FakeRuntimeAuthorization(),
            )

            opportunity = {
                "opportunity_id": "opp_capability_pilot_xlsx_001",
                "status": "accepted",
                "metadata": {
                    "lane": "xyfuss_capability",
                    "legitimacy_assessment": {"status": "pass"},
                    "evidence_assessment": {"status": "supported"},
                    "service_match": {
                        "match": True,
                        "service": "data_quality",
                        "executor": "data_job_orchestrator",
                    },
                },
            }

            inputs = {
                "input_path": input_path,
                "output_path": output_path,
                "report_path": report_path,
            }

            execution = execution_coordinator.execute_runtime(
                token="runtime-token-xlsx-001",
                opportunity=opportunity,
                service="data_quality",
                executor="data_job_orchestrator",
                inputs=inputs,
            )

            self.assertEqual(execution["status"], "completed")
            self.assertEqual(
                execution["result"]["status"],
                "COMPLETED",
            )
            self.assertTrue(os.path.exists(output_path))
            self.assertTrue(os.path.exists(report_path))

            cleaned_workbook = load_workbook(
                output_path,
                read_only=True,
                data_only=True,
            )
            try:
                cleaned_rows = list(
                    cleaned_workbook.active.iter_rows(
                        values_only=True
                    )
                )
            finally:
                cleaned_workbook.close()

            self.assertEqual(
                cleaned_rows,
                [
                    ("name", "value"),
                    ("Alpha", 10),
                    ("Beta", 20),
                ],
            )

            self.assertEqual(
                execution["result"]["summary"]["quality_score"]["score"],
                100,
            )
            self.assertEqual(
                execution["result"]["summary"]["anomalies_detected"],
                0,
            )

            verifier = WorkDeliveryVerifier(
                work_service_registry=work_service_registry,
                evidence_engine=evidence_engine,
                opportunity_intelligence=opportunity_intelligence,
            )

            verification = verifier.verify(
                opportunity=opportunity,
                execution=execution,
            )

            self.assertTrue(verification["verified"])
            self.assertEqual(
                verification["service"],
                "data_quality",
            )
            self.assertEqual(
                opportunity_intelligence.updates,
                [
                    {
                        "opportunity_id": "opp_capability_pilot_xlsx_001",
                        "status": "verified_ready_for_delivery",
                    }
                ],
            )
            self.assertTrue(
                any(
                    record.get("verification") == "verified"
                    for record in evidence_engine.records
                )
            )


if __name__ == "__main__":
    unittest.main()
