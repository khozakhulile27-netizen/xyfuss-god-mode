import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.problem_solver import ProblemSolver


class TestProblemSolverRepairLearning(unittest.TestCase):

    def _build_completed_repair(self, solver):
        problem = solver.intake(
            "The payment webhook is not marking an order as paid.",
            ".",
        )

        investigation = solver.investigate(problem, ".")
        verification = solver.verify_hypotheses(
            investigation,
            ".",
        )
        determination = solver.determine_root_cause(
            verification,
            ".",
        )
        plan = solver.plan_repair(
            determination,
            ".",
        )
        approval = solver.approve_repair(
            plan,
            approved=True,
        )

        execution = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "controlled_change_execution",
            "execution": {
                "status": "changed",
                "executed": True,
                "repository_changes_made": True,
                "backup_created": True,
            },
        }

        solver.last_controlled_change = execution

        post_repair = solver.verify_repair_result(
            execution,
            ".",
            tests_run=[
                "targeted_test",
                "full_test_suite",
            ],
            tests_passed=[
                "targeted_test",
                "full_test_suite",
            ],
            original_problem_resolved=True,
        )

        return solver.complete_repair(post_repair)

    def test_blocked_completion_cannot_become_learning(self):
        solver = ProblemSolver()

        blocked_completion = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "repair_completion",
            "verification": {
                "verification": {
                    "status": "failed",
                    "original_problem_resolved": False,
                    "regression_free": False,
                },
            },
            "completion": {
                "status": "blocked",
                "completed": False,
            },
        }

        result = solver.record_learning(blocked_completion)

        self.assertEqual(
            result["learning"]["status"],
            "blocked",
        )
        self.assertFalse(
            result["learning"]["recorded"],
        )
        self.assertFalse(
            result["learning"].get("successful", False),
        )
        self.assertFalse(
            result["learning"]["repository_changes_allowed"],
        )

    def test_verified_completion_creates_learning_record(self):
        with TemporaryDirectory() as temp_dir:
            solver = ProblemSolver(memory_path=temp_dir)

            completion = self._build_completed_repair(solver)

            result = solver.record_learning(completion)

            self.assertEqual(
                result["learning"]["status"],
                "recorded",
            )
            self.assertTrue(
                result["learning"]["recorded"],
            )
            self.assertTrue(
                result["learning"]["verified"],
            )
            self.assertTrue(
                result["learning"]["successful"],
            )
            self.assertFalse(
                result["learning"]["repository_changes_allowed"],
            )

            self.assertTrue(
                result["persistence"]["persisted"],
            )

            learning_file = Path(
                result["persistence"]["path"]
            )

            self.assertTrue(
                learning_file.exists(),
            )

            lines = learning_file.read_text(
                encoding="utf-8"
            ).strip().splitlines()

            self.assertEqual(
                len(lines),
                1,
            )

            stored = json.loads(lines[0])

            self.assertEqual(
                stored["operation"],
                "repair_learning_record",
            )

            self.assertTrue(
                stored["learning"]["recorded"],
            )

    def test_multiple_learning_records_append_without_overwriting(self):
        with TemporaryDirectory() as temp_dir:
            solver = ProblemSolver(memory_path=temp_dir)

            completion = self._build_completed_repair(solver)

            first = solver.record_learning(completion)
            second = solver.record_learning(completion)

            learning_file = Path(
                first["persistence"]["path"]
            )

            lines = learning_file.read_text(
                encoding="utf-8"
            ).strip().splitlines()

            self.assertEqual(
                len(lines),
                2,
            )

            self.assertTrue(
                second["learning"]["recorded"],
            )

    def test_learning_without_memory_path_is_not_persisted(self):
        solver = ProblemSolver()

        completion = self._build_completed_repair(solver)

        result = solver.record_learning(completion)

        self.assertEqual(
            result["learning"]["status"],
            "recorded",
        )
        self.assertTrue(
            result["learning"]["recorded"],
        )
        self.assertFalse(
            result["persistence"]["persisted"],
        )
        self.assertIsNone(
            result["persistence"]["path"],
        )


if __name__ == "__main__":
    unittest.main()
