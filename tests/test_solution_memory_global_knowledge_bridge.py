import tempfile
import unittest
from pathlib import Path

from core.memory import Memory
from core.solution_memory import SolutionMemory


class TestSolutionMemoryGlobalKnowledgeBridge(unittest.TestCase):
    def test_recall_uses_verified_global_knowledge_without_solution_records(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_path = Path(temp_dir) / "memory.json"
            memory = Memory(file_path=str(memory_path))

            memory.record_knowledge(
                knowledge=(
                    "Python data validation checks data quality "
                    "in CSV datasets."
                ),
                source="global_learning_pipeline",
                context={
                    "global_knowledge_id": "global-test-001",
                    "topic": "Python data quality validation",
                    "relevance": "Validate CSV dataset quality",
                    "potential_capability": "data_validation",
                    "verification": "VERIFIED",
                },
                confidence="high",
                verified=True,
            )

            solution_memory = SolutionMemory(memory=memory)
            problem = "How can Python validate data quality in CSV datasets?"

            result = solution_memory.recall_solution(problem)

            self.assertTrue(
                result["found"],
                "Recall should find relevant verified global knowledge.",
            )
            self.assertEqual(
                result.get("match_type"),
                "verified_global_knowledge",
            )
            self.assertTrue(result["match"]["verified"])
            self.assertEqual(
                result["match"]["global_knowledge_id"],
                "global-test-001",
            )
            self.assertEqual(
                result["match"]["record"]["source"],
                "global_learning_pipeline",
            )
            self.assertEqual(
                result["match"]["record"]["type"],
                "knowledge",
            )


    def test_teach_handles_global_knowledge_without_solution_fields(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = Memory(file_path=str(Path(temp_dir) / "memory.json"))
            memory.record_knowledge(
                knowledge="Python data validation checks dataset quality.",
                source="global_learning_pipeline",
                context={
                    "global_knowledge_id": "global-teach-001",
                    "topic": "Python data validation",
                    "relevance": "Dataset quality validation",
                    "potential_capability": "data_validation",
                    "verification": "VERIFIED",
                },
                confidence="high",
                verified=True,
            )

            result = SolutionMemory(memory=memory).teach(
                "How does Python data validation check dataset quality?"
            )

            self.assertTrue(result["taught"])
            self.assertEqual(
                result["match_type"],
                "verified_global_knowledge",
            )
            self.assertEqual(
                result["global_knowledge_id"],
                "global-teach-001",
            )
            self.assertEqual(
                result["source"],
                "global_learning_pipeline",
            )
            self.assertTrue(result["verified"])
            self.assertIn("dataset quality", result["lesson"].lower())

    def test_untrusted_global_knowledge_is_not_used_as_fallback(self):
        invalid_cases = [
            {
                "confidence": "high",
                "verified": False,
                "source": "global_learning_pipeline",
                "global_knowledge_id": "global-unverified",
            },
            {
                "confidence": "medium",
                "verified": True,
                "source": "global_learning_pipeline",
                "global_knowledge_id": "global-medium",
            },
            {
                "confidence": "high",
                "verified": True,
                "source": "other_source",
                "global_knowledge_id": "global-wrong-source",
            },
            {
                "confidence": "high",
                "verified": True,
                "source": "global_learning_pipeline",
                "global_knowledge_id": None,
            },
        ]

        for index, case in enumerate(invalid_cases):
            with self.subTest(case=case):
                with tempfile.TemporaryDirectory() as temp_dir:
                    memory = Memory(
                        file_path=str(Path(temp_dir) / f"memory-{index}.json")
                    )
                    context = {
                        "topic": "Python data validation",
                        "relevance": "Dataset quality validation",
                        "potential_capability": "data_validation",
                        "verification": "VERIFIED",
                    }
                    if case["global_knowledge_id"] is not None:
                        context["global_knowledge_id"] = case["global_knowledge_id"]

                    memory.record_knowledge(
                        knowledge=(
                            "Python data validation checks dataset quality."
                        ),
                        source=case["source"],
                        context=context,
                        confidence=case["confidence"],
                        verified=case["verified"],
                    )

                    result = SolutionMemory(memory=memory).recall_solution(
                        "How does Python data validation check dataset quality?"
                    )

                    self.assertFalse(result["found"])
                    self.assertIsNone(result["match"])
                    self.assertIsNone(result["match_type"])


if __name__ == "__main__":
    unittest.main()
