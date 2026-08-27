import json
import tempfile
import unittest
from pathlib import Path

from core.learning_retriever import LearningRetriever


class TestLearningRetriever(unittest.TestCase):

    def _write_records(self, directory):
        path = Path(directory) / "repair_learning.jsonl"

        records = [
            {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_learning_record",
                "learning": {
                    "status": "recorded",
                    "recorded": True,
                    "verified": True,
                    "successful": True,
                },
                "outcome": {
                    "problem": {
                        "problem": {
                            "description": "Payment webhook does not mark order as paid.",
                            "category": "business",
                        }
                    }
                },
            },
            {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_learning_record",
                "learning": {
                    "status": "blocked",
                    "recorded": False,
                    "verified": False,
                    "successful": False,
                },
                "outcome": {
                    "problem": {
                        "problem": {
                            "description": "Blocked repair example.",
                            "category": "error",
                        }
                    }
                },
            },
            {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_learning_record",
                "learning": {
                    "status": "recorded",
                    "recorded": True,
                    "verified": True,
                    "successful": True,
                },
                "outcome": {
                    "problem": {
                        "problem": {
                            "description": "Payment transaction webhook verification failed.",
                            "category": "business",
                        }
                    }
                },
            },
        ]

        with path.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record) + "\n")

        return path

    def test_retrieves_successful_learning(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            self._write_records(temp_dir)

            retriever = LearningRetriever(temp_dir)

            results = retriever.retrieve("payment webhook")

            self.assertGreaterEqual(len(results), 1)

            for result in results:
                self.assertTrue(result["learning"]["recorded"])
                self.assertTrue(result["learning"]["verified"])
                self.assertTrue(result["learning"]["successful"])

    def test_blocked_learning_is_never_retrieved(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            self._write_records(temp_dir)

            retriever = LearningRetriever(temp_dir)

            results = retriever.retrieve("blocked repair")

            self.assertEqual(results, [])

    def test_relevant_learning_is_ranked_first(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            self._write_records(temp_dir)

            retriever = LearningRetriever(temp_dir)

            results = retriever.retrieve("payment webhook")

            self.assertGreaterEqual(len(results), 2)

            first_description = (
                results[0]["outcome"]["problem"]["problem"]["description"]
            )

            self.assertIn("Payment webhook", first_description)

    def test_empty_query_returns_no_results(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            self._write_records(temp_dir)

            retriever = LearningRetriever(temp_dir)

            self.assertEqual(retriever.retrieve(""), [])

    def test_missing_learning_file_is_safe(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            retriever = LearningRetriever(temp_dir)

            self.assertEqual(
                retriever.retrieve("payment"),
                [],
            )


if __name__ == "__main__":
    unittest.main()
