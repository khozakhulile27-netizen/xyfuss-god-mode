import json
import tempfile
import unittest
from pathlib import Path

from core.memory import Memory


class TestMemory(unittest.TestCase):

    def test_persistent_memory_round_trip(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_path = Path(temp_dir) / "memory.json"

            memory = Memory(file_path=str(memory_path))

            record = memory.record_experience(
                experience="Xyfuss successfully executed a verified test suite.",
                source="unit_test",
                verified=True,
            )

            self.assertTrue(memory_path.exists())
            self.assertEqual(record["type"], "experience")

            reloaded = Memory(file_path=str(memory_path))

            self.assertEqual(len(reloaded.records), 1)
            self.assertEqual(
                reloaded.records[0]["content"],
                "Xyfuss successfully executed a verified test suite.",
            )
            self.assertTrue(reloaded.records[0]["verified"])

    def test_solution_history_persists(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_path = Path(temp_dir) / "memory.json"

            memory = Memory(file_path=str(memory_path))

            record = memory.record_solution(
                problem="Execution tests timed out",
                solution="Allow an explicit test timeout.",
                source="unit_test",
                context={"timeout": 300},
                verified=True,
            )

            self.assertEqual(record["type"], "solution")
            self.assertTrue(record["verified"])

            reloaded = Memory(file_path=str(memory_path))

            solutions = reloaded.find_by_type("solution")

            self.assertEqual(len(solutions), 1)
            self.assertEqual(
                solutions[0]["context"]["problem"],
                "Execution tests timed out",
            )
            self.assertEqual(
                solutions[0]["context"]["timeout"],
                300,
            )

    def test_memory_status_reports_valid_persistent_store(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_path = Path(temp_dir) / "memory.json"

            memory = Memory(file_path=str(memory_path))

            memory.record_experience(
                experience="Persistent memory validation test.",
                source="unit_test",
                verified=True,
            )

            status = memory.status()

            self.assertTrue(status["valid"])
            self.assertTrue(status["loaded"])
            self.assertEqual(status["record_count"], 1)
            self.assertEqual(status["verified_records"], 1)
            self.assertEqual(status["record_types"]["experience"], 1)


if __name__ == "__main__":
    unittest.main()
