import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.problem_solver import ProblemSolver


class TestProblemSolverCompletionLearning(unittest.TestCase):

    def _build_verified_verification(self, solver):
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

        solver.approve_repair(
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

        return solver.verify_repair_result(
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

    def test_verified_completion_records_learning(self):
        with TemporaryDirectory() as temp_dir:
            solver = ProblemSolver(memory_path=temp_dir)

            verification = self._build_verified_verification(solver)

            result = solver.complete_repair_with_learning(
                verification=verification,
            )

            self.assertEqual(
                result["operation"],
                "repair_completion_learning",
            )

            self.assertEqual(
                result["completion"]["completion"]["status"],
                "completed",
            )

            self.assertTrue(
                result["completion"]["completion"]["completed"],
            )

            self.assertEqual(
                result["learning"]["learning"]["status"],
                "recorded",
            )

            self.assertTrue(
                result["learning"]["learning"]["recorded"],
            )

            self.assertTrue(
                result["learning"]["learning"]["verified"],
            )

            self.assertTrue(
                result["learning"]["learning"]["successful"],
            )

            self.assertTrue(
                result["learning"]["persistence"]["persisted"],
            )

            learning_file = Path(
                result["learning"]["persistence"]["path"]
            )

            self.assertTrue(learning_file.exists())

    def test_blocked_verification_cannot_record_learning(self):
        solver = ProblemSolver()

        execution = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "controlled_change_execution",
            "execution": {
                "status": "blocked",
                "executed": False,
                "repository_changes_made": False,
            },
        }

        verification = solver.verify_repair_result(
            execution,
            ".",
        )

        result = solver.complete_repair_with_learning(
            verification=verification,
        )

        self.assertEqual(
            result["completion"]["completion"]["status"],
            "blocked",
        )

        self.assertFalse(
            result["completion"]["completion"]["completed"],
        )

        self.assertEqual(
            result["learning"]["status"],
            "blocked",
        )

        self.assertFalse(
            result["learning"]["recorded"],
        )

        self.assertFalse(
            result["learning"]["repository_changes_allowed"],
        )

    def test_learning_path_can_be_overridden(self):
        with TemporaryDirectory() as temp_dir:
            solver = ProblemSolver()

            verification = self._build_verified_verification(solver)

            result = solver.complete_repair_with_learning(
                verification=verification,
                memory_path=temp_dir,
            )

            self.assertTrue(
                result["learning"]["persistence"]["persisted"],
            )

            self.assertTrue(
                Path(
                    result["learning"]["persistence"]["path"]
                ).exists()
            )


if __name__ == "__main__":
    unittest.main()
