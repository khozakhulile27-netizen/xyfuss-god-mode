"""Approval-gated bridge from Evolution Architect plans to controlled coding.

This coordinator accepts an exact proposed text change, binds it to an
Evolution recommendation, requests human approval, and delegates execution
to the existing CodingWorkExecutor. It does not generate source code.
"""
import hashlib
from pathlib import Path


class EvolutionBuildCoordinator:
    """Coordinate scoped, approved, evidence-verified repository changes."""

    VERSION = "0.1.0"
    ACTION = "evolution_code_change"

    def __init__(
        self,
        evolution_architect,
        coding_work_executor,
        approval_service,
        audit_log=None,
        proposal_provider=None,
        service_registry=None,
    ):
        if evolution_architect is None:
            raise ValueError("evolution_architect is required.")
        if coding_work_executor is None:
            raise ValueError("coding_work_executor is required.")
        if approval_service is None:
            raise ValueError("approval_service is required.")
        self.evolution_architect = evolution_architect
        self.coding_work_executor = coding_work_executor
        self.approval_service = approval_service
        self.audit_log = audit_log
        self.proposal_provider = proposal_provider
        self.service_registry = service_registry
        self.pending_changes = {}

    @staticmethod
    def _sha256(value):
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _resolve_project_and_target(self, project_path, target_file):
        project = Path(project_path).resolve()
        workspace = self.coding_work_executor.workspace_path.resolve()
        try:
            project.relative_to(workspace)
        except ValueError as error:
            raise ValueError(
                "Evolution builds must stay inside the runtime workspace."
            ) from error
        if not project.is_dir():
            raise ValueError("Project path must be an existing directory.")

        requested_target = Path(target_file)
        if requested_target.is_absolute() or ".." in requested_target.parts:
            raise ValueError("Target file must be a safe relative path inside the selected project.")
        unresolved_target = project / requested_target
        cursor = unresolved_target
        while cursor != project:
            if cursor.is_symlink():
                raise ValueError("Symbolic-link paths are not permitted.")
            cursor = cursor.parent
        target = unresolved_target.resolve()
        try:
            relative = target.relative_to(project)
        except ValueError as error:
            raise ValueError("Target file must remain inside the selected project.") from error
        if not target.is_file():
            raise ValueError("Target file must be an existing regular file.")
        if target.suffix.lower() != ".py":
            raise ValueError(
                "The current controlled coding executor verifies Python files only."
            )
        return project, target, relative.as_posix()

    def _validate_test_path(self, project, test_path):
        if not isinstance(test_path, str) or not test_path.strip():
            raise ValueError("Test path must be a non-empty relative path.")
        requested = Path(test_path)
        if requested.is_absolute() or ".." in requested.parts:
            raise ValueError("Test path must be a safe relative path inside the project.")
        unresolved = project / requested
        cursor = unresolved
        while cursor != project:
            if cursor.is_symlink():
                raise ValueError("Symbolic-link test paths are not permitted.")
            cursor = cursor.parent
        resolved = unresolved.resolve()
        try:
            relative = resolved.relative_to(project)
        except ValueError as error:
            raise ValueError("Test path must remain inside the selected project.") from error
        if not resolved.exists():
            raise ValueError("Test path must exist inside the selected project.")
        if not (resolved.is_dir() or resolved.is_file()):
            raise ValueError("Test path must be a file or directory.")
        return relative.as_posix()

    @staticmethod
    def _collect_source_context(project_path, max_files=16, max_total_chars=40000):
        """Read a small, deterministic set of safe Python files for proposal grounding.

        This deliberately excludes hidden/configuration files, generated folders,
        symlinks, and filenames that commonly contain credentials. It is context
        for a proposal only; the provider still cannot write or execute anything.
        """
        ignored_dirs = {
            ".git", ".venv", "venv", "__pycache__", "node_modules",
            ".pytest_cache", "dist", "build", "backups", "data",
        }
        sensitive_names = (
            ".env", "secret", "credential", "password", "token",
            "private_key", "id_rsa",
        )
        root = Path(project_path).resolve()
        collected = {}
        total_chars = 0

        for current, dirs, filenames in __import__("os").walk(root, followlinks=False):
            dirs[:] = sorted(
                name for name in dirs
                if name not in ignored_dirs
                and not (Path(current) / name).is_symlink()
            )
            for filename in sorted(filenames):
                if len(collected) >= max_files or total_chars >= max_total_chars:
                    return collected
                if not filename.endswith(".py"):
                    continue
                if any(marker in filename.lower() for marker in sensitive_names):
                    continue
                source_path = Path(current) / filename
                if source_path.is_symlink() or not source_path.is_file():
                    continue
                try:
                    relative = source_path.relative_to(root).as_posix()
                    remaining = max_total_chars - total_chars
                    with source_path.open("r", encoding="utf-8") as handle:
                        source = handle.read(min(6001, remaining + 1))
                except (OSError, UnicodeError, ValueError):
                    continue
                if len(source) > 6000 or len(source) > remaining:
                    continue
                collected[relative] = source
                total_chars += len(source)
        return collected

    def prepare_from_provider(self, recommendation_id, project_path):
        """Request a patch from a registered provider, then apply normal checks."""
        provider = self.proposal_provider
        if provider is None and self.service_registry is not None:
            provider = self.service_registry.get("coding_proposal_provider")
        if provider is None:
            return {
                "status": "PROVIDER_UNAVAILABLE",
                "execution_started": False,
                "reason": (
                    "No coding proposal provider is configured. "
                    "Register coding_proposal_provider with propose_change(context)."
                ),
            }

        assessment = (
            self.evolution_architect.last_assessment
            or self.evolution_architect.assess()
        )
        recommendation = next(
            (item for item in assessment["recommendations"]
             if item.get("id") == recommendation_id),
            None,
        )
        if recommendation is None:
            raise ValueError("Recommendation is not present in the latest assessment.")

        proposal = provider.propose_change({
            "recommendation": dict(recommendation),
            "project_path": str(Path(project_path).resolve()),
            "repository_snapshot": dict(assessment.get("repository_snapshot", {})),
            "source_context": self._collect_source_context(project_path),
        })
        if not isinstance(proposal, dict):
            raise ValueError("Coding proposal provider must return a dictionary.")

        required = ("problem", "target_file", "old_text", "new_text")
        missing = [
            key for key in required
            if not isinstance(proposal.get(key), str)
            or not proposal.get(key).strip()
        ]
        if missing:
            raise ValueError(
                "Coding proposal is missing required fields: "
                + ", ".join(missing)
            )

        return self.prepare_change(
            recommendation_id=recommendation_id,
            problem=proposal["problem"],
            project_path=project_path,
            target_file=proposal["target_file"],
            old_text=proposal["old_text"],
            new_text=proposal["new_text"],
            test_path=proposal.get("test_path", "tests"),
        )

    def prepare_change(
        self,
        recommendation_id,
        problem,
        project_path,
        target_file,
        old_text,
        new_text,
        test_path="tests",
    ):
        """Create an exact, reviewable change proposal and approval request."""
        for label, value in (
            ("problem", problem),
            ("target_file", target_file),
            ("old_text", old_text),
            ("new_text", new_text),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(label + " must be a non-empty string.")
        if old_text == new_text:
            raise ValueError("Proposed change must alter the target content.")

        assessment = (
            self.evolution_architect.last_assessment
            or self.evolution_architect.assess()
        )
        recommendation = next(
            (item for item in assessment["recommendations"]
             if item.get("id") == recommendation_id),
            None,
        )
        if recommendation is None:
            raise ValueError("Recommendation is not present in the latest assessment.")

        project, target, relative_target = self._resolve_project_and_target(
            project_path, target_file
        )
        test_path = self._validate_test_path(project, test_path)
        current = target.read_text(encoding="utf-8")
        if current.count(old_text) != 1:
            raise ValueError(
                "The expected old text must appear exactly once in the target file."
            )

        old_hash = self._sha256(old_text)
        new_hash = self._sha256(new_text)
        target_hash = self._sha256(current)
        plan_id = "evolution-" + str(recommendation_id)
        scope = str(project) + ":" + relative_target
        approval = self.approval_service.create_request(
            action=self.ACTION,
            scope=scope,
            reason="XYFUSS proposes a controlled code change for: "
                   + recommendation.get("title", recommendation_id),
            risk="medium",
            opportunity_id=plan_id,
            metadata={
                "recommendation_id": recommendation_id,
                "target_file": relative_target,
                "old_text_sha256": old_hash,
                "new_text_sha256": new_hash,
                "target_content_sha256": target_hash,
                "test_path": test_path,
            },
        )

        self.pending_changes[approval["approval_id"]] = {
            "approval_id": approval["approval_id"],
            "approval_token_sha256": self._sha256(approval["token"]),
            "recommendation_id": recommendation_id,
            "problem": problem,
            "project_path": str(project),
            "target_file": relative_target,
            "old_text": old_text,
            "new_text": new_text,
            "old_text_sha256": old_hash,
            "new_text_sha256": new_hash,
            "target_content_sha256": target_hash,
            "test_path": test_path,
            "scope": scope,
            "opportunity_id": plan_id,
        }
        self._audit("evolution_change_prepared", {
            "approval_id": approval["approval_id"],
            "recommendation_id": recommendation_id,
            "target_file": relative_target,
        })
        return {
            "status": "AWAITING_HUMAN_APPROVAL",
            "approval_id": approval["approval_id"],
            "approval_token": approval["token"],
            "expires_at": approval["expires_at"],
            "recommendation": recommendation,
            "target_file": relative_target,
            "change_summary": {
                "old_text_sha256": old_hash,
                "new_text_sha256": new_hash,
            },
            "execution_started": False,
        }

    def decide(self, approval_token, decision):
        """Record a decision only for a pending Evolution approval token."""
        token_hash = self._sha256(str(approval_token or ""))
        proposal = next(
            (
                item for item in self.pending_changes.values()
                if item.get("approval_token_sha256") == token_hash
            ),
            None,
        )
        if proposal is None:
            return {
                "status": "invalid",
                "approved": False,
                "reason": "Token does not match a pending Evolution change.",
            }

        record = self.approval_service.get(proposal["approval_id"])
        if (
            not isinstance(record, dict)
            or record.get("action") != self.ACTION
            or record.get("scope") != proposal["scope"]
            or record.get("opportunity_id") != proposal["opportunity_id"]
        ):
            return {
                "status": "invalid",
                "approved": False,
                "reason": "Approval scope does not match the pending Evolution change.",
            }

        result = self.approval_service.respond(approval_token, decision)
        self._audit("evolution_change_decision", {
            "approval_id": result.get("approval_id"),
            "status": result.get("status"),
            "approved": result.get("approved", False),
        })
        return result

    def execute_approved_change(self, approval_id):
        """Execute one approved proposal and return the coding executor's evidence."""
        proposal = self.pending_changes.get(approval_id)
        if proposal is None:
            return {
                "status": "BLOCKED",
                "execution": False,
                "reason": "No in-memory pending change matches this approval.",
            }

        validation = self.approval_service.validate(
            approval_id=approval_id,
            action=self.ACTION,
            opportunity_id=proposal["opportunity_id"],
        )
        if not validation.get("valid"):
            return {
                "status": "APPROVAL_REQUIRED",
                "execution": False,
                "reason": validation.get("reason"),
            }

        record = self.approval_service.get(approval_id)
        metadata = record.get("metadata", {}) if isinstance(record, dict) else {}
        if (
            record.get("scope") != proposal["scope"]
            or metadata.get("recommendation_id") != proposal["recommendation_id"]
            or metadata.get("target_file") != proposal["target_file"]
            or metadata.get("old_text_sha256") != proposal["old_text_sha256"]
            or metadata.get("new_text_sha256") != proposal["new_text_sha256"]
            or metadata.get("target_content_sha256") != proposal["target_content_sha256"]
        ):
            return {
                "status": "BLOCKED",
                "execution": False,
                "reason": "Approval metadata does not match the pending change.",
            }

        project, target, relative_target = self._resolve_project_and_target(
            proposal["project_path"], proposal["target_file"]
        )
        try:
            validated_test_path = self._validate_test_path(
                project, proposal["test_path"]
            )
        except ValueError:
            return {
                "status": "BLOCKED",
                "execution": False,
                "reason": "The approved test path is no longer safe.",
            }
        if validated_test_path != proposal["test_path"]:
            return {
                "status": "BLOCKED",
                "execution": False,
                "reason": "The approved test path changed after proposal preparation.",
            }
        current = target.read_text(encoding="utf-8")
        if (
            self._sha256(current) != proposal["target_content_sha256"]
            or current.count(proposal["old_text"]) != 1
        ):
            return {
                "status": "STALE_PROPOSAL",
                "execution": False,
                "reason": "Target content changed after the proposal was prepared.",
            }

        try:
            result = self.coding_work_executor.run(
                problem=proposal["problem"],
                project_path=str(project),
                target_file=relative_target,
                old_text=proposal["old_text"],
                new_text=proposal["new_text"],
                approval={
                    "approval_id": approval_id,
                    "action": self.ACTION,
                    "opportunity_id": proposal["opportunity_id"],
                },
                test_path=proposal["test_path"],
            )
            if not isinstance(result, dict):
                raise TypeError("CodingWorkExecutor returned a non-dictionary result.")
        except Exception as error:
            self.pending_changes.pop(approval_id, None)
            failure = {
                "status": "EXECUTION_ERROR",
                "execution": False,
                "approval_id": approval_id,
                "recommendation_id": proposal["recommendation_id"],
                "error_type": type(error).__name__,
                "reason": "The approved coding operation failed; inspect the audit record.",
            }
            self._audit("evolution_change_execution_error", {
                "approval_id": approval_id,
                "recommendation_id": proposal["recommendation_id"],
                "error_type": type(error).__name__,
            })
            return failure

        result["approval_id"] = approval_id
        result["recommendation_id"] = proposal["recommendation_id"]
        result["status"] = result.get("status", "UNKNOWN")
        self.pending_changes.pop(approval_id, None)
        self._audit("evolution_change_execution_finished", {
            "approval_id": approval_id,
            "recommendation_id": proposal["recommendation_id"],
            "status": result["status"],
            "execution": result.get("execution", False),
        })
        return result

    def _audit(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(event, category="evolution", data=data)

    def status(self):
        return {
            "version": self.VERSION,
            "pending_changes": len(self.pending_changes),
            "coding_executor_connected": self.coding_work_executor is not None,
            "approval_service_connected": self.approval_service is not None,
            "mode": "approval_gated_controlled_patch_execution",
            "code_generation_provider": (
                "configured"
                if (
                    self.proposal_provider is not None
                    or (
                        self.service_registry is not None
                        and self.service_registry.exists("coding_proposal_provider")
                    )
                )
                else "not_configured"
            ),
        }
