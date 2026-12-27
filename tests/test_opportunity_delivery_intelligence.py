import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.challenge_registry import ChallengeRegistry
from core.evidence_engine import EvidenceEngine
from core.evidence_evaluator import EvidenceEvaluator
from core.opportunity_delivery_intelligence import OpportunityDeliveryIntelligence


class FakeAuditLog:
    def __init__(self):
        self.entries = []

    def record(self, event, category="system", data=None):
        self.entries.append({"event": event, "category": category, "data": data})


class FakeResponse:
    status = 200

    def __init__(self, body=b"XYFUSS DEMO READY"):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit=-1):
        return self.body[:limit]


class OpportunityDeliveryIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        root = Path(self.temp_dir.name)
        self.registry = ChallengeRegistry(root / "challenges.sqlite3")
        self.challenge = self.registry.create(
            "Example competition",
            source_url="https://organiser.example/competition",
            status="joined",
        )
        self.evidence = EvidenceEngine(file_path=str(root / "evidence.json"))
        self.audit = FakeAuditLog()
        self.odi = OpportunityDeliveryIntelligence(
            challenge_registry=self.registry,
            evidence_engine=self.evidence,
            evidence_evaluator=EvidenceEvaluator(),
            audit_log=self.audit,
        )

    def test_readiness_is_incomplete_when_proof_is_missing(self):
        report = self.odi.readiness_report(self.challenge["challenge_id"])
        self.assertEqual(report["status"], "incomplete")
        self.assertFalse(report["submission_ready"])
        self.assertTrue(any("requirements" in item for item in report["blockers"]))
        self.assertTrue(any("demo URL" in item for item in report["blockers"]))

    def test_artifact_presence_is_not_misrepresented_as_verification(self):
        artifact = Path(self.temp_dir.name) / "demo.txt"
        artifact.write_text("A real artifact", encoding="utf-8")
        record = self.odi.record_artifact(
            self.challenge["challenge_id"], "Demo artifact", artifact
        )
        self.assertEqual(record["status"], "present_unverified")
        self.assertFalse(record["verified"])
        self.assertEqual(self.evidence.records[-1]["verification"], "unverified")
        checked = self.odi.verify_artifact_integrity(
            self.challenge["challenge_id"], record["evidence_id"]
        )
        self.assertEqual(checked["status"], "integrity_verified")
        self.assertTrue(checked["verified"])

    def test_failed_validation_remains_incomplete(self):
        record = self.odi.record_validation(
            self.challenge["challenge_id"],
            "Project tests",
            {
                "success": False,
                "return_code": 1,
                "timed_out": False,
                "stdout": "1 failed",
                "stderr": "",
                "command": "python -m unittest",
            },
        )
        self.assertEqual(record["status"], "failed")
        self.assertFalse(record["verified"])

    def test_zero_collected_tests_are_not_accepted_as_validation(self):
        record = self.odi.record_validation(
            self.challenge["challenge_id"],
            "Project tests",
            {
                "success": True,
                "return_code": 0,
                "timed_out": False,
                "stdout": "no tests ran",
                "stderr": "",
                "command": "python -m unittest",
            },
        )
        self.assertEqual(record["status"], "failed")
        self.assertFalse(record["verified"])

    @patch("core.opportunity_delivery_intelligence.urlopen")
    def test_demo_smoke_test_performs_https_request_and_records_result(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse()
        record = self.odi.test_demo_url(
            self.challenge["challenge_id"],
            "https://demo.example/",
            expected_text="XYFUSS DEMO READY",
        )
        self.assertEqual(record["status"], "passed")
        self.assertTrue(record["verified"])
        mocked_urlopen.assert_called_once()

    def test_demo_test_rejects_non_https_urls(self):
        with self.assertRaises(ValueError):
            self.odi.test_demo_url(
                self.challenge["challenge_id"], "http://demo.example/"
            )

    def test_readiness_requires_all_minimum_gates_and_never_changes_status(self):
        artifact = Path(self.temp_dir.name) / "build.zip"
        artifact.write_bytes(b"demo build")
        self.registry.update(
            self.challenge["challenge_id"],
            requirements=["Provide a working demonstration"],
            deliverables=["Build artifact", "Working demo"],
        )
        self.odi.record_artifact(
            self.challenge["challenge_id"], "Build artifact", artifact
        )
        self.odi.record_validation(
            self.challenge["challenge_id"],
            "Unit tests",
            {
                "success": True,
                "return_code": 0,
                "timed_out": False,
                "stdout": "All tests passed",
                "stderr": "",
                "command": "python -m unittest",
            },
        )
        artifact_record = self.odi.record_artifact(
            self.challenge["challenge_id"], "Build artifact", artifact
        )
        self.odi.verify_artifact_integrity(
            self.challenge["challenge_id"], artifact_record["evidence_id"]
        )
        with patch(
            "core.opportunity_delivery_intelligence.urlopen",
            return_value=FakeResponse(),
        ):
            self.odi.test_demo_url(
                self.challenge["challenge_id"],
                "https://demo.example/",
                expected_text="XYFUSS DEMO READY",
            )
        self.odi.record_demo_journey(
            self.challenge["challenge_id"],
            "Judge landing page journey",
            {
                "success": True,
                "return_code": 0,
                "timed_out": False,
                "stdout": "Browser journey completed",
                "stderr": "",
                "command": "browser-test-runner",
            },
            [{"name": "Open demo and locate project overview", "passed": True}],
        )
        report = self.odi.readiness_report(self.challenge["challenge_id"])
        self.assertEqual(report["status"], "ready_for_owner_review")
        self.assertTrue(report["submission_ready"])
        self.assertTrue(report["owner_approval_required"])
        self.assertEqual(
            self.registry.get(self.challenge["challenge_id"])["status"],
            "joined",
        )
        self.assertTrue(any(
            "not a guarantee" in item for item in report["limitations"]
        ))


if __name__ == "__main__":
    unittest.main()
