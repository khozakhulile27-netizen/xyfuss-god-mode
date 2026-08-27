import unittest

from core.problem_solver import ProblemSolver


class TestProblemSolver(unittest.TestCase):

    def setUp(self):
        self.solver = ProblemSolver()

    def test_problem_intake(self):
        result = self.solver.intake(
            "The payment webhook is not marking an order as paid.",
            ".",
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
            "problem_intake",
        )

        self.assertEqual(
            result["problem"]["category"],
            "business",
        )

        self.assertIn(
            "payment_webhook",
            result["problem"]["affected_components"],
        )

        self.assertIn(
            "order",
            result["problem"]["affected_components"],
        )

        self.assertEqual(
            result["investigation"]["next_step"],
            "root_cause_investigation",
        )

        self.assertFalse(
            result["investigation"]["repository_changes_allowed"]
        )

    def test_status_after_intake(self):
        self.solver.intake(
            "The payment webhook is not marking an order as paid.",
            ".",
        )

        status = self.solver.status()

        self.assertTrue(
            status["received"]
        )

        self.assertEqual(
            status["category"],
            "business",
        )

        self.assertGreater(
            status["affected_components"],
            0,
        )

        self.assertEqual(
            status["next_step"],
            "root_cause_investigation",
        )

    def test_empty_description_is_rejected(self):
        with self.assertRaises(ValueError):
            self.solver.intake("")

    def test_non_string_description_is_rejected(self):
        with self.assertRaises(ValueError):
            self.solver.intake(None)


if __name__ == "__main__":
    unittest.main()
