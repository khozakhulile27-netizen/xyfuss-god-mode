"""
=========================================================
XYFUSS PROBLEM SOLVER
=========================================================

Purpose
-------
Coordinate Xyfuss intelligence systems to investigate
problems, recall previous solutions, build an investigation
plan, and preserve verified results.

Design principle
----------------
Understand first.
Investigate second.
Use evidence.
Build only after understanding.
Verify before declaring success.
Learn from verified results.
"""

from core.problem_intelligence import ProblemIntelligence
from core.repository_intelligence import RepositoryIntelligence
from core.solution_memory import SolutionMemory


class ProblemSolver:

    def __init__(
        self,
        memory_path="data/memory.json",
    ):
        self.problem_intelligence = ProblemIntelligence()
        self.repository_intelligence = RepositoryIntelligence()
        self.solution_memory = SolutionMemory(
            memory_path=memory_path
        )

        self.last_result = None

    # =================================================
    # SOLVE
    # =================================================

    def solve(
        self,
        problem,
        project_path=".",
    ):
        """
        Investigate a problem and construct a
        verified-oriented solution plan.

        This first version does not modify project files.
        """

        problem = str(problem).strip()

        if not problem:
            raise ValueError(
                "Problem description is required."
            )

        # ---------------------------------------------
        # 1. UNDERSTAND PROBLEM
        # ---------------------------------------------

        problem_result = (
            self.problem_intelligence.investigate(
                problem,
                project_path=project_path
            )
        )

        # ---------------------------------------------
        # 2. UNDERSTAND REPOSITORY
        # ---------------------------------------------

        repository_result = (
            self.repository_intelligence.analyze(
                project_path
            )
        )

        # ---------------------------------------------
        # 3. SEARCH PREVIOUS SOLUTIONS
        # ---------------------------------------------

        memory_result = self.solution_memory.teach(
            problem
        )

        # ---------------------------------------------
        # 3B. SEARCH VERIFIED GLOBAL KNOWLEDGE
        # ---------------------------------------------

        global_knowledge_result = (
            self.solution_memory.find_verified_global_knowledge(
                problem
            )
        )

        # ---------------------------------------------
        # 4. BUILD INVESTIGATION PLAN
        # ---------------------------------------------

        plan = self._build_plan(
            problem_result,
            repository_result,
            memory_result,
            global_knowledge_result,
        )

        result = {
            "problem": problem,
            "problem_analysis": problem_result,
            "repository_analysis": repository_result,
            "memory_recall": memory_result,
            "global_knowledge_recall": global_knowledge_result,
            "plan": plan,
            "execution": {
                "status": "PLANNED",
                "files_modified": [],
                "tests_run": [],
                "verification": None,
            },
        }

        self.last_result = result

        return result

    # =================================================
    # PLAN
    # =================================================

    def _build_plan(
        self,
        problem_result,
        repository_result,
        memory_result,
        global_knowledge_result=None,
    ):
        steps = []

        if memory_result.get("taught"):
            steps.append(
                "Review the previously verified solution "
                "and determine whether it applies."
            )

        if global_knowledge_result:
            steps.append(
                "Review trusted global knowledge evidence "
                "and determine whether it applies to the current problem."
            )

        for item in problem_result.get(
            "investigation_priorities",
            [],
        ):
            steps.append(item)

        for item in repository_result.get(
            "investigation_priorities",
            [],
        ):
            steps.append(item)

        steps.extend(
            [
                "Collect direct evidence from the affected "
                "execution path.",
                "Identify the most likely root cause.",
                "Create the smallest appropriate solution.",
                "Run relevant tests.",
                "Verify the result.",
                "Record the verified solution and lesson "
                "in persistent memory.",
            ]
        )

        # Preserve order while removing duplicates.
        unique_steps = []

        for step in steps:
            if step not in unique_steps:
                unique_steps.append(step)

        return {
            "status": "READY",
            "uses_previous_memory": bool(
                memory_result.get("taught")
            ),
            "steps": unique_steps,
        }

    # =================================================
    # RECORD VERIFIED SOLUTION
    # =================================================

    def record_verified_solution(
        self,
        problem,
        cause,
        solution,
        lesson,
        verification,
        confidence="high",
    ):
        """
        Store a verified solution after successful
        external testing.
        """

        solution_record = (
            self.solution_memory.remember_solution(
                problem=problem,
                cause=cause,
                solution=solution,
                lesson=lesson,
                verification=verification,
                verified=True,
                confidence=confidence,
            )
        )

        return solution_record

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        return {
            "solved": self.last_result is not None,
            "problem": (
                self.last_result.get("problem")
                if self.last_result
                else None
            ),
            "execution_status": (
                self.last_result
                .get("execution", {})
                .get("status")
                if self.last_result
                else None
            ),
            "problem_intelligence": (
                self.problem_intelligence.status()
            ),
            "repository_intelligence": (
                self.repository_intelligence.status()
            ),
            "solution_memory": (
                self.solution_memory.status()
            ),
        }
