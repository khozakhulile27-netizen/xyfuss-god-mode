"""
=========================================================
XYFUSS LEARNING RETRIEVER
=========================================================

Retrieve previously verified learning outcomes.

Safety:
- Read-only with respect to repository source.
- Only successful learning records are eligible.
- Empty queries return no results.
- Relevant records are ranked before weaker matches.
"""

import json
from pathlib import Path


class LearningRetriever:
    """Retrieve and rank verified learning records."""

    def __init__(self, memory_path):
        if not memory_path:
            raise ValueError("memory_path is required.")

        self.memory_path = Path(memory_path)

    def _learning_file(self):
        return self.memory_path / "repair_learning.jsonl"

    @staticmethod
    def _is_valid_learning(record):
        if not isinstance(record, dict):
            return False

        learning = record.get("learning")

        if not isinstance(learning, dict):
            return False

        return (
            learning.get("status") == "recorded"
            and learning.get("recorded") is True
            and learning.get("verified") is True
            and learning.get("successful") is True
        )

    @staticmethod
    def _search_text(record):
        try:
            return json.dumps(
                record,
                ensure_ascii=False,
                sort_keys=True,
            ).lower()
        except (TypeError, ValueError):
            return ""

    @staticmethod
    def _score(record, query):
        """
        Rank a learning record by relevance.

        Stronger matches receive higher scores:
        - exact phrase
        - individual query terms
        - repeated term occurrences
        """
        query = str(query).strip().lower()

        if not query:
            return 0

        text = LearningRetriever._search_text(record)

        if not text:
            return 0

        score = 0

        if query in text:
            score += 100

        terms = [
            term
            for term in query.split()
            if term
        ]

        # Multi-term queries require every term to be present.
        # This prevents unrelated records from matching on only a
        # generic word such as "repair".
        if len(terms) > 1:
            if any(term not in text for term in terms):
                return 0

        for term in terms:
            occurrences = text.count(term)
            score += occurrences * 10

        return score

    def retrieve(self, query="", limit=None):
        """
        Retrieve successful learning records ranked by relevance.

        Empty queries intentionally return no results.
        """
        query = str(query).strip()

        if not query:
            return []

        learning_file = self._learning_file()

        if not learning_file.exists():
            return []

        if not learning_file.is_file():
            return []

        matches = []

        with learning_file.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle):
                line = line.strip()

                if not line:
                    continue

                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if not self._is_valid_learning(record):
                    continue

                score = self._score(record, query)

                if score <= 0:
                    continue

                matches.append(
                    {
                        "score": score,
                        "line_number": line_number,
                        "record": record,
                    }
                )

        # Highest relevance first.
        # For equal scores, newer records are preferred.
        matches.sort(
            key=lambda item: (
                item["score"],
                item["line_number"],
            ),
            reverse=True,
        )

        results = [
            item["record"]
            for item in matches
        ]

        if limit is not None:
            if limit < 1:
                return []

            results = results[:limit]

        return results

    def retrieve_latest(self, query="", limit=1):
        """Return the newest relevant learning records."""
        results = self.retrieve(query=query)

        if limit is None:
            return list(reversed(results))

        if limit < 1:
            return []

        return list(reversed(results))[:limit]

    def status(self):
        """Return learning-storage status."""
        learning_file = self._learning_file()

        return {
            "memory_path": str(self.memory_path),
            "learning_file": str(learning_file),
            "exists": learning_file.exists(),
            "readable": learning_file.is_file(),
        }
