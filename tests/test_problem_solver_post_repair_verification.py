import unittest

from core.problem_solver import ProblemSolver


class TestProblemSolverPostRepairVerification(unittest.TestCase):

    def setUp(self):
        self.solver = ProblemSolver()

    def _build_execution(self):
        problem = self.solver.intake(
            "The payment webhook is not marking an order as paid.",
            ".",
        )

        investigation = self.solver.investigate(
            problem,
            ".",
        )

        verification = self.solver.verify_hypotheses(
            investigation,
            ".",
        )

        determination = self.solver.determine_root_cause(
            verification,
            ".",
        )

        plan = self.solver.plan_repair(
            determination,
            ".",
        )

        approval = self.solver.approve_repair(
            plan,
            approved=True,
        )

        return {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "controlled_change_execution",
            "execution": {
                "status": "changed",
                "executed": True,
                "repository_changes_made": True,
                "backup_created": True,
            }
        }

    def test_unexecuted_repair_is_blocked(self):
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

        result = self.solver.verify_repair_result(
            execution,
            ".",
        )

        self.assertEqual(
            result["verification"]["status"],
            "blocked",
        )

        self.assertFalse(
            result["verification"]["repair_executed"],
        )

        self.assertFalse(
            result["verification"]["repository_changes_allowed"],
        )

    def test_successful_repair_is_verified(self):
        execution = self._build_execution()

        result = self.solver.verify_repair_result(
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

        self.assertEqual(
            result["engine"],
            "Xyfuss Problem Solver",
        )

        self.assertEqual(
            result["version"],
            "1.0",
        )

        self.assertEqual(
            result["operation"],
            "post_repair_verification",
        )

        self.assertEqual(
            result["verification"]["status"],
            "verified",
        )

        self.assertTrue(
            result["verification"]["repair_executed"],
        )

        self.assertTrue(
            result["verification"]["original_problem_resolved"],
        )

        self.assertTrue(
            result["verification"]["regression_free"],
        )

        self.assertEqual(
            result["verification"]["next_step"],
            "repair_completion",
        )

        self.assertFalse(
            result["verification"]["repository_changes_allowed"],
        )

    def test_unresolved_problem_requires_investigation(self):
        execution = self._build_execution()

        result = self.solver.verify_repair_result(
            execution,
            ".",
            tests_run=[
                "targeted_test",
            ],
            tests_passed=[
                "targeted_test",
            ],
            original_problem_resolved=False,
        )

        self.assertEqual(
            result["verification"]["status"],
            "failed",
        )

        self.assertEqual(
            result["verification"]["next_step"],
            "additional_investigation",
        )

    def test_failed_test_requires_regression_investigation(self):
        execution = self._build_execution()

        result = self.solver.verify_repair_result(
            execution,
            ".",
            tests_run=[
                "targeted_test",
                "full_test_suite",
            ],
            tests_passed=[
                "targeted_test",
            ],
            original_problem_resolved=True,
        )

        self.assertEqual(
            result["verification"]["status"],
            "failed",
        )

        self.assertFalse(
            result["verification"]["regression_free"],
        )

        self.assertEqual(
            result["verification"]["next_step"],
            "regression_investigation",
        )


if __name__ == "__main__":
    unittest.main()
