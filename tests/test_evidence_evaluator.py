import unittest

from core.evidence_evaluator import EvidenceEvaluator


class TestProjectTestEvidence(unittest.TestCase):
    def setUp(self):
        self.evaluator = EvidenceEvaluator()
        self.problem = (
            "Verify that the project test suite passes "
            "without regression failures."
        )

    def evaluate_stdout(self, stdout):
        return self.evaluator.evaluate_problem(
            problem=self.problem,
            evidence={
                "success": True,
                "return_code": 0,
                "timed_out": False,
                "stdout": stdout,
                "stderr": "",
            },
            check_type="project_test_execution",
        )

    def test_passing_pytest_output_is_accepted(self):
        result = self.evaluate_stdout("12 passed")
        self.assertTrue(result["problem_resolved"])

    def test_explicit_passing_summary_is_accepted(self):
        result = self.evaluate_stdout("All tests passed.")
        self.assertTrue(result["problem_resolved"])

    def test_no_tests_collected_is_rejected(self):
        result = self.evaluate_stdout("no tests ran")
        self.assertFalse(result["problem_resolved"])

    def test_empty_output_is_rejected(self):
        result = self.evaluate_stdout("")
        self.assertFalse(result["problem_resolved"])

    def test_collection_error_is_rejected(self):
        result = self.evaluate_stdout(
            "ERROR: file or directory not found"
        )
        self.assertFalse(result["problem_resolved"])

    def test_zero_passed_tests_is_rejected(self):
        result = self.evaluate_stdout("0 passed")
        self.assertFalse(result["problem_resolved"])

    def test_no_tests_passed_is_rejected(self):
        result = self.evaluate_stdout("No tests passed.")
        self.assertFalse(result["problem_resolved"])

    def test_zero_tests_passed_is_rejected(self):
        result = self.evaluate_stdout("0 tests passed")
        self.assertFalse(result["problem_resolved"])


if __name__ == "__main__":
    unittest.main()
