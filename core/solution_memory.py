"""
=========================================================
XYFUSS SOLUTION MEMORY
=========================================================

Purpose
-------
Store verified problem-solving experience and retrieve
similar solutions when a new problem appears.

Design principle
----------------
Xyfuss learns from verified results, not guesses.

This module builds on the existing Memory system without
replacing it.
"""

import re
from datetime import datetime

from core.memory import Memory


class SolutionMemory:
    """
    Persistent solution-learning layer for Xyfuss.

    Stores:
    - problem
    - cause
    - solution
    - verification
    - lesson
    - reusable knowledge

    It can search previous solutions for similar problems.
    """

    def __init__(
        self,
        memory=None,
        memory_path="data/memory.json",
    ):
        self.memory = memory or Memory(
            file_path=memory_path
        )

        self.last_match = None
        self.last_record = None

    # =================================================
    # NORMALIZATION
    # =================================================

    def _normalize(self, text):
        """
        Normalize text so similar problems can be compared.
        """

        text = str(text or "").lower()

        text = re.sub(
            r"[^a-z0-9_ ]+",
            " ",
            text,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    def _tokens(self, text):
        """
        Extract useful comparison tokens.
        """

        stop_words = {
            "the",
            "a",
            "an",
            "and",
            "or",
            "is",
            "are",
            "was",
            "were",
            "to",
            "of",
            "in",
            "on",
            "for",
            "with",
            "because",
            "this",
            "that",
            "it",
        }

        normalized = self._normalize(text)

        return {
            token
            for token in normalized.split()
            if len(token) > 2
            and token not in stop_words
        }

    # =================================================
    # SIMILARITY
    # =================================================

    def similarity(self, problem_a, problem_b):
        """
        Calculate simple token similarity.

        Returns a value between 0.0 and 1.0.
        """

        tokens_a = self._tokens(problem_a)
        tokens_b = self._tokens(problem_b)

        if not tokens_a or not tokens_b:
            return 0.0

        intersection = tokens_a.intersection(
            tokens_b
        )

        union = tokens_a.union(
            tokens_b
        )

        return len(intersection) / len(union)

    # =================================================
    # SAVE SOLUTION
    # =================================================

    def remember_solution(
        self,
        problem,
        cause,
        solution,
        lesson=None,
        verification=None,
        verified=False,
        confidence="medium",
        source="xyfuss",
        context=None,
    ):
        """
        Store a problem-solving experience.

        A solution should only become trusted knowledge after
        verification.
        """

        context_data = (
            dict(context)
            if isinstance(
                context,
                dict,
            )
            else {}
        )

        context_data.update(
            {
                "cause": cause,
                "verification": verification,
                "lesson": lesson,
                "verified_at": (
                    datetime.now().isoformat()
                    if verified
                    else None
                ),
            }
        )

        record = self.memory.record_solution(
            problem=problem,
            solution=solution,
            source=source,
            context=context_data,
            confidence=confidence,
            verified=verified,
        )

        if lesson:
            self.memory.record_lesson(
                lesson=lesson,
                source=source,
                context={
                    "problem": problem,
                    "cause": cause,
                    "solution_record_id": record["id"],
                },
                confidence=confidence,
                verified=verified,
            )

        self.last_record = record

        return record

    # =================================================
    # FIND SIMILAR PROBLEMS
    # =================================================

    def find_similar(
        self,
        problem,
        minimum_similarity=0.25,
        verified_only=False,
    ):
        """
        Search stored solution history for similar problems.
        """

        matches = []

        records = self.memory.find_by_type(
            "solution"
        )

        if verified_only:
            records = [
                record
                for record in records
                if record.get(
                    "verified",
                    False,
                )
            ]

        for record in records:

            context = record.get(
                "context",
                {},
            )

            previous_problem = context.get(
                "problem",
                "",
            )

            score = self.similarity(
                problem,
                previous_problem,
            )

            if score >= minimum_similarity:

                matches.append(
                    {
                        "score": round(
                            score,
                            4,
                        ),
                        "record": record,
                        "problem": previous_problem,
                        "solution": record.get(
                            "content"
                        ),
                        "cause": context.get(
                            "cause"
                        ),
                        "lesson": context.get(
                            "lesson"
                        ),
                        "verification": context.get(
                            "verification"
                        ),
                        "verified": record.get(
                            "verified",
                            False,
                        ),
                    }
                )

        matches.sort(
            key=lambda item: (
                item["score"],
                item["verified"],
            ),
            reverse=True,
        )

        self.last_match = (
            matches[0]
            if matches
            else None
        )

        return matches

    # =================================================
    # VERIFIED GLOBAL KNOWLEDGE BRIDGE
    # =================================================

    def find_verified_global_knowledge(
        self,
        problem,
        minimum_similarity=0.18,
    ):
        """
        Retrieve trusted global knowledge without converting it
        into solution records.

        Global knowledge remains type="knowledge" and retains
        its original provenance and global_knowledge_id.
        """
        matches = []

        records = self.memory.verified_records("knowledge")

        for record in records:
            context = record.get("context", {})

            global_knowledge_id = context.get(
                "global_knowledge_id"
            )

            if not global_knowledge_id:
                continue

            if record.get("confidence") != "high":
                continue

            if record.get("source") != "global_learning_pipeline":
                continue

            searchable_text = " ".join(
                [
                    str(context.get("topic", "")),
                    str(record.get("content", "")),
                    str(context.get("relevance", "")),
                    str(context.get("potential_capability", "")),
                ]
            )

            score = self.similarity(
                problem,
                searchable_text,
            )

            if score >= minimum_similarity:
                matches.append(
                    {
                        "score": round(score, 4),
                        "record": record,
                        "topic": context.get("topic"),
                        "knowledge": record.get("content"),
                        "verification": context.get(
                            "verification"
                        ),
                        "verified": True,
                        "confidence": record.get(
                            "confidence"
                        ),
                        "global_knowledge_id": (
                            global_knowledge_id
                        ),
                    }
                )

        matches.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        return matches

    # =================================================
    # LEARN FROM PREVIOUS SOLUTION
    # =================================================

    def recall_solution(
        self,
        problem,
        minimum_similarity=0.25,
    ):
        """
        Retrieve a previous solution or relevant verified global knowledge.

        Previous solutions retain priority. Global knowledge is returned
        separately and is never represented as a previous solution.
        """
        matches = self.find_similar(
            problem,
            minimum_similarity=minimum_similarity,
            verified_only=False,
        )

        if matches:
            verified_matches = [
                item for item in matches if item["verified"]
            ]
            best = verified_matches[0] if verified_matches else matches[0]

            return {
                "found": True,
                "problem": problem,
                "match": best,
                "match_type": "previous_solution",
                "verified_match": bool(verified_matches),
                "recommendation": (
                    "A previous solution may be reusable. "
                    "Verify it against the current system "
                    "before applying it."
                ),
            }

        knowledge_matches = self.find_verified_global_knowledge(problem)

        if knowledge_matches:
            best = knowledge_matches[0]
            return {
                "found": True,
                "problem": problem,
                "match": best,
                "match_type": "verified_global_knowledge",
                "verified_match": True,
                "recommendation": (
                    "Relevant verified global knowledge was found. "
                    "It is not a previous solution. Review its provenance "
                    "and verify its applicability before using it."
                ),
            }

        return {
            "found": False,
            "problem": problem,
            "match": None,
            "match_type": None,
            "verified_match": False,
            "recommendation": (
                "No sufficiently similar verified solution or "
                "verified global knowledge was found."
            ),
        }

    # =================================================
    # TEACHING
    # =================================================

    def teach(
        self,
        problem,
        minimum_similarity=0.25,
    ):
        """
        Turn remembered experience into a teaching result.
        """

        result = self.recall_solution(
            problem,
            minimum_similarity=minimum_similarity,
        )

        if not result["found"]:
            return {
                "taught": False,
                "problem": problem,
                "lesson": (
                    "Xyfuss has no sufficiently similar "
                    "solution in memory yet."
                ),
                "source": None,
            }

        if result.get("match_type") == "verified_global_knowledge":
            match = result["match"]
            record = match["record"]
            return {
                "taught": True,
                "problem": problem,
                "match_type": "verified_global_knowledge",
                "lesson": match["knowledge"],
                "source": record.get("source"),
                "source_record": record.get("id"),
                "global_knowledge_id": match["global_knowledge_id"],
                "verification": match.get("verification"),
                "verified": True,
                "confidence": match.get("confidence"),
                "similarity": match["score"],
                "recommendation": result["recommendation"],
            }

        match = result["match"]

        return {
            "taught": True,
            "problem": problem,
            "previous_problem": match["problem"],
            "cause": match["cause"],
            "solution": match["solution"],
            "lesson": match["lesson"],
            "verification": match["verification"],
            "verified": match["verified"],
            "similarity": match["score"],
            "source_record": match["record"]["id"],
        }

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        solution_records = self.memory.find_by_type(
            "solution"
        )

        verified_solutions = [
            record
            for record in solution_records
            if record.get(
                "verified",
                False,
            )
        ]

        return {
            "memory_state": self.memory.status(),
            "solution_records": len(
                solution_records
            ),
            "verified_solutions": len(
                verified_solutions
            ),
            "last_record": (
                self.last_record["id"]
                if self.last_record
                else None
            ),
            "last_match": (
                self.last_match["record"]["id"]
                if self.last_match
                else None
            ),
        }
