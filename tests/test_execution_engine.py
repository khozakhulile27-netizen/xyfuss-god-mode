import unittest
from unittest.mock import patch

from core.execution_engine import ExecutionEngine


class TestExecutionEngine(unittest.TestCase):

    def test_run_tests_passes_explicit_timeout(self):
        engine = ExecutionEngine(project_path=".")

        expected = {
            "success": True,
            "return_code": 0,
            "timed_out": False,
        }

        with patch.object(
            engine,
            "run",
            return_value=expected,
        ) as mocked_run:
            result = engine.run_tests("tests", timeout=300)

        mocked_run.assert_called_once_with(
            ["python", "-m", "unittest", "discover", "-s", "tests"],
            timeout=300,
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["return_code"], 0)
        self.assertFalse(result["timed_out"])


if __name__ == "__main__":
    unittest.main()
