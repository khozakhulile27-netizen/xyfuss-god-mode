import unittest
from unittest.mock import patch

from core.intelligence_orchestrator import IntelligenceOrchestrator


class TestIntelligenceOrchestrator(unittest.TestCase):

    def setUp(self):
        self.orchestrator = IntelligenceOrchestrator(
            project_path="."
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


if __name__ == "__main__":
    unittest.main()
