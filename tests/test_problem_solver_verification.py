import unittest

from core.problem_solver import ProblemSolver


class TestProblemSolverVerification(unittest.TestCase):

    def setUp(self):
        self.solver = ProblemSolver()

    def _build_investigation(self):
        problem = self.solver.intake(
            "The payment webhook is not marking an order as paid.",
            ".",
        )

        return self.solver.investigate(
            problem,
            ".",
        )

    def test_verify_hypotheses(self):
        investigation = self._build_investigation()

        result = self.solver.verify_hypotheses(
            investigation,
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
            "hypothesis_verification",
        )

        self.assertEqual(
            result["verification"]["status"],
            "verified",
        )

        self.assertGreaterEqual(
            result["verification"]["hypothesis_count"],
            1,
        )

        self.assertGreaterEqual(
            result["verification"]["supported_count"],
            1,
        )

        self.assertEqual(
            result["verification"]["next_step"],
            "root_cause_determination",
        )

        self.assertFalse(
            result["verification"]["repository_changes_allowed"]
        )

    def test_verify_last_investigation(self):
        self._build_investigation()

        result = self.solver.verify_hypotheses()

        self.assertEqual(
            result["verification"]["status"],
            "verified",
        )

    def test_supported_hypothesis_contains_evidence(self):
        investigation = self._build_investigation()

        result = self.solver.verify_hypotheses(
            investigation,
            ".",
        )

        hypothesis = result["hypotheses"][0]

        self.assertEqual(
            hypothesis["status"],
            "supported",
        )

        self.assertGreaterEqual(
            len(hypothesis["supporting_evidence"]),
            1,
        )

        self.assertIn(
            hypothesis["confidence"],
            ("medium", "high"),
        )


if __name__ == "__main__":
    unittest.main()
