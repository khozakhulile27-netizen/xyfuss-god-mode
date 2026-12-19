"""Isolated workspaces for projects created through XYFUSS User-Build mode.

This manager provisions directories and metadata only. It does not execute
project code, publish previews, or deploy applications.
"""
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path


class ProjectWorkspaceManager:
    """Create and resolve customer project directories under one trusted root."""

    VERSION = "0.1.0"
    VALID_STATUSES = {"active", "archived"}

    def __init__(self, root_path="data/user_projects", audit_log=None):
        requested_root = Path(root_path).expanduser()
        if requested_root.exists() and requested_root.is_symlink():
            raise ValueError("Project workspace root cannot be a symbolic link.")
        requested_root.mkdir(parents=True, exist_ok=True)
        if requested_root.is_symlink() or not requested_root.is_dir():
            raise ValueError("Project workspace root must be a real directory.")
        self.root_path = requested_root.resolve()
        self.audit_log = audit_log
        try:
            self.root_path.chmod(0o700)
        except OSError:
            # Some platforms do not support POSIX permission modes.
            pass

    @staticmethod
    def _required_text(value, label, limit=200):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(label + " is required.")
        value = value.strip()
        if len(value) > limit:
            raise ValueError(label + " exceeds the maximum length.")
        return value

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def _project_dir(self, project_id):
        project_id = self._required_text(project_id, "Project ID", 64)
        if not re.fullmatch(r"[a-f0-9]{32}", project_id):
            raise ValueError("Project ID is invalid.")
        candidate = self.root_path / project_id
        if candidate.is_symlink():
            raise ValueError("Project workspace cannot be a symbolic link.")
        resolved = candidate.resolve()
        try:
            resolved.relative_to(self.root_path)
        except ValueError as error:
            raise ValueError("Project workspace escaped the configured root.") from error
        return resolved

    @staticmethod
    def _write_metadata(project_dir, metadata):
        target = project_dir / "xyfuss-project.json"
        temporary = project_dir / (".xyfuss-project-" + uuid.uuid4().hex + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(metadata, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            os.replace(temporary, target)
        finally:
            if temporary.exists():
                temporary.unlink()

    def create_project(self, customer_id, name, description=""):
        """Provision a new private workspace and return its project record."""
        customer_id = self._required_text(customer_id, "Customer ID", 128)
        name = self._required_text(name, "Project name", 120)
        if not isinstance(description, str) or len(description) > 4000:
            raise ValueError("Project description must be text of at most 4000 characters.")
        project_id = uuid.uuid4().hex
        project_dir = self._project_dir(project_id)
        project_dir.mkdir(mode=0o700)
        now = self._now()
        record = {
            "project_id": project_id,
            "customer_id": customer_id,
            "name": name,
            "description": description.strip(),
            "mode": "user_build",
            "status": "active",
            "workspace_path": str(project_dir),
            "created_at": now,
            "updated_at": now,
        }
        try:
            try:
                project_dir.chmod(0o700)
            except OSError:
                pass
            self._write_metadata(project_dir, record)
        except Exception:
            # Do not leave a half-created project if metadata cannot be saved.
            import shutil
            shutil.rmtree(project_dir, ignore_errors=True)
            raise
        if self.audit_log is not None:
            self.audit_log.record(
                "User project workspace created",
                category="project_workspace",
                data={"project_id": project_id, "customer_id": customer_id},
            )
        return dict(record)

    def get_project(self, project_id, customer_id=None):
        """Return metadata only when the requested customer owns the project."""
        project_dir = self._project_dir(project_id)
        metadata_path = project_dir / "xyfuss-project.json"
        if metadata_path.is_symlink() or not metadata_path.is_file():
            return None
        try:
            with metadata_path.open("r", encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(record, dict) or record.get("project_id") != project_id:
            return None
        if customer_id is not None and record.get("customer_id") != str(customer_id).strip():
            return None
        # Recompute path from the trusted root; never trust a path stored in JSON.
        record["workspace_path"] = str(project_dir)
        return record

    def list_projects(self, customer_id):
        """List only projects belonging to the specified customer."""
        customer_id = self._required_text(customer_id, "Customer ID", 128)
        projects = []
        for child in self.root_path.iterdir():
            if child.is_symlink() or not child.is_dir():
                continue
            if not re.fullmatch(r"[a-f0-9]{32}", child.name):
                continue
            record = self.get_project(child.name, customer_id=customer_id)
            if record is not None:
                projects.append(record)
        return sorted(projects, key=lambda item: item.get("created_at", ""))

    def archive_project(self, project_id, customer_id):
        """Mark an owned project archived without deleting its source files."""
        record = self.get_project(project_id, customer_id=customer_id)
        if record is None:
            return None
        record["status"] = "archived"
        record["updated_at"] = self._now()
        project_dir = self._project_dir(project_id)
        self._write_metadata(project_dir, record)
        if self.audit_log is not None:
            self.audit_log.record(
                "User project workspace archived",
                category="project_workspace",
                data={"project_id": project_id, "customer_id": customer_id},
            )
        return record

    def status(self):
        count = sum(
            1 for child in self.root_path.iterdir()
            if not child.is_symlink() and child.is_dir()
            and re.fullmatch(r"[a-f0-9]{32}", child.name)
        )
        return {
            "version": self.VERSION,
            "root_path": str(self.root_path),
            "project_workspace_count": count,
            "execution_enabled": False,
            "preview_enabled": False,
            "deployment_enabled": False,
        }
