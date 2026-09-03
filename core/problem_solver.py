from pathlib import Path
"""
=========================================================
XYFUSS PROBLEM SOLVER
=========================================================

Purpose
-------
Receive and structure software problems before investigation.

This first layer provides:
- problem intake
- problem classification
- severity assessment
- affected component detection
- investigation planning

It does not modify repository files.
"""

import os
from datetime import datetime, timezone


class ProblemSolver:

    def __init__(self, memory_path=None):
        self.memory_path = memory_path
        self.last_problem = None
        self.last_investigation = None
        self.last_verification = None
        self.last_root_cause = None
        self.last_repair_plan = None
        self.last_approval = None
        self.last_execution = None
        self.last_controlled_change = None
        self.last_completion = None
        self.last_post_repair_verification = None
        self.last_learning_record = None

    def solve(
        self,
        problem,
        project_path=".",
        runtime_verification=None,
    ):
        """
        Create a structured problem-solving plan.

        This method does not modify repository files.
        It connects existing intake and investigation stages.
        """
        problem_record = self.intake(
            problem,
            project_path=project_path,
        )

        investigation = self.investigate(
            problem_record,
            project_path=project_path,
        )

        verification = self.verify_hypotheses(
            investigation,
            project_path=project_path,
            runtime_verification=runtime_verification,
        )

        determination = self.determine_root_cause(
            verification,
            project_path=project_path,
        )

        repair_plan = self.plan_repair(
            determination,
            project_path=project_path,
        )

        determination_status = determination.get(
            "determination", {}
        ).get("status", "undetermined")

        planning_status = repair_plan.get(
            "planning", {}
        ).get("status", "blocked")

        if (
            determination_status == "determined"
            and planning_status == "planned"
        ):
            solve_status = "SUCCESS"
        else:
            solve_status = "BLOCKED"

        return {
            "status": solve_status,
            "problem": problem_record,
            "investigation": investigation,
            "verification": verification,
            "determination": determination,
            "repair_plan": repair_plan,
            "plan": {
                "problem": problem_record["problem"]["description"],
                "category": problem_record["problem"]["category"],
                "severity": problem_record["problem"]["severity"],
                "affected_components": problem_record["problem"]["affected_components"],
                "next_step": repair_plan["planning"]["next_step"],
                "repository_changes_allowed": False,
            },
        }

    # =================================================
    # PROBLEM CLASSIFICATION
    # =================================================

    @staticmethod
    def _classify_problem(description):
        text = description.lower()

        if any(word in text for word in (
            "error",
            "exception",
            "traceback",
            "crash",
            "fails",
            "failure",
        )):
            return "error"

        if any(word in text for word in (
            "slow",
            "performance",
            "timeout",
            "latency",
        )):
            return "performance"

        if any(word in text for word in (
            "payment",
            "revenue",
            "order",
            "transaction",
        )):
            return "business"

        if any(word in text for word in (
            "security",
            "permission",
            "unauthorized",
            "authentication",
        )):
            return "security"

        if any(word in text for word in (
            "test",
            "testing",
            "unittest",
        )):
            return "testing"

        return "general"

    # =================================================
    # SEVERITY
    # =================================================

    @staticmethod
    def _assess_severity(description):
        text = description.lower()

        if any(word in text for word in (
            "data loss",
            "security breach",
            "unauthorized access",
            "money lost",
            "payment lost",
            "production down",
        )):
            return "critical"

        if any(word in text for word in (
            "crash",
            "cannot start",
            "all users",
            "completely broken",
            "payment failure",
        )):
            return "high"

        if any(word in text for word in (
            "fails",
            "failure",
            "incorrect",
            "wrong",
            "bug",
        )):
            return "medium"

        return "low"

    # =================================================
    # COMPONENT DETECTION
    # =================================================

    @staticmethod
    def _detect_component(description):
        text = description.lower()

        components = {
            "payment": "payment",
            "webhook": "payment_webhook",
            "revenue": "revenue",
            "order": "order",
            "repair": "repair",
            "test": "testing",
            "repository": "repository_intelligence",
            "project": "project_understanding",
            "scanner": "project_scanner",
            "file analyzer": "file_analyzer",
            "structure": "code_structure",
        }

        detected = []

        for keyword, component in components.items():
            if keyword in text and component not in detected:
                detected.append(component)

        return detected

    # =================================================
    # PROBLEM INTAKE
    # =================================================

    def intake(self, description, project_path="."):
        """
        Convert a human-described software problem into
        a structured problem record.

        No repository files are modified.
        """

        if not isinstance(description, str):
            raise ValueError("Problem description must be a string.")

        description = description.strip()

        if not description:
            raise ValueError("Problem description cannot be empty.")

        project_path = os.path.abspath(project_path)

        category = self._classify_problem(description)
        severity = self._assess_severity(description)
        affected_components = self._detect_component(description)

        problem = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "problem_intake",
            "problem": {
                "description": description,
                "category": category,
                "severity": severity,
                "affected_components": affected_components,
                "project": {
                    "name": os.path.basename(project_path),
                    "path": project_path,
                },
            },
            "investigation": {
                "status": "received",
                "next_step": "root_cause_investigation",
                "evidence_required": True,
                "repository_changes_allowed": False,
            },
            "metadata": {
                "received_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            },
        }

        self.last_problem = problem

        return problem

    # =================================================
    # ROOT-CAUSE INVESTIGATION
    # =================================================

    def investigate(self, problem=None, project_path="."):
        """
        Investigate an existing problem using repository evidence.

        This layer does not modify repository files.
        It builds evidence, affected components, dependency
        information, and investigation hypotheses.
        """

        if problem is None:
            if self.last_problem is None:
                raise ValueError(
                    "No problem is available for investigation."
                )
            problem_record = self.last_problem
        elif isinstance(problem, dict):
            problem_record = problem
        elif isinstance(problem, str):
            problem_record = self.intake(
                problem,
                project_path,
            )
        else:
            raise ValueError(
                "Problem must be a problem record, string, or None."
            )

        if "problem" not in problem_record:
            raise ValueError(
                "Invalid problem record."
            )

        project_path = os.path.abspath(project_path)

        description = problem_record["problem"]["description"]
        affected_components = problem_record["problem"].get(
            "affected_components",
            [],
        )

        evidence = []
        hypotheses = []

        try:
            from core.repository_intelligence import (
                RepositoryIntelligence,
            )

            repository = RepositoryIntelligence()
            repository_analysis = repository.analyze(
                project_path
            )

            dependencies = repository_analysis.get(
                "dependencies",
                {},
            )

            architecture = repository_analysis.get(
                "architecture",
                {},
            )

            classifications = repository_analysis.get(
                "classifications",
                {},
            )

            entry_points = repository_analysis.get(
                "entry_points",
                [],
            )

            connectivity = repository_analysis.get(
                "connectivity",
                {},
            )

            if affected_components:
                evidence.append({
                    "type": "affected_components",
                    "detail": (
                        "Problem intake identified affected "
                        "components: "
                        + ", ".join(affected_components)
                    ),
                })

            if dependencies.get("internal"):
                evidence.append({
                    "type": "dependency_graph",
                    "detail": (
                        "Repository contains "
                        f"{len(dependencies['internal'])} "
                        "internal dependency relationships."
                    ),
                })

            if dependencies.get("external"):
                evidence.append({
                    "type": "external_dependencies",
                    "detail": (
                        "Repository contains "
                        f"{len(dependencies['external'])} "
                        "external dependency relationships."
                    ),
                })

            if architecture:
                evidence.append({
                    "type": "architecture",
                    "detail": (
                        "Repository architecture contains "
                        f"{len(architecture)} top-level groups."
                    ),
                })

            if entry_points:
                evidence.append({
                    "type": "entry_points",
                    "detail": (
                        "Repository has "
                        f"{len(entry_points)} probable entry points."
                    ),
                })

            isolated = connectivity.get(
                "isolated",
                [],
            )

            if isolated:
                evidence.append({
                    "type": "isolated_modules",
                    "detail": (
                        f"{len(isolated)} modules have no detected "
                        "internal connections."
                    ),
                })

            # Generate conservative hypotheses from evidence.
            category = problem_record["problem"].get(
                "category",
                "general",
            )

            if category == "error":
                hypotheses.append({
                    "hypothesis": (
                        "An internal dependency or execution path "
                        "may be responsible for the reported error."
                    ),
                    "basis": "error classification + dependency analysis",
                })

            elif category == "performance":
                hypotheses.append({
                    "hypothesis": (
                        "A highly connected or expensive execution "
                        "path may contribute to the performance issue."
                    ),
                    "basis": "performance classification + connectivity analysis",
                })

            elif category == "business":
                hypotheses.append({
                    "hypothesis": (
                        "The reported business behavior may originate "
                        "from one of the identified affected components "
                        "or its dependency chain."
                    ),
                    "basis": "business classification + affected components",
                })

            elif category == "security":
                hypotheses.append({
                    "hypothesis": (
                        "The reported security behavior may involve "
                        "an affected component, dependency, or "
                        "authentication boundary."
                    ),
                    "basis": "security classification + repository analysis",
                })

            elif category == "testing":
                hypotheses.append({
                    "hypothesis": (
                        "The reported testing issue may originate from "
                        "the affected component or its execution path."
                    ),
                    "basis": "testing classification + repository analysis",
                })

            else:
                hypotheses.append({
                    "hypothesis": (
                        "The reported problem requires tracing the "
                        "affected component through its dependency path."
                    ),
                    "basis": "problem intake + repository analysis",
                })

            investigation = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "root_cause_investigation",
                "problem": problem_record["problem"],
                "repository": {
                    "path": project_path,
                    "architecture_groups": len(architecture),
                    "entry_points": len(entry_points),
                    "internal_dependencies": len(
                        dependencies.get("internal", [])
                    ),
                    "external_dependencies": len(
                        dependencies.get("external", [])
                    ),
                    "classified_components": len(
                        classifications
                    ),
                },
                "evidence": evidence,
                "hypotheses": hypotheses,
                "investigation": {
                    "status": "investigated",
                    "next_step": "hypothesis_verification",
                    "repository_changes_allowed": False,
                },
            }

            self.last_investigation = investigation
            return investigation

        except Exception as exc:
            investigation = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "root_cause_investigation",
                "problem": problem_record["problem"],
                "repository": {
                    "path": project_path,
                },
                "evidence": [],
                "hypotheses": [],
                "investigation": {
                    "status": "failed",
                    "next_step": "manual_investigation",
                    "repository_changes_allowed": False,
                    "error": str(exc),
                },
            }

            self.last_investigation = investigation
            return investigation

    # =================================================
    # HYPOTHESIS VERIFICATION
    # =================================================

    def verify_hypotheses(
        self,
        investigation=None,
        project_path=".",
        runtime_verification=None,
    ):
        """
        Verify investigation hypotheses against available
        repository evidence.

        This layer does not modify repository files.
        """

        if investigation is None:
            if self.last_investigation is None:
                raise ValueError(
                    "No investigation is available for verification."
                )
            investigation_record = self.last_investigation
        elif isinstance(investigation, dict):
            investigation_record = investigation
        else:
            raise ValueError(
                "Investigation must be an investigation record or None."
            )

        if "hypotheses" not in investigation_record:
            raise ValueError(
                "Invalid investigation record."
            )

        project_path = os.path.abspath(project_path)

        hypotheses = investigation_record.get(
            "hypotheses",
            [],
        )

        evidence = investigation_record.get(
            "evidence",
            [],
        )

        if runtime_verification is None:
            runtime_verification = {}

        if not isinstance(runtime_verification, dict):
            raise ValueError(
                "runtime_verification must be a dictionary or None."
            )

        runtime_verified = (
            runtime_verification.get("verified") is True
        )

        verified = []

        for hypothesis in hypotheses:
            basis = hypothesis.get("basis", "")
            statement = hypothesis.get("hypothesis", "")

            supporting_evidence = []

            for item in evidence:
                detail = item.get("detail", "")
                if detail:
                    supporting_evidence.append(detail)

            confidence = "low"

            if len(supporting_evidence) >= 3:
                confidence = "high"
            elif len(supporting_evidence) >= 1:
                confidence = "medium"

            verified.append({
                "hypothesis": statement,
                "basis": basis,
                "supporting_evidence": supporting_evidence,
                "confidence": confidence,
                "status": (
                    "runtime_verified"
                    if supporting_evidence and runtime_verified
                    else (
                        "evidence_supported"
                        if supporting_evidence
                        else "unverified"
                    )
                ),
            })

        runtime_verified_count = sum(
            1
            for item in verified
            if item["status"] == "runtime_verified"
        )

        evidence_supported_count = sum(
            1
            for item in verified
            if item["status"] == "evidence_supported"
        )

        if runtime_verified_count > 0:
            next_step = "root_cause_determination"
        else:
            next_step = "runtime_verification_required"

        verification = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "hypothesis_verification",
            "project": {
                "name": os.path.basename(project_path),
                "path": project_path,
            },
            "hypotheses": verified,
            "verification": {
                "status": (
                    "runtime_verified"
                    if runtime_verified_count > 0
                    else (
                        "evidence_supported"
                        if evidence_supported_count > 0
                        else "unverified"
                    )
                ),
                "hypothesis_count": len(verified),
                "runtime_verified_count": runtime_verified_count,
                "evidence_supported_count": evidence_supported_count,
                "next_step": next_step,
                "repository_changes_allowed": False,
            },
            "runtime_verification": runtime_verification,
        }

        self.last_verification = verification

        return verification

    # =================================================
    # ROOT-CAUSE DETERMINATION
    # =================================================

    def determine_root_cause(self, verification=None, project_path="."):
        """
        Determine the strongest supported root cause from
        hypothesis verification results.

        This layer does not modify repository files.
        """

        if verification is None:
            if self.last_verification is None:
                raise ValueError(
                    "No hypothesis verification is available."
                )
            verification_record = self.last_verification
        elif isinstance(verification, dict):
            verification_record = verification
        else:
            raise ValueError(
                "Verification must be a verification record or None."
            )

        if "hypotheses" not in verification_record:
            raise ValueError(
                "Invalid verification record."
            )

        project_path = os.path.abspath(project_path)

        hypotheses = verification_record.get(
            "hypotheses",
            [],
        )

        supported = [
            hypothesis
            for hypothesis in hypotheses
            if hypothesis.get("status") == "runtime_verified"
        ]

        if not supported:
            determination = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "root_cause_determination",
                "project": {
                    "name": os.path.basename(project_path),
                    "path": project_path,
                },
                "root_cause": None,
                "supporting_evidence": [],
                "reasoning": (
                    "No supported hypothesis has sufficient evidence "
                    "to determine a root cause."
                ),
                "determination": {
                    "status": "undetermined",
                    "confidence": "none",
                    "next_step": "additional_evidence_required",
                    "repository_changes_allowed": False,
                },
            }

            self.last_root_cause = determination
            return determination

        confidence_order = {
            "high": 3,
            "medium": 2,
            "low": 1,
        }

        selected = max(
            supported,
            key=lambda item: confidence_order.get(
                item.get("confidence"),
                0,
            ),
        )

        confidence = selected.get(
            "confidence",
            "low",
        )

        determination = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "root_cause_determination",
            "project": {
                "name": os.path.basename(project_path),
                "path": project_path,
            },
            "root_cause": {
                "hypothesis": selected.get(
                    "hypothesis",
                    "",
                ),
                "basis": selected.get(
                    "basis",
                    "",
                ),
            },
            "supporting_evidence": selected.get(
                "supporting_evidence",
                [],
            ),
            "reasoning": (
                "The selected root cause is the highest-confidence "
                "hypothesis supported by repository evidence and "
                "explicit runtime verification."
            ),
            "determination": {
                "status": "determined",
                "confidence": confidence,
                "next_step": "repair_planning",
                "repository_changes_allowed": False,
            },
        }

        self.last_root_cause = determination

        return determination

    # =================================================
    # REPAIR PLANNING
    # =================================================

    def plan_repair(self, determination=None, project_path="."):
        """
        Build a conservative repair plan from a root-cause
        determination.

        This layer plans changes but does not modify repository files.
        """

        if determination is None:
            if self.last_root_cause is None:
                raise ValueError(
                    "No root-cause determination is available."
                )
            determination_record = self.last_root_cause
        elif isinstance(determination, dict):
            determination_record = determination
        else:
            raise ValueError(
                "Determination must be a determination record or None."
            )

        if "determination" not in determination_record:
            raise ValueError(
                "Invalid root-cause determination record."
            )

        project_path = os.path.abspath(project_path)

        status = determination_record["determination"].get(
            "status",
            "undetermined",
        )

        if status != "determined":
            plan = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_planning",
                "project": {
                    "name": os.path.basename(project_path),
                    "path": project_path,
                },
                "root_cause": determination_record.get(
                    "root_cause"
                ),
                "repair_plan": [],
                "planning": {
                    "status": "blocked",
                    "reason": (
                        "A determined root cause is required "
                        "before repair planning."
                    ),
                    "next_step": "additional_evidence_required",
                    "repository_changes_allowed": False,
                },
            }

            self.last_repair_plan = plan
            return plan

        root_cause = determination_record.get(
            "root_cause"
        ) or {}

        hypothesis = root_cause.get(
            "hypothesis",
            "",
        )

        basis = root_cause.get(
            "basis",
            "",
        )

        evidence = determination_record.get(
            "supporting_evidence",
            [],
        )

        repair_steps = [
            {
                "step": 1,
                "action": "inspect",
                "description": (
                    "Inspect the affected component and its "
                    "dependency path identified by the root-cause analysis."
                ),
            },
            {
                "step": 2,
                "action": "reproduce",
                "description": (
                    "Reproduce the reported problem using a controlled "
                    "test or verification scenario before changing code."
                ),
            },
            {
                "step": 3,
                "action": "design",
                "description": (
                    "Design the smallest compatible repair that addresses "
                    "the determined root cause without removing existing "
                    "functionality."
                ),
            },
            {
                "step": 4,
                "action": "implement",
                "description": (
                    "Implement the approved repair while preserving "
                    "existing architecture and connected pipeline components."
                ),
            },
            {
                "step": 5,
                "action": "verify",
                "description": (
                    "Run targeted tests followed by the complete test suite "
                    "to verify that the repair works and regressions are absent."
                ),
            },
        ]

        plan = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "repair_planning",
            "project": {
                "name": os.path.basename(project_path),
                "path": project_path,
            },
            "root_cause": {
                "hypothesis": hypothesis,
                "basis": basis,
            },
            "supporting_evidence": evidence,
            "repair_plan": repair_steps,
            "planning": {
                "status": "planned",
                "step_count": len(repair_steps),
                "next_step": "repair_approval",
                "repository_changes_allowed": False,
            },
        }

        self.last_repair_plan = plan

        return plan

    # =================================================
    # REPAIR APPROVAL
    # =================================================

    def approve_repair(self, repair_plan=None, approved=False):
        """
        Control whether a planned repair is authorized for execution.

        This layer does not modify repository files.
        """

        if repair_plan is None:
            if self.last_repair_plan is None:
                raise ValueError(
                    "No repair plan is available for approval."
                )
            repair_record = self.last_repair_plan
        elif isinstance(repair_plan, dict):
            repair_record = repair_plan
        else:
            raise ValueError(
                "Repair plan must be a repair-plan record or None."
            )

        if "planning" not in repair_record:
            raise ValueError(
                "Invalid repair plan record."
            )

        planning = repair_record["planning"]

        if planning.get("status") != "planned":
            approval = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_approval",
                "repair_plan": repair_record,
                "approval": {
                    "status": "blocked",
                    "approved": False,
                    "reason": (
                        "Only a planned repair can proceed "
                        "through the approval gate."
                    ),
                    "next_step": "repair_planning",
                    "repository_changes_allowed": False,
                },
            }

            self.last_approval = approval
            return approval

        if not approved:
            approval = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_approval",
                "repair_plan": repair_record,
                "approval": {
                    "status": "awaiting_approval",
                    "approved": False,
                    "reason": (
                        "Explicit approval is required before "
                        "repository modification."
                    ),
                    "next_step": "repair_approval",
                    "repository_changes_allowed": False,
                },
            }

            self.last_approval = approval
            return approval

        approval = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "repair_approval",
            "repair_plan": repair_record,
            "approval": {
                "status": "approved",
                "approved": True,
                "reason": (
                    "Repair plan has received explicit approval "
                    "for the execution stage."
                ),
                "next_step": "repair_execution",
                "repository_changes_allowed": True,
            },
        }

        self.last_approval = approval

        return approval

    # =================================================
    # REPAIR EXECUTION
    # =================================================

    def execute_repair(self, approval=None, project_path="."):
        """
        Execute an approved repair plan.

        Safety rules:
        - Execution requires explicit approval.
        - This first implementation performs controlled
          execution preparation only.
        - No arbitrary repository modification is allowed.
        - Verification must occur before a repair is considered successful.
        """
        if approval is None:
            if self.last_approval is None:
                raise ValueError(
                    "No repair approval is available for execution."
                )
            approval_record = self.last_approval
        elif isinstance(approval, dict):
            approval_record = approval
        else:
            raise ValueError(
                "Approval must be an approval record or None."
            )

        if "approval" not in approval_record:
            raise ValueError(
                "Invalid repair approval record."
            )

        project_path = os.path.abspath(project_path)

        approval_data = approval_record["approval"]

        if approval_data.get("status") != "approved":
            execution = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_execution",
                "project": {
                    "name": os.path.basename(project_path),
                    "path": project_path,
                },
                "execution": {
                    "status": "blocked",
                    "executed": False,
                    "reason": (
                        "Explicit repair approval is required "
                        "before execution."
                    ),
                    "next_step": "repair_approval",
                    "repository_changes_made": False,
                },
            }

            self.last_execution = execution
            return execution

        repair_plan = approval_record.get(
            "repair_plan",
            {}
        )

        execution = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "repair_execution",
            "project": {
                "name": os.path.basename(project_path),
                "path": project_path,
            },
            "repair_plan": repair_plan,
            "execution": {
                "status": "ready",
                "executed": False,
                "reason": (
                    "Approval confirmed. Repair execution is authorized "
                    "for the controlled execution stage."
                ),
                "next_step": "controlled_change_execution",
                "repository_changes_made": False,
            },
        }

        self.last_execution = execution

        return execution

    # =================================================
    # CONTROLLED CHANGE EXECUTION
    # =================================================

    def execute_controlled_change(
        self,
        approval=None,
        target_file=None,
        old_text=None,
        new_text=None,
        project_path=".",
    ):
        """
        Apply one explicitly defined repository change.

        Safety rules:
        - Explicit repair approval is mandatory.
        - Exactly one target file is required.
        - The target must remain inside project_path.
        - The old text must exist exactly once.
        - A backup is created before modification.
        - No arbitrary command execution is performed.
        """

        if approval is None:
            if self.last_approval is None:
                raise ValueError(
                    "No repair approval is available."
                )
            approval_record = self.last_approval
        elif isinstance(approval, dict):
            approval_record = approval
        else:
            raise ValueError(
                "Approval must be an approval record or None."
            )

        if "approval" not in approval_record:
            raise ValueError(
                "Invalid repair approval record."
            )

        if approval_record["approval"].get("status") != "approved":
            execution = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "controlled_change_execution",
                "execution": {
                    "status": "blocked",
                    "executed": False,
                    "repository_changes_made": False,
                    "reason": (
                        "Explicit repair approval is required "
                        "before controlled modification."
                    ),
                    "next_step": "repair_approval",
                },
            }

            self.last_controlled_change = execution
            return execution

        if not target_file:
            raise ValueError(
                "A target file is required."
            )

        if old_text is None or new_text is None:
            raise ValueError(
                "Both old_text and new_text are required."
            )

        project_root = Path(project_path).resolve()
        target = Path(target_file).resolve()

        try:
            target.relative_to(project_root)
        except ValueError:
            raise ValueError(
                "Target file must be inside the project path."
            )

        if not target.exists():
            raise FileNotFoundError(
                f"Target file does not exist: {target}"
            )

        original = target.read_text()

        occurrences = original.count(old_text)

        if occurrences != 1:
            raise ValueError(
                "Controlled change requires old_text to occur exactly once. "
                f"Found: {occurrences}"
            )

        backup = target.with_name(
            target.name + ".backup_before_controlled_change"
        )

        backup.write_text(original)

        modified = original.replace(
            old_text,
            new_text,
            1,
        )

        target.write_text(modified)

        execution = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "controlled_change_execution",
            "target": str(target),
            "backup": str(backup),
            "execution": {
                "status": "changed",
                "executed": True,
                "repository_changes_made": True,
                "backup_created": True,
                "next_step": "verification",
            },
        }

        self.last_controlled_change = execution

        return execution

    # =================================================
    # POST-REPAIR VERIFICATION
    # =================================================

    def verify_repair_result(
        self,
        execution=None,
        project_path=".",
        tests_run=None,
        tests_passed=None,
        original_problem_resolved=False,
    ):
        """
        Verify whether an executed repair actually resolved the
        original problem without introducing a regression.

        This layer records verification evidence only.
        It does not modify repository files.
        """

        if execution is None:
            if self.last_controlled_change is None:
                raise ValueError(
                    "No controlled repair execution is available."
                )
            execution_record = self.last_controlled_change
        elif isinstance(execution, dict):
            execution_record = execution
        else:
            raise ValueError(
                "Execution must be an execution record or None."
            )

        if "execution" not in execution_record:
            raise ValueError(
                "Invalid repair execution record."
            )

        project_path = os.path.abspath(project_path)

        execution_data = execution_record["execution"]

        if execution_data.get("executed") is not True:
            verification = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "post_repair_verification",
                "project": {
                    "name": os.path.basename(project_path),
                    "path": project_path,
                },
                "verification": {
                    "status": "blocked",
                    "repair_executed": False,
                    "original_problem_resolved": False,
                    "regression_free": False,
                    "next_step": "repair_execution",
                    "repository_changes_allowed": False,
                },
                "evidence": {
                    "tests_run": tests_run or [],
                    "tests_passed": tests_passed or [],
                },
            }

            self.last_post_repair_verification = verification
            return verification

        tests_run = tests_run or []
        tests_passed = tests_passed or []

        all_tests_passed = (
            len(tests_run) > 0
            and len(tests_run) == len(tests_passed)
        )

        regression_free = all_tests_passed

        if original_problem_resolved and regression_free:
            status = "verified"
            next_step = "repair_completion"
        elif not original_problem_resolved:
            status = "failed"
            next_step = "additional_investigation"
        else:
            status = "failed"
            next_step = "regression_investigation"

        verification = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "post_repair_verification",
            "project": {
                "name": os.path.basename(project_path),
                "path": project_path,
            },
            "verification": {
                "status": status,
                "repair_executed": True,
                "original_problem_resolved": bool(
                    original_problem_resolved
                ),
                "regression_free": regression_free,
                "next_step": next_step,
                "repository_changes_allowed": False,
            },
            "evidence": {
                "tests_run": tests_run,
                "tests_passed": tests_passed,
                "test_count": len(tests_run),
                "passed_count": len(tests_passed),
            },
        }

        self.last_post_repair_verification = verification

        return verification

    # =================================================
    # REPAIR COMPLETION
    # =================================================

    def complete_repair(self, verification=None):
        """
        Close a repair lifecycle only after successful verification.

        This layer records completion status only.
        It does not modify repository files.
        """

        if verification is None:
            if getattr(self, "last_post_repair_verification", None) is None:
                raise ValueError(
                    "No post-repair verification is available for completion."
                )
            verification_record = self.last_post_repair_verification
        elif isinstance(verification, dict):
            verification_record = verification
        else:
            raise ValueError(
                "Verification must be a verification record or None."
            )

        if "verification" not in verification_record:
            raise ValueError(
                "Invalid post-repair verification record."
            )

        verification_data = verification_record["verification"]

        if verification_data.get("status") != "verified":
            completion = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_completion",
                "verification": verification_record,
                "completion": {
                    "status": "blocked",
                    "completed": False,
                    "reason": (
                        "Repair completion requires successful "
                        "post-repair verification."
                    ),
                    "next_step": "post_repair_verification",
                    "repository_changes_allowed": False,
                },
            }

            self.last_completion = completion
            return completion

        completion = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "repair_completion",
            "verification": verification_record,
            "completion": {
                "status": "completed",
                "completed": True,
                "reason": (
                    "Repair was successfully verified and the "
                    "repair lifecycle is complete."
                ),
                "next_step": "learning_record",
                "repository_changes_allowed": False,
            },
        }

        self.last_completion = completion

        return completion

    # =================================================
    # REPAIR LEARNING RECORD
    # =================================================

    def record_learning(self, completion=None, memory_path=None):
        """
        Record a successfully completed and verified repair.

        Safety rules:
        - Only completed repairs can become learning.
        - The repair must already have successful verification.
        - Failed or blocked repairs are never recorded as successful learning.
        - Persistence is limited to the configured memory path.
        - This layer does not modify repository source files.
        """

        if completion is None:
            if getattr(self, "last_completion", None) is None:
                raise ValueError(
                    "No repair completion is available for learning."
                )
            completion_record = self.last_completion
        elif isinstance(completion, dict):
            completion_record = completion
        else:
            raise ValueError(
                "Completion must be a completion record or None."
            )

        if "completion" not in completion_record:
            raise ValueError(
                "Invalid repair completion record."
            )

        completion_data = completion_record["completion"]

        verification_record = completion_record.get(
            "verification",
            {},
        )

        verification_data = verification_record.get(
            "verification",
            {},
        )

        if (
            completion_data.get("status") != "completed"
            or completion_data.get("completed") is not True
            or verification_data.get("status") != "verified"
            or verification_data.get("original_problem_resolved") is not True
            or verification_data.get("regression_free") is not True
        ):
            learning = {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_learning_record",
                "learning": {
                    "status": "blocked",
                    "recorded": False,
                    "reason": (
                        "Only a completed, successfully verified, "
                        "regression-free repair can become learning."
                    ),
                    "next_step": "post_repair_verification",
                    "repository_changes_allowed": False,
                },
            }

            self.last_learning_record = learning
            return learning

        problem_record = getattr(self, "last_problem", None)
        investigation_record = getattr(self, "last_investigation", None)
        root_cause_record = getattr(self, "last_root_cause", None)
        repair_plan_record = getattr(self, "last_repair_plan", None)
        approval_record = getattr(self, "last_approval", None)
        execution_record = getattr(self, "last_controlled_change", None)

        learning = {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "repair_learning_record",
            "learning": {
                "status": "recorded",
                "recorded": True,
                "verified": True,
                "successful": True,
                "reason": (
                    "Completed repair was successfully verified "
                    "and recorded as a learning outcome."
                ),
                "next_step": "ready",
                "repository_changes_allowed": False,
            },
            "outcome": {
                "problem": problem_record,
                "investigation": investigation_record,
                "root_cause": root_cause_record,
                "repair_plan": repair_plan_record,
                "approval": approval_record,
                "execution": execution_record,
                "verification": verification_record,
                "completion": completion_record,
            },
        }

        configured_memory_path = (
            memory_path
            if memory_path is not None
            else self.memory_path
        )

        persistence = {
            "persisted": False,
            "path": None,
        }

        if configured_memory_path:
            configured_path = Path(configured_memory_path).resolve()

            # memory_path normally points to the existing memory database
            # file (for example data/memory.json). Learning records are
            # stored beside it in a dedicated JSONL file.
            if configured_path.exists() and configured_path.is_file():
                memory_dir = configured_path.parent
            else:
                memory_dir = configured_path

            memory_dir.mkdir(parents=True, exist_ok=True)

            learning_file = memory_dir / "repair_learning.jsonl"

            import json

            with learning_file.open(
                "a",
                encoding="utf-8",
            ) as handle:
                handle.write(
                    json.dumps(
                        learning,
                        ensure_ascii=False,
                    )
                    + "\n"
                )

            persistence = {
                "persisted": True,
                "path": str(learning_file),
            }

        learning["persistence"] = persistence

        self.last_learning_record = learning

        return learning

    # =================================================
    # REPAIR COMPLETION + LEARNING
    # =================================================

    def complete_repair_with_learning(
        self,
        verification=None,
        memory_path=None,
    ):
        """
        Complete a repair and explicitly record the verified
        outcome as learning.

        Safety rules:
        - Repair completion must succeed first.
        - Learning is recorded only after successful completion.
        - Failed or blocked repairs cannot become learning.
        - Repository modification is disabled.
        """

        completion = self.complete_repair(
            verification=verification,
        )

        if completion["completion"]["status"] != "completed":
            return {
                "engine": "Xyfuss Problem Solver",
                "version": "1.0",
                "operation": "repair_completion_learning",
                "completion": completion,
                "learning": {
                    "status": "blocked",
                    "recorded": False,
                    "reason": (
                        "Learning requires successful repair completion."
                    ),
                    "next_step": "post_repair_verification",
                    "repository_changes_allowed": False,
                },
            }

        learning = self.record_learning(
            completion=completion,
            memory_path=memory_path,
        )

        return {
            "engine": "Xyfuss Problem Solver",
            "version": "1.0",
            "operation": "repair_completion_learning",
            "completion": completion,
            "learning": learning,
            "repository_changes_allowed": False,
        }

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        if self.last_problem is None:
            return {
                "received": False,
                "category": None,
                "severity": None,
            }

        problem = self.last_problem["problem"]

        return {
            "received": True,
            "category": problem["category"],
            "severity": problem["severity"],
            "affected_components": len(
                problem["affected_components"]
            ),
            "next_step": self.last_problem["investigation"]["next_step"],
        }
