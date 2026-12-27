from pathlib import Path
from core.problem_intelligence import ProblemIntelligence
from core.repository_intelligence import RepositoryIntelligence
from core.solution_memory import SolutionMemory
from core.problem_solver import ProblemSolver
from core.execution_engine import ExecutionEngine
from core.repair_engine import RepairEngine
from core.evidence_evaluator import EvidenceEvaluator
from core.evidence_engine import EvidenceEngine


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
        evidence_path="data/evidence.json",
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

        self.evidence_evaluator = EvidenceEvaluator()
        self.evidence_engine = EvidenceEngine(file_path=evidence_path)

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

    def solve(self, problem):
        """
        Create a unified problem-solving result.

        Existing ProblemSolver remains responsible for planning.
        The orchestrator combines that plan with investigation
        and persistent solution memory.

        No files are modified by this method.
        """

        problem = str(problem).strip()

        if not problem:
            raise ValueError(
                "Problem description is required."
            )

        plan = self.problem_solver.solve(
            problem,
            project_path=self.project_path,
        )

        investigation = self.investigate(
            problem
        )

        return {
            "problem": problem,
            "plan": plan.get(
                "plan",
                {}
            ),
            "problem_solver_result": plan,
            "investigation": investigation,
            "determination": plan.get(
                "determination"
            ),
            "repair_plan": plan.get(
                "repair_plan"
            ),
            "memory_recall": investigation[
                "solution_memory"
            ],
            "execution": {
                "status": "NOT_EXECUTED",
                "files_modified": [],
            },
        }

    def solve_with_runtime_verification(
        self,
        problem,
        test_path="tests",
        timeout=300,
    ):
        """
        Solve a problem using explicit runtime test evidence.

        This connects the existing test execution, evidence evaluation,
        and ProblemSolver verification stages without replacing any
        existing component or changing the normal solve() behavior.
        """
        problem = str(problem).strip()

        if not problem:
            raise ValueError("Problem description is required.")

        runtime_result = self.run_project_tests(
            test_path=test_path,
            timeout=timeout,
        )

        evaluation = self.evaluate_evidence(
            problem=problem,
            evidence=runtime_result,
            check_type="project_test_execution",
        )

        runtime_verification = {
            "verified": evaluation.get("problem_resolved", False),
            "evidence": runtime_result,
            "evaluation": evaluation,
        }

        result = self.problem_solver.solve(
            problem,
            project_path=self.project_path,
            runtime_verification=runtime_verification,
        )

        return {
            "problem": problem,
            "runtime_evidence": runtime_result,
            "evidence_evaluation": evaluation,
            "runtime_verification": runtime_verification,
            "problem_solver_result": result,
            "status": result.get("status", "BLOCKED"),
        }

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

    def execute_safe_check(
        self,
        check_type,
        target,
    ):
        """
        Execute an explicitly supported safe diagnostic.

        Currently supported:
        - python_compile

        No repair or file modification is performed.
        """

        check_type = str(
            check_type
        ).strip().lower()

        if check_type == "python_compile":
            return self.verify_python_file(
                target
            )

        if check_type == "python_import":
            return self.execution_engine.python_import(
                target
            )

        raise ValueError(
            "Unsupported safe check: "
            + check_type
        )

    def run_project_tests(
        self,
        test_path="tests",
        timeout=300,
    ):
        """
        Run the project's test suite through the Execution Engine.

        This is an evidence-gathering operation only.
        It does not modify project files.
        """

        result = self.execution_engine.run_tests(
            test_path=test_path,
            timeout=timeout,
        )

        return {
            "operation": "project_test_execution",
            "test_path": test_path,
            "timeout": timeout,
            "success": result["success"],
            "return_code": result["return_code"],
            "timed_out": result["timed_out"],
            "stdout": result["stdout"],
            "stderr": result["stderr"],
            "evidence": self.execution_engine.evidence(),
        }

    def evaluate_evidence(
        self,
        problem,
        evidence,
        check_type,
    ):
        """
        Evaluate evidence and persist the evaluation result.

        Evaluation remains the authority for deciding whether
        the evidence proves resolution. The EvidenceEngine only
        records that decision and does not override it.
        """

        evaluation = self.evidence_evaluator.evaluate_problem(
            problem=problem,
            evidence=evidence,
            check_type=check_type,
        )

        verification = (
            "verified"
            if evaluation.get("problem_resolved", False)
            else "unverified"
        )

        classification = (
            "result"
            if evaluation.get("problem_resolved", False)
            else "observation"
        )

        self.evidence_engine.create_record(
            source="evidence_evaluator",
            observation=evaluation.get(
                "conclusion",
                "Evidence evaluation completed."
            ),
            classification=classification,
            confidence=evaluation.get(
                "confidence",
                "LOW"
            ),
            supporting_evidence=evidence,
            verification=verification,
            related_decision={
                "problem": str(problem),
                "check_type": str(check_type),
            },
            outcome={
                "problem_resolved": evaluation.get(
                    "problem_resolved",
                    False
                ),
                "learnable": evaluation.get(
                    "learnable",
                    False
                ),
            },
        )

        return evaluation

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

        if not verification.get("problem_resolved", False):
            return {
                "learned": False,
                "reason": (
                    "Evidence does not prove that the stated "
                    "problem was resolved."
                ),
            }

        if not verification.get("learnable", False):
            return {
                "learned": False,
                "reason": (
                    "Evidence was not classified as learnable."
                ),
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

    def prepare_repair(
        self,
        problem,
        target_file,
        proposed_change,
        reason="",
    ):
        """
        Prepare a controlled repair proposal.

        This does not modify files and does not approve execution.
        """

        return self.repair_engine.prepare(
            problem=problem,
            target_file=target_file,
            proposed_change=proposed_change,
            reason=reason,
        )

    def approve_repair(self):
        """
        Explicitly approve the current repair proposal.

        Approval does not execute the repair.
        """

        return self.repair_engine.approve()

    def record_repair_execution(
        self,
        execution_result,
    ):
        """
        Record execution performed by the Execution Engine.

        The RepairEngine enforces that approval occurred first.
        """

        return self.repair_engine.mark_executed(
            execution_result
        )

    def verify_repair(
        self,
        verification_result,
    ):
        """
        Record independent verification of the repair.

        Verification does not automatically teach memory.
        """

        return self.repair_engine.verify(
            verification_result
        )

    def execute_controlled_repair(
        self,
        approval=None,
        target_file=None,
        old_text=None,
        new_text=None,
        project_path=None,
    ):
        """
        Execute one explicitly approved controlled repair.

        The existing ProblemSolver performs the controlled file change.
        The existing RepairEngine records the execution result.

        No arbitrary command execution is introduced here.
        """

        effective_project_path = (
            self.project_path
            if project_path is None
            else project_path
        )

        approval_data = (
            approval.get("approval", {})
            if isinstance(approval, dict)
            else {}
        )
        if approval_data.get("status") != "approved" or approval_data.get("approved") is not True:
            return {
                "success": False,
                "reason": "Explicit approved repair record is required.",
                "problem_solver": None,
                "repair_engine": self.repair_engine.status(),
            }

        project_root = Path(effective_project_path).resolve()
        resolved_target = (project_root / target_file).resolve()
        try:
            resolved_target.relative_to(project_root)
        except ValueError as error:
            raise ValueError(
                "Controlled repair target must remain inside the project."
            ) from error

        self.prepare_repair(
            problem=str(
                approval.get("repair_plan", {})
                .get("problem", {})
                .get("problem", {})
                .get("description", "Approved controlled change")
            ),
            target_file=str(resolved_target),
            proposed_change=new_text,
            reason="Approved exact-text repository change.",
        )
        self.repair_engine.approve()

        result = self.problem_solver.execute_controlled_change(
            approval=approval,
            target_file=str(resolved_target),
            old_text=old_text,
            new_text=new_text,
            project_path=str(project_root),
        )

        execution_data = result.get("execution", {})
        normalized_result = {
            "success": bool(execution_data.get("executed", False)),
            "operation": result.get(
                "operation",
                "controlled_change_execution",
            ),
            "target": result.get("target", target_file),
            "backup": result.get("backup"),
            "problem_solver_result": result,
        }

        repair_record = self.record_repair_execution(normalized_result)
        return {
            "problem_solver": result,
            "repair_engine": repair_record,
            "success": normalized_result["success"],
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
