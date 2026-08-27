import unittest

from core.problem_solver import ProblemSolver


class TestProblemSolverInvestigation(unittest.TestCase):

    def setUp(self):
        self.solver = ProblemSolver()

    def test_investigate_problem(self):
        problem = self.solver.intake(
            "The payment webhook is not marking an order as paid.",
            ".",
        )

        result = self.solver.investigate(problem, ".")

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
            "root_cause_investigation",
        )

        self.assertEqual(
            result["investigation"]["status"],
            "investigated",
        )

        self.assertEqual(
            result["investigation"]["next_step"],
            "hypothesis_verification",
        )

        self.assertFalse(
            result["investigation"]["repository_changes_allowed"]
        )

        self.assertGreaterEqual(
            len(result["evidence"]),
            1,
        )

        self.assertGreaterEqual(
            len(result["hypotheses"]),
            1,
        )

    def test_investigate_last_problem(self):
        self.solver.intake(
            "The payment webhook is not marking an order as paid.",
            ".",
        )

        result = self.solver.investigate()

        self.assertEqual(
            result["investigation"]["status"],
            "investigated",
        )

    def test_investigate_string_problem(self):
        result = self.solver.investigate(
            "The payment webhook is not marking an order as paid.",
            ".",
        )

        self.assertEqual(
            result["problem"]["category"],
            "business",
        )

        self.assertEqual(
            result["investigation"]["next_step"],
            "hypothesis_verification",
        )


if __name__ == "__main__":
    unittest.main()
