import os
import tempfile
import unittest
from unittest.mock import patch

from core.intelligence_orchestrator import IntelligenceOrchestrator


class TestIntelligenceOrchestrator(unittest.TestCase):

    def setUp(self):
        self._evidence_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._evidence_dir.cleanup)
        evidence_path = os.path.join(
            self._evidence_dir.name,
            "evidence.json",
        )
        self.orchestrator = IntelligenceOrchestrator(
            project_path=".",
            evidence_path=evidence_path,
        )

    def test_run_project_tests_uses_execution_engine(self):
        expected = {
            "success": True,
            "return_code": 0,
            "timed_out": False,
            "stdout": "tests passed",
            "stderr": "",
        }

        with patch.object(
            self.orchestrator.execution_engine,
            "run_tests",
            return_value=expected,
        ) as mocked_run:
            result = self.orchestrator.run_project_tests(
                test_path="tests",
                timeout=300,
            )

        mocked_run.assert_called_once_with(
            test_path="tests",
            timeout=300,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["return_code"], 0)
        self.assertFalse(result["timed_out"])
        self.assertEqual(
            result["operation"],
            "project_test_execution",
        )


    def test_execute_controlled_repair_uses_project_relative_target_and_repair_lifecycle(self):
        with tempfile.TemporaryDirectory() as project:
            target = os.path.join(project, "example.py")
            with open(target, "w", encoding="utf-8") as file:
                file.write("VALUE = 1\\n")

            orchestrator = IntelligenceOrchestrator(
                project_path=project,
                evidence_path=os.path.join(project, "evidence.json"),
            )
            approval = {
                "approval": {
                    "status": "approved",
                    "approved": True,
                },
                "repair_plan": {},
            }
            result = orchestrator.execute_controlled_repair(
                approval=approval,
                target_file="example.py",
                old_text="VALUE = 1",
                new_text="VALUE = 2",
                project_path=project,
            )

            self.assertTrue(result["success"])
            with open(target, "r", encoding="utf-8") as file:
                self.assertEqual(file.read(), "VALUE = 2\\n")
            self.assertTrue(
                os.path.exists(target + ".backup_before_controlled_change")
            )
            self.assertTrue(
                orchestrator.repair_engine.status()["state"]["executed"]
            )

            verification = orchestrator.verify_repair({
                "success": True,
                "evidence": {"test": "controlled repair lifecycle"},
            })
            self.assertEqual(verification["status"], "VERIFIED")

    def test_solve_with_runtime_verification_accepts_passing_project_tests(self):
        expected = {
            "success": True,
            "return_code": 0,
            "timed_out": False,
            "stdout": "All tests passed.",
            "stderr": "",
        }

        with patch.object(
            self.orchestrator.execution_engine,
            "run_tests",
            return_value=expected,
        ) as mocked_run:
            result = self.orchestrator.solve_with_runtime_verification(
                "Verify that the project test suite passes without regression failures.",
                test_path="tests/test_intelligence_orchestrator.py",
                timeout=60,
            )

        mocked_run.assert_called_once_with(
            test_path="tests/test_intelligence_orchestrator.py",
            timeout=60,
        )

        self.assertTrue(result["runtime_evidence"]["success"])
        self.assertTrue(result["evidence_evaluation"]["problem_resolved"])
        self.assertEqual(
            result["problem_solver_result"]["status"],
            "SUCCESS",
        )
        self.assertEqual(result["status"], "SUCCESS")


if __name__ == "__main__":
    unittest.main()
