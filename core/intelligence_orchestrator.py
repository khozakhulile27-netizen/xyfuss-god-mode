from core.problem_intelligence import ProblemIntelligence
from core.repository_intelligence import RepositoryIntelligence
from core.solution_memory import SolutionMemory
from core.problem_solver import ProblemSolver
from core.execution_engine import ExecutionEngine
from core.repair_engine import RepairEngine


class IntelligenceOrchestrator:
    """
    Coordinates the existing Xyfuss intelligence components.

    The orchestrator does not replace the individual engines.
    It connects them into one controlled workflow.
    """

    def __init__(
        self,
        project_path=".",
        memory_path="data/memory.json",
    ):
        self.project_path = project_path
        self.memory_path = memory_path

        self.problem_intelligence = ProblemIntelligence()

        self.repository_intelligence = RepositoryIntelligence()

        self.solution_memory = SolutionMemory(
            memory_path=memory_path
        )

        self.problem_solver = ProblemSolver(
            memory_path=memory_path,
        )

        self.execution_engine = ExecutionEngine(
            project_path=project_path
        )

        self.repair_engine = RepairEngine(
            project_path=project_path
        )

        self.last_problem = None
        self.last_analysis = None

    def investigate(self, problem):
        """
        Investigate a problem using the existing intelligence layers.

        This stage observes and analyzes only.
        It does not modify project files.
        """

        problem = str(problem).strip()

        if not problem:
            raise ValueError("Problem description is required.")

        problem_result = self.problem_intelligence.investigate(
            problem
        )

        repository_result = self.repository_intelligence.analyze(
            self.project_path
        )

        memory_result = self.solution_memory.teach(
            problem
        )

        self.last_problem = problem

        self.last_analysis = {
            "problem": problem,
            "problem_intelligence": problem_result,
            "repository_intelligence": repository_result,
            "solution_memory": memory_result,
        }

        return self.last_analysis

    def verify_python_file(self, relative_path):
        """
        Safely verify that a Python file compiles.

        This is an evidence-gathering operation only.
        It does not modify the target file.
        """

        result = self.execution_engine.compile_python(
            relative_path
        )

        return {
            "target": relative_path,
            "success": result["success"],
            "return_code": result["return_code"],
            "timed_out": result["timed_out"],
            "stdout": result["stdout"],
            "stderr": result["stderr"],
            "evidence": self.execution_engine.evidence(),
        }

    def learn_verified_solution(
        self,
        problem,
        cause,
        solution,
        lesson,
        verification,
    ):
        """
        Teach Xyfuss from a verified solution.

        Memory is written only when verification explicitly
        reports success.
        """

        if not isinstance(verification, dict):
            raise TypeError(
                "Verification must be a dictionary."
            )

        if not verification.get("success", False):
            return {
                "learned": False,
                "reason": "Verification did not succeed.",
            }

        record = self.solution_memory.remember_solution(
            problem=problem,
            cause=cause,
            solution=solution,
            lesson=lesson,
            verification=verification,
            verified=True,
            confidence="high",
        )

        return {
            "learned": True,
            "record": record,
        }

    def status(self):
        return {
            "project_path": self.project_path,
            "memory_path": self.memory_path,
            "components": {
                "problem_intelligence": self.problem_intelligence.status(),
                "repository_intelligence": (
                    self.repository_intelligence.status()
                ),
                "solution_memory": self.solution_memory.status(),
                "problem_solver": self.problem_solver.status(),
                "execution_engine": self.execution_engine.status(),
                "repair_engine": self.repair_engine.status(),
            },
            "last_problem": self.last_problem,
            "has_analysis": self.last_analysis is not None,
        }
