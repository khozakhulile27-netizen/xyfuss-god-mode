import unittest

from core.problem_solver import ProblemSolver


class TestProblemSolverRepairCompletion(unittest.TestCase):

    def setUp(self):
        self.solver = ProblemSolver()

    def test_failed_verification_blocks_completion(self):
        verification = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "post_repair_verification",
            "verification": {
                "status": "failed",
                "repair_executed": True,
                "original_problem_resolved": False,
                "regression_free": False,
                "next_step": "additional_investigation",
                "repository_changes_allowed": False,
            },
        }

        result = self.solver.complete_repair(verification)

        self.assertEqual(
            result["completion"]["status"],
            "blocked",
        )

        self.assertFalse(
            result["completion"]["completed"],
        )

        self.assertEqual(
            result["completion"]["next_step"],
            "post_repair_verification",
        )

        self.assertFalse(
            result["completion"]["repository_changes_allowed"],
        )

    def test_verified_repair_completes_lifecycle(self):
        verification = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "post_repair_verification",
            "verification": {
                "status": "verified",
                "repair_executed": True,
                "original_problem_resolved": True,
                "regression_free": True,
                "next_step": "repair_completion",
                "repository_changes_allowed": False,
            },
            "evidence": {
                "test_count": 2,
                "passed_count": 2,
            },
        }

        result = self.solver.complete_repair(verification)

        self.assertEqual(
            result["engine"],
            "Xyfuss Problem Solver",
        )

        self.assertEqual(
            result["operation"],
            "repair_completion",
        )

        self.assertEqual(
            result["completion"]["status"],
            "completed",
        )

        self.assertTrue(
            result["completion"]["completed"],
        )

        self.assertEqual(
            result["completion"]["next_step"],
            "learning_record",
        )

        self.assertFalse(
            result["completion"]["repository_changes_allowed"],
        )


if __name__ == "__main__":
    unittest.main()
