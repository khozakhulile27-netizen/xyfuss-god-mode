from pathlib import Path

from core.intelligence_orchestrator import IntelligenceOrchestrator
from core.coding_training_data import CodingTrainingDataset


class CodingWorkExecutor:
    """
    Controlled executor for approved coding work.

    This first version operates only on repositories already prepared
    inside the configured runtime workspace.

    It delegates repository understanding, problem solving, repair
    preparation, controlled modification, and verification to the
    existing Xyfuss intelligence components.
    """

    VERSION = "1.0"

    def __init__(
        self,
        workspace_path="data/runtime_workspace",
        memory_path="data/memory.json",
        approval_service=None,
        training_dataset_path=None,
    ):
        self.workspace_path = Path(workspace_path).resolve()
        self.memory_path = memory_path
        self.approval_service = approval_service
        self.training_dataset = CodingTrainingDataset(training_dataset_path)
        self.last_execution = None

    def _resolve_workspace(self, project_path):
        if not project_path:
            raise ValueError("Coding project path is required.")

        resolved = Path(project_path).resolve()

        try:
            resolved.relative_to(self.workspace_path)
        except ValueError as error:
            raise ValueError(
                "Coding project must remain inside the runtime workspace."
            ) from error

        if not resolved.exists():
            raise ValueError("Coding project does not exist.")

        if not resolved.is_dir():
            raise ValueError("Coding project must be a directory.")

        return resolved

    @staticmethod
    def _validate_project_relative_path(project, value, label, expected_type=None):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(label + " must be a non-empty relative path.")
        requested = Path(value)
        if requested.is_absolute() or ".." in requested.parts:
            raise ValueError(label + " must remain inside the selected project.")
        unresolved = project / requested
        cursor = unresolved
        while cursor != project:
            if cursor.is_symlink():
                raise ValueError(label + " cannot contain symbolic links.")
            cursor = cursor.parent
        resolved = unresolved.resolve()
        try:
            relative = resolved.relative_to(project)
        except ValueError as error:
            raise ValueError(label + " must remain inside the selected project.") from error
        if not resolved.exists():
            raise ValueError(label + " does not exist inside the selected project.")
        if expected_type == "file" and not resolved.is_file():
            raise ValueError(label + " must be a regular file.")
        if expected_type == "directory" and not resolved.is_dir():
            raise ValueError(label + " must be a directory.")
        if expected_type == "file_or_directory" and not (
            resolved.is_file() or resolved.is_dir()
        ):
            raise ValueError(label + " must be a file or directory.")
        return relative.as_posix()

    def run(
        self,
        problem,
        project_path,
        target_file=None,
        old_text=None,
        new_text=None,
        approval=None,
        test_path="tests",
    ):
        """
        Execute one controlled coding task.

        Analysis and planning are performed through the existing
        IntelligenceOrchestrator. Repository modification requires
        an explicit approved repair record.
        """
        if not str(problem).strip():
            raise ValueError("Coding problem is required.")

        project = self._resolve_workspace(project_path)

        # Validate every supplied filesystem target before invoking the
        # reasoning engine. Invalid paths must fail closed even when planning
        # would otherwise return BLOCKED or require approval.
        validated_target_file = None
        validated_test_path = None
        if target_file is not None:
            validated_target_file = self._validate_project_relative_path(
                project, target_file, "Target file", expected_type="file"
            )
            validated_test_path = self._validate_project_relative_path(
                project, test_path, "Test path", expected_type="file_or_directory"
            )

        orchestrator = IntelligenceOrchestrator(
            project_path=str(project),
            memory_path=self.memory_path,
        )

        plan = orchestrator.solve(str(problem))

        solver_result = plan.get("problem_solver_result", {})
        if solver_result.get("status") != "SUCCESS":
            result = {
                "status": "BLOCKED",
                "execution": False,
                "reason": "Problem could not be resolved into a verified repair plan.",
                "project_path": str(project),
                "problem_solver": plan,
            }
            self.last_execution = result
            return result

        approval_id = (
            approval.get("approval_id")
            if isinstance(approval, dict)
            else None
        )
        action = (
            approval.get("action")
            if isinstance(approval, dict)
            else None
        )
        opportunity_id = (
            approval.get("opportunity_id")
            if isinstance(approval, dict)
            else None
        )
        if self.approval_service is None or not approval_id or not action:
            result = {
                "status": "APPROVAL_REQUIRED",
                "execution": False,
                "reason": "A shared ApprovalService record is required; boolean approval flags are not accepted.",
                "project_path": str(project),
                "problem_solver": plan,
            }
            self.last_execution = result
            return result

        if target_file is None or old_text is None or new_text is None:
            raise ValueError(
                "Approved coding execution requires target_file, "
                "old_text, and new_text."
            )

        target_file = validated_target_file
        test_path = validated_test_path

        approval_record = self.approval_service.get(approval_id)
        expected_scope = str(project) + ":" + str(target_file)
        if (
            not isinstance(approval_record, dict)
            or approval_record.get("scope") != expected_scope
        ):
            result = {
                "status": "APPROVAL_REQUIRED",
                "execution": False,
                "reason": "Approval scope does not match the exact coding target.",
                "project_path": str(project),
                "problem_solver": plan,
            }
            self.last_execution = result
            return result

        approval_check = self.approval_service.validate(
            approval_id=approval_id,
            action=action,
            opportunity_id=opportunity_id or "",
        )
        if not approval_check.get("valid"):
            result = {
                "status": "APPROVAL_REQUIRED",
                "execution": False,
                "reason": approval_check.get("reason", "Approval validation failed."),
                "project_path": str(project),
                "problem_solver": plan,
            }
            self.last_execution = result
            return result

        consumed = self.approval_service.consume(
            approval_id=approval_id,
            action=action,
            opportunity_id=opportunity_id or "",
        )
        if not consumed.get("consumed"):
            result = {
                "status": "APPROVAL_REQUIRED",
                "execution": False,
                "reason": consumed.get("reason", "Approval could not be consumed."),
                "project_path": str(project),
                "problem_solver": plan,
            }
            self.last_execution = result
            return result

        solver_approval = orchestrator.problem_solver.approve_repair(
            repair_plan=solver_result.get("repair_plan"),
            approved=True,
        )
        if solver_approval.get("approval", {}).get("status") != "approved":
            result = {
                "status": "BLOCKED",
                "execution": False,
                "reason": "The internal repair approval gate rejected the plan.",
                "project_path": str(project),
                "problem_solver": plan,
            }
            self.last_execution = result
            return result

        repair = orchestrator.execute_controlled_repair(
            approval=solver_approval,
            target_file=target_file,
            old_text=old_text,
            new_text=new_text,
            project_path=str(project),
        )

        if not repair.get("success", False):
            result = {
                "status": "FAILED",
                "execution": False,
                "project_path": str(project),
                "repair": repair,
            }
            self.last_execution = result
            return result

        verification = orchestrator.verify_python_file(target_file)

        if not verification.get("success", False):
            repair_verification = orchestrator.verify_repair({
                "success": False,
                "reason": "Python compilation verification failed.",
                "evidence": verification,
            })
            result = {
                "status": "COMPLETED_WITH_VERIFICATION_FAILURE",
                "execution": True,
                "project_path": str(project),
                "repair": repair,
                "verification": verification,
                "repair_verification": repair_verification,
                "test_path": test_path,
                "tests": None,
                "evidence_evaluation": None,
                "learning": None,
            }
            self.last_execution = result
            return result

        tests = orchestrator.run_project_tests(test_path=test_path)

        evidence_evaluation = orchestrator.evaluate_evidence(
            problem=str(problem),
            evidence=tests,
            check_type="project_test_execution",
        )

        verification_record = {
            "success": bool(tests.get("success", False)),
            "problem_resolved": bool(
                evidence_evaluation.get("problem_resolved", False)
            ),
            "learnable": bool(evidence_evaluation.get("learnable", False)),
            "evidence": tests,
            "evaluation": evidence_evaluation,
        }
        repair_verification = orchestrator.verify_repair({
            "success": bool(
                verification_record["success"]
                and verification_record["problem_resolved"]
            ),
            "evidence": verification_record,
        })

        learning = orchestrator.learn_verified_solution(
            problem=str(problem),
            cause=evidence_evaluation.get(
                "cause",
                "Cause established through verified project-test evidence.",
            ),
            solution=evidence_evaluation.get(
                "solution",
                "Controlled coding repair verified through project-test evidence.",
            ),
            lesson=evidence_evaluation.get(
                "lesson",
                "A controlled coding repair was evaluated using project-test evidence.",
            ),
            verification=verification_record,
        )

        training_example = {"recorded": False, "reason": "verification_not_eligible"}
        if (
            verification_record["success"]
            and verification_record["problem_resolved"]
            and verification_record["learnable"]
            and isinstance(learning, dict)
            and learning.get("learned") is True
        ):
            training_example = self.training_dataset.record_verified_patch(
                problem=str(problem),
                target_file=target_file,
                old_text=old_text,
                new_text=new_text,
                verification=verification_record,
                evidence_summary=(
                    "Compilation passed; project tests passed; evidence evaluator "
                    "classified the resolved problem as learnable."
                ),
            )

        if verification_record["success"] and verification_record["problem_resolved"]:
            status = "COMPLETED_VERIFIED"
        elif verification_record["success"]:
            status = "COMPLETED_WITH_UNVERIFIED_EVIDENCE"
        else:
            status = "COMPLETED_WITH_TEST_FAILURE"

        result = {
            "status": status,
            "execution": True,
            "project_path": str(project),
            "repair": repair,
            "verification": verification,
            "tests": tests,
            "evidence_evaluation": evidence_evaluation,
            "verification_record": verification_record,
            "repair_verification": repair_verification,
            "learning": learning,
            "training_example": training_example,
            "test_path": test_path,
        }

        self.last_execution = result
        return result

    def status(self):
        return {
            "version": self.VERSION,
            "workspace_path": str(self.workspace_path),
            "coding_training_examples": self.training_dataset.count(),
            "training_dataset_path": str(self.training_dataset.file_path),
            "last_execution": self.last_execution,
        }
