"""Structured intake and project blueprints for XYFUSS User-Build mode.

This module captures a request and turns it into a reviewable plan. It does
not generate source code, execute commands, or claim that an application works.
"""
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path


class ProjectBlueprint:
    """Validated, serialisable plan for one isolated user project."""

    VERSION = "1.0"

    @staticmethod
    def _text(value, label, limit, allow_empty=False):
        if value is None and allow_empty:
            return ""
        if not isinstance(value, str):
            raise ValueError(label + " must be text.")
        value = value.strip()
        if not value and not allow_empty:
            raise ValueError(label + " is required.")
        if len(value) > limit:
            raise ValueError(label + " exceeds the maximum length.")
        return value

    @classmethod
    def _items(cls, values, label, limit=30, item_limit=500):
        if values is None:
            return []
        if not isinstance(values, (list, tuple)):
            raise ValueError(label + " must be a list.")
        if len(values) > limit:
            raise ValueError(label + " contains too many items.")
        result = []
        for item in values:
            value = cls._text(item, label + " item", item_limit)
            if value not in result:
                result.append(value)
        return result

    @classmethod
    def build(cls, project, request, *, target_users="", platform="web",
              constraints=None, requirements=None, acceptance_criteria=None):
        request = cls._text(request, "Project request", 12000)
        target_users = cls._text(target_users, "Target users", 500, True)
        platform = cls._text(platform, "Platform", 40).lower()
        if platform not in {"web", "mobile", "desktop", "api", "unknown"}:
            raise ValueError("Platform must be web, mobile, desktop, api, or unknown.")
        constraints = cls._items(constraints, "Constraints", 20, 500)
        requirements = cls._items(requirements, "Requirements", 30, 500)
        criteria = cls._items(acceptance_criteria, "Acceptance criteria", 30, 500)

        if not requirements:
            requirements = [
                "The project must address the user's stated goal: " + request[:350],
                "The project must keep its data and files within this project's workspace.",
                "The project must provide clear setup and usage instructions.",
            ]
        if not criteria:
            criteria = [
                "The delivered features satisfy each approved requirement.",
                "The project starts using documented instructions.",
                "Core user workflows pass repeatable tests.",
                "Known limitations and unverified capabilities are disclosed.",
            ]

        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        return {
            "blueprint_version": cls.VERSION,
            "blueprint_id": uuid.uuid4().hex,
            "project_id": project["project_id"],
            "customer_id": project["customer_id"],
            "project_name": project["name"],
            "status": "PLANNED",
            "created_at": now,
            "updated_at": now,
            "request": request,
            "problem_statement": request,
            "target_users": target_users,
            "platform": platform,
            "constraints": constraints,
            "requirements": requirements,
            "acceptance_criteria": criteria,
            "milestones": [
                {"id": "M1", "name": "Confirm scope and architecture", "status": "planned"},
                {"id": "M2", "name": "Implement the approved project", "status": "planned"},
                {"id": "M3", "name": "Run tests and resolve defects", "status": "planned"},
                {"id": "M4", "name": "Prepare delivery and documentation", "status": "planned"},
            ],
            "architecture": {
                "decision_status": "pending",
                "initial_direction": "Choose the simplest maintainable architecture after requirements review.",
            },
            "risks": [
                "Requirements may need clarification before implementation.",
                "Build, runtime, preview, and deployment capabilities are not implied by this blueprint.",
            ],
            "execution_status": "not_started",
        }


class ProjectIntake:
    """Create and retrieve owner-scoped blueprints inside project workspaces."""

    BLUEPRINT_FILE = "xyfuss-blueprint.json"

    def __init__(self, workspace_manager, audit_log=None):
        if workspace_manager is None:
            raise ValueError("A project workspace manager is required.")
        self.workspace_manager = workspace_manager
        self.audit_log = audit_log

    def _owned_project_dir(self, project_id, customer_id):
        project = self.workspace_manager.get_project(project_id, customer_id=customer_id)
        if project is None or project.get("status") != "active":
            return None, None
        workspace = Path(project["workspace_path"])
        if workspace.is_symlink() or not workspace.is_dir():
            return None, None
        root = self.workspace_manager.root_path.resolve()
        resolved = workspace.resolve()
        try:
            resolved.relative_to(root)
        except ValueError:
            return None, None
        target = resolved / self.BLUEPRINT_FILE
        if target.is_symlink():
            raise ValueError("Blueprint file cannot be a symbolic link.")
        return project, target

    def create_blueprint(self, project_id, customer_id, request, **details):
        project, target = self._owned_project_dir(project_id, customer_id)
        if project is None:
            return None
        blueprint = ProjectBlueprint.build(project, request, **details)
        temporary = target.parent / (".blueprint-" + uuid.uuid4().hex + ".tmp")
        try:
            with temporary.open("x", encoding="utf-8") as handle:
                json.dump(blueprint, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            os.replace(temporary, target)
        finally:
            if temporary.exists():
                temporary.unlink()
        if self.audit_log is not None:
            self.audit_log.record(
                "User project blueprint created",
                category="project_intake",
                data={"project_id": project_id, "customer_id": customer_id,
                      "blueprint_id": blueprint["blueprint_id"]},
            )
        return blueprint

    def get_blueprint(self, project_id, customer_id):
        project, target = self._owned_project_dir(project_id, customer_id)
        if project is None or not target.is_file():
            return None
        try:
            with target.open("r", encoding="utf-8") as handle:
                blueprint = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None
        if (not isinstance(blueprint, dict)
                or blueprint.get("project_id") != project_id
                or blueprint.get("customer_id") != str(customer_id).strip()):
            return None
        return blueprint

    def status(self):
        return {
            "available": True,
            "version": ProjectBlueprint.VERSION,
            "creates_structured_plans": True,
            "writes_source_code": False,
            "executes_code": False,
            "provides_preview": False,
            "deploys_projects": False,
        }
