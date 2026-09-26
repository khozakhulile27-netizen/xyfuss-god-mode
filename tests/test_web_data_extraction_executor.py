import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from core.web_data_extraction_executor import WebDataExtractionExecutor


class FakeRuntimePathPolicy:
    def __init__(self, workspace):
        self.workspace = Path(workspace).resolve()

    def validate(self, path, role="path"):
        resolved = Path(path).resolve()
        try:
            resolved.relative_to(self.workspace)
        except ValueError as error:
            raise ValueError(
                f"Runtime {role} must remain inside the runtime workspace."
            ) from error
        return str(resolved)


class FakeCollector:
    def __init__(self, records=None, retrieval_status="SUCCESS"):
        self.records = records or []
        self.retrieval_status = retrieval_status

    def collect_url(self, url, source_name="public_web", source_type="web"):
        return {
            "source": {
                "name": source_name,
                "source_type": source_type,
                "url": url,
            },
            "retrieval": {
                "status": self.retrieval_status,
            },
            "content": b"<html></html>",
        }

    def extract_json_ld(
        self,
        observation,
        content,
        max_records=50,
    ):
        records = self.records[:max_records]
        return {
            "available": bool(records),
            "records": records,
            "record_count": len(records),
            "source": observation["source"],
        }


class FakeDataJobOrchestrator:
    def __init__(self, status="COMPLETED"):
        self.calls = []
        self.status = status

    def run(self, input_path, output_path=None, report_path=None):
        cleaned_path = str(
            Path(input_path).with_name(
                f"{Path(input_path).stem}_cleaned{Path(input_path).suffix}"
            )
        )
        report_path = report_path or "data/data_jobs/web_data_job.json"
        self.calls.append(
            {
                "input_path": input_path,
                "output_path": output_path,
                "report_path": report_path,
            }
        )
        return {
            "status": self.status,
            "input_path": input_path,
            "output_path": cleaned_path,
            "report_path": report_path,
            "summary": {
                "quality_score": 1.0 if self.status == "COMPLETED" else 0.4,
                "validation_passed": self.status == "COMPLETED",
                "anomalies_detected": [],
                "source_preserved": True,
            },
        }


class TestWebDataExtractionExecutor(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "runtime_workspace"
        self.workspace.mkdir()

        self.output = self.workspace / "web_data.json"
        self.report = self.workspace / "web_data_report.json"

        self.collector = FakeCollector(
            records=[
                {
                    "@context": "https://schema.org",
                    "@type": "JobPosting",
                    "title": "Python Data Extraction Contract",
                }
            ]
        )
        self.orchestrator = FakeDataJobOrchestrator()
        self.path_policy = FakeRuntimePathPolicy(self.workspace)
        self.evidence_engine = Mock()
        self.audit_log = Mock()

        self.executor = WebDataExtractionExecutor(
            collector=self.collector,
            data_job_orchestrator=self.orchestrator,
            runtime_path_policy=self.path_policy,
            evidence_engine=self.evidence_engine,
            audit_log=self.audit_log,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_rejects_non_http_url(self):
        with self.assertRaises(ValueError):
            self.executor.run(
                urls=["file:///tmp/job.html"],
                output_path=self.output,
            )

    def test_rejects_output_outside_runtime_workspace(self):
        outside = Path(self.temp_dir.name) / "outside.json"

        with self.assertRaises(ValueError):
            self.executor.run(
                urls=["https://example.test/job"],
                output_path=outside,
            )

    def test_rejects_more_urls_than_page_limit(self):
        with self.assertRaises(ValueError):
            self.executor.run(
                urls=[
                    "https://example.test/job-1",
                    "https://example.test/job-2",
                ],
                output_path=self.output,
                max_pages=1,
            )

    def test_no_structured_data_does_not_run_data_quality_pipeline(self):
        self.collector.records = []

        result = self.executor.run(
            urls=["https://example.test/job"],
            output_path=self.output,
        )

        self.assertEqual(result["status"], "NO_STRUCTURED_DATA")
        self.assertFalse(result["execution"])
        self.assertEqual(result["records_extracted"], 0)
        self.assertEqual(self.orchestrator.calls, [])
        self.assertFalse(self.output.exists())

    def test_failed_retrieval_does_not_create_dataset(self):
        self.collector.retrieval_status = "HTTP_ERROR"

        result = self.executor.run(
            urls=["https://example.test/job"],
            output_path=self.output,
        )

        self.assertEqual(result["status"], "NO_STRUCTURED_DATA")
        self.assertEqual(result["records_extracted"], 0)
        self.assertEqual(self.orchestrator.calls, [])
        self.assertFalse(self.output.exists())

    def test_successful_extraction_preserves_source_and_runs_quality_pipeline(
        self,
    ):
        result = self.executor.run(
            urls=["https://example.test/job"],
            output_path=self.output,
            report_path=self.report,
        )

        self.assertEqual(result["status"], "COMPLETED")
        self.assertTrue(result["execution"])
        self.assertEqual(result["records_extracted"], 1)
        self.assertEqual(result["urls_retrieved"], 1)
        self.assertEqual(
            result["output_path"],
            str(self.output.with_name("web_data_cleaned.json")),
        )
        self.assertEqual(result["report_path"], str(self.report.resolve()))

        self.assertTrue(self.output.exists())

        written = json.loads(
            self.output.read_text(encoding="utf-8")
        )

        self.assertEqual(
            written[0]["title"],
            "Python Data Extraction Contract",
        )
        self.assertEqual(
            written[0]["_source_url"],
            "https://example.test/job",
        )
        self.assertEqual(
            written[0]["_source_type"],
            "public_web",
        )

        self.assertEqual(len(self.orchestrator.calls), 1)
        self.assertEqual(
            self.orchestrator.calls[0]["input_path"],
            str(self.output.resolve()),
        )
        self.assertEqual(
            self.orchestrator.calls[0]["report_path"],
            str(self.report.resolve()),
        )

        self.evidence_engine.create_record.assert_called_once()
        evidence_call = self.evidence_engine.create_record.call_args.kwargs
        self.assertEqual(
            evidence_call["classification"],
            "observation",
        )
        self.assertEqual(
            evidence_call["verification"],
            "unverified",
        )

        self.audit_log.record.assert_called_once()
        self.assertEqual(
            self.audit_log.record.call_args.args[0],
            "web_data_extraction_completed",
        )

    def test_validation_errors_are_propagated(self):
        self.orchestrator.status = "COMPLETED_WITH_VALIDATION_ERRORS"

        result = self.executor.run(
            urls=["https://example.test/job"],
            output_path=self.output,
            report_path=self.report,
        )

        self.assertEqual(
            result["status"],
            "COMPLETED_WITH_VALIDATION_ERRORS",
        )
        self.assertTrue(result["execution"])
        self.assertFalse(result["data_quality"]["summary"]["validation_passed"])
        self.assertEqual(
            result["output_path"],
            str(self.output.with_name("web_data_cleaned.json")),
        )
        self.assertEqual(result["report_path"], str(self.report.resolve()))

    def test_status_reports_last_execution(self):
        self.assertIsNone(self.executor.status()["last_execution"])

        result = self.executor.run(
            urls=["https://example.test/job"],
            output_path=self.output,
        )

        status = self.executor.status()

        self.assertEqual(status["version"], "1.0")
        self.assertEqual(status["last_execution"], result)


if __name__ == "__main__":
    unittest.main()
