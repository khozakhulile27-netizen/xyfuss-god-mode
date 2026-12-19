import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.coding_work_executor import CodingWorkExecutor
from core.approval_service import ApprovalService


class FakeProblemSolver:
    def approve_repair(self, repair_plan=None, approved=False):
        return {
            "approval": {
                "status": "approved" if approved else "awaiting_approval",
                "approved": bool(approved),
            },
            "repair_plan": repair_plan,
        }


class FakeOrchestrator:
    def __init__(self, project_path=".", memory_path="data/memory.json"):
        self.project_path = project_path
        self.memory_path = memory_path
        self.problem_solver = FakeProblemSolver()

    def solve(self, problem):
        return {
            "status": "SUCCESS",
            "problem_solver_result": {
                "status": "SUCCESS",
                "repair_plan": {
                    "planning": {
                        "status": "planned",
                    }
                },
            },
            "problem": {
                "problem": {
                    "description": problem,
                }
            },
            "determination": {
                "determination": {
                    "status": "determined",
                }
            },
            "repair_plan": {
                "planning": {
                    "status": "planned",
                }
            },
        }

    def execute_controlled_repair(
        self,
        approval=None,
        target_file=None,
        old_text=None,
        new_text=None,
        project_path=None,
    ):
        return {
            "success": True,
            "problem_solver": {
                "execution": {
                    "executed": True,
                    "target": target_file,
                }
            },
            "repair_engine": {
                "status": "EXECUTED",
            },
        }

    def verify_python_file(self, relative_path):
        return {
            "target": relative_path,
            "success": True,
            "return_code": 0,
            "timed_out": False,
            "stdout": "",
            "stderr": "",
            "evidence": {},
        }

    def run_project_tests(self, test_path="tests", timeout=300):
        return {
            "operation": "project_test_execution",
            "test_path": test_path,
            "timeout": timeout,
            "success": True,
            "return_code": 0,
            "timed_out": False,
            "stdout": "tests passed",
            "stderr": "",
            "evidence": {
                "tests_passed": True,
            },
        }

    def evaluate_evidence(self, problem, evidence, check_type):
        return {
            "problem_resolved": True,
            "learnable": True,
            "confidence": "HIGH",
            "conclusion": "Project tests prove the coding problem was resolved.",
            "cause": "Example function returned the incorrect greeting.",
            "solution": "Updated the greeting returned by the example function.",
            "lesson": "Verified coding changes through project-test evidence.",
        }

    def verify_repair(self, verification_result):
        return {
            "status": "VERIFIED" if verification_result.get("success") else "VERIFICATION_FAILED",
            "verification": verification_result,
        }

    def learn_verified_solution(
        self,
        problem,
        cause,
        solution,
        lesson,
        verification,
    ):
        return {
            "learned": True,
            "record": {
                "problem": problem,
                "cause": cause,
                "solution": solution,
                "lesson": lesson,
                "verification": verification,
            },
        }


class TestCodingWorkExecutor(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "runtime_workspace"
        self.workspace.mkdir()

        self.project = self.workspace / "coding_job"
        self.project.mkdir()
        (self.project / "tests").mkdir()

        self.target = self.project / "example.py"
        self.target.write_text(
            "def greet():\n"
            "    return 'hello'\n",
            encoding="utf-8",
        )

        self.approvals = ApprovalService(
            file_path=str(Path(self.temp_dir.name) / "approvals.json")
        )
        self.training_dataset_path = Path(self.temp_dir.name) / "training" / "verified.jsonl"
        self.executor = CodingWorkExecutor(
            workspace_path=self.workspace,
            approval_service=self.approvals,
            training_dataset_path=self.training_dataset_path,
        )

    def make_approval(self, scope=None):
        request = self.approvals.create_request(
            action="coding_test",
            scope=scope or (str(self.project) + ":example.py"),
            reason="Test controlled coding executor approval.",
            risk="medium",
            opportunity_id="coding-job-1",
        )
        decision = self.approvals.respond(request["token"], "accept")
        self.assertTrue(decision["approved"])
        return {
            "approval_id": request["approval_id"],
            "action": "coding_test",
            "opportunity_id": "coding-job-1",
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_rejects_project_outside_workspace(self):
        outside = Path(self.temp_dir.name) / "outside"
        outside.mkdir()

        with self.assertRaises(ValueError):
            self.executor.run(
                problem="Fix the example function.",
                project_path=outside,
            )

    def test_requires_problem(self):
        with self.assertRaises(ValueError):
            self.executor.run(
                problem="",
                project_path=self.project,
            )

    @patch(
        "core.coding_work_executor.IntelligenceOrchestrator",
        FakeOrchestrator,
    )
    def test_requires_approval_before_change(self):
        result = self.executor.run(
            problem="Fix the example function.",
            project_path=self.project,
        )

        self.assertEqual(result["status"], "APPROVAL_REQUIRED")
        self.assertFalse(result["execution"])

        self.assertEqual(
            self.target.read_text(encoding="utf-8"),
            "def greet():\n"
            "    return 'hello'\n",
        )

    @patch(
        "core.coding_work_executor.IntelligenceOrchestrator",
        FakeOrchestrator,
    )
    def test_requires_change_details_after_approval(self):
        with self.assertRaises(ValueError):
            self.executor.run(
                problem="Fix the example function.",
                project_path=self.project,
                approval=self.make_approval(),
            )

    @patch(
        "core.coding_work_executor.IntelligenceOrchestrator",
        FakeOrchestrator,
    )
    def test_rejects_forged_boolean_approval(self):
        result = self.executor.run(
            problem="Fix the example function.",
            project_path=self.project,
            target_file="example.py",
            old_text="return 'hello'",
            new_text="return 'hello world'",
            approval={"approved": True},
        )
        self.assertEqual(result["status"], "APPROVAL_REQUIRED")
        self.assertFalse(result["execution"])

    @patch(
        "core.coding_work_executor.IntelligenceOrchestrator",
        FakeOrchestrator,
    )
    def test_rejects_approval_for_a_different_target_scope(self):
        result = self.executor.run(
            problem="Fix the example function.",
            project_path=self.project,
            target_file="example.py",
            old_text="return 'hello'",
            new_text="return 'hello world'",
            approval=self.make_approval(scope=str(self.project) + ":other.py"),
        )
        self.assertEqual(result["status"], "APPROVAL_REQUIRED")
        self.assertFalse(result["execution"])

    def test_rejects_symlink_target_path(self):
        other = self.project / "other.py"
        other.write_text("VALUE = 1\\n", encoding="utf-8")
        link = self.project / "linked.py"
        link.symlink_to(other)
        with self.assertRaises(ValueError):
            self.executor.run(
                problem="Change a controlled file.",
                project_path=self.project,
                target_file="linked.py",
                old_text="VALUE = 1",
                new_text="VALUE = 2",
                approval=self.make_approval(scope=str(self.project) + ":linked.py"),
            )

    def test_rejects_parent_traversal_target_path(self):
        with self.assertRaises(ValueError):
            self.executor.run(
                problem="Change a controlled file.",
                project_path=self.project,
                target_file="../outside.py",
                old_text="VALUE = 1",
                new_text="VALUE = 2",
                approval=self.make_approval(scope=str(self.project) + ":../outside.py"),
            )

    @patch(
        "core.coding_work_executor.IntelligenceOrchestrator",
        FakeOrchestrator,
    )
    def test_successful_controlled_execution(self):
        result = self.executor.run(
            problem="Fix the example function.",
            project_path=self.project,
            target_file="example.py",
            old_text="return 'hello'",
            new_text="return 'hello world'",
            approval=self.make_approval(),
        )

        self.assertEqual(result["status"], "COMPLETED_VERIFIED")
        self.assertTrue(result["execution"])
        self.assertTrue(result["verification"]["success"])
        self.assertTrue(result["tests"]["success"])
        self.assertTrue(result["evidence_evaluation"]["problem_resolved"])
        self.assertTrue(result["verification_record"]["learnable"])
        self.assertTrue(result["learning"]["learned"])
        self.assertTrue(result["training_example"]["recorded"])
        self.assertTrue(self.training_dataset_path.is_file())
        self.assertEqual(
            self.training_dataset_path.read_text(encoding="utf-8").count("\\n"),
            1,
        )


if __name__ == "__main__":
    unittest.main()
