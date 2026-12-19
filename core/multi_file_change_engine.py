"""Bounded, owner-scoped multi-file changes with rollback.

This engine edits project files only. It never executes generated code.
"""
import hashlib
import os
import re
import uuid
from pathlib import Path, PurePosixPath


class MultiFileChangeEngine:
    VERSION = "0.1.0"
    MAX_FILES = 50
    MAX_FILE_BYTES = 2 * 1024 * 1024
    MAX_TOTAL_BYTES = 8 * 1024 * 1024

    def __init__(self, workspace_manager, audit_log=None):
        if workspace_manager is None:
            raise ValueError("A project workspace manager is required.")
        self.workspace_manager = workspace_manager
        self.audit_log = audit_log

    @staticmethod
    def _digest(data):
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def _relative_path(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Every operation needs a relative file path.")
        if len(value) > 500 or "\\" in value or "\x00" in value:
            raise ValueError("File path is invalid.")
        path = PurePosixPath(value)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            raise ValueError("File path must stay inside the project workspace.")
        if not path.parts or re.match(r"^[A-Za-z]:", value):
            raise ValueError("File path is invalid.")
        return path

    def _resolve_target(self, workspace, relative):
        current = workspace
        for part in relative.parts[:-1]:
            current = current / part
            if current.is_symlink():
                raise ValueError("Project paths cannot traverse symbolic links.")
            if current.exists() and not current.is_dir():
                raise ValueError("A parent path is not a directory.")
        target = current / relative.parts[-1]
        if target.is_symlink():
            raise ValueError("Project files cannot be symbolic links.")
        resolved_parent = current.resolve()
        try:
            resolved_parent.relative_to(workspace)
        except ValueError as error:
            raise ValueError("File path escaped the project workspace.") from error
        return target

    def apply_changes(self, project_id, customer_id, operations):
        project = self.workspace_manager.get_project(project_id, customer_id=customer_id)
        if project is None or project.get("status") != "active":
            return None
        workspace = Path(project["workspace_path"])
        if workspace.is_symlink() or not workspace.is_dir():
            raise ValueError("Project workspace is unavailable.")
        workspace = workspace.resolve()
        try:
            workspace.relative_to(self.workspace_manager.root_path.resolve())
        except ValueError as error:
            raise ValueError("Project workspace escaped its configured root.") from error
        if not isinstance(operations, (list, tuple)) or not operations:
            raise ValueError("At least one file operation is required.")
        if len(operations) > self.MAX_FILES:
            raise ValueError("Too many file operations in one change set.")

        planned = []
        seen = set()
        total_bytes = 0
        for operation in operations:
            if not isinstance(operation, dict):
                raise ValueError("Each file operation must be an object.")
            action = operation.get("action")
            if action not in {"create", "update", "delete"}:
                raise ValueError("File action must be create, update, or delete.")
            relative = self._relative_path(operation.get("path"))
            key = relative.as_posix()
            if key in seen or key == "xyfuss-project.json":
                raise ValueError("Duplicate paths and project metadata edits are not allowed.")
            seen.add(key)
            target = self._resolve_target(workspace, relative)
            exists = target.exists()
            before = target.read_bytes() if exists else None
            if exists and not target.is_file():
                raise ValueError("Only regular project files can be changed.")
            if action == "create" and exists:
                raise ValueError("Create target already exists: " + key)
            if action in {"update", "delete"}:
                expected = operation.get("expected_sha256")
                if not exists or not isinstance(expected, str) or expected != self._digest(before):
                    raise ValueError("Existing file hash mismatch for " + key)
            content = None
            if action in {"create", "update"}:
                value = operation.get("content")
                if not isinstance(value, str):
                    raise ValueError("Write operations require text content.")
                content = value.encode("utf-8")
                if len(content) > self.MAX_FILE_BYTES:
                    raise ValueError("A file exceeds the maximum size.")
                total_bytes += len(content)
            planned.append({
                "action": action, "path": key, "target": target,
                "before": before, "content": content,
            })
        if total_bytes > self.MAX_TOTAL_BYTES:
            raise ValueError("Change set exceeds the total content limit.")

        created_dirs = []
        committed = []
        change_id = uuid.uuid4().hex
        try:
            for item in planned:
                target = item["target"]
                missing = []
                parent = target.parent
                while parent != workspace and not parent.exists():
                    missing.append(parent)
                    parent = parent.parent
                for directory in reversed(missing):
                    directory.mkdir(mode=0o700)
                    created_dirs.append(directory)
                # Re-check immediately before touching the path.
                self._resolve_target(workspace, PurePosixPath(item["path"]))
                if item["action"] == "delete":
                    target.unlink()
                else:
                    temporary = target.parent / (".xyfuss-change-" + uuid.uuid4().hex + ".tmp")
                    try:
                        with temporary.open("xb") as handle:
                            handle.write(item["content"])
                        os.replace(temporary, target)
                    finally:
                        if temporary.exists():
                            temporary.unlink()
                committed.append(item)
        except Exception:
            for item in reversed(committed):
                target = item["target"]
                try:
                    if item["before"] is None:
                        if target.exists() and not target.is_symlink():
                            target.unlink()
                    else:
                        temporary = target.parent / (".xyfuss-rollback-" + uuid.uuid4().hex + ".tmp")
                        with temporary.open("xb") as handle:
                            handle.write(item["before"])
                        os.replace(temporary, target)
                except OSError:
                    # Preserve the original failure; callers must inspect the
                    # workspace if the operating system prevents rollback.
                    pass
            for directory in reversed(created_dirs):
                try:
                    directory.rmdir()
                except OSError:
                    pass
            raise

        result = {
            "change_id": change_id,
            "project_id": project_id,
            "status": "APPLIED",
            "files_changed": len(planned),
            "operations": [{"action": item["action"], "path": item["path"]} for item in planned],
            "execution_performed": False,
        }
        if self.audit_log is not None:
            self.audit_log.record(
                "User project file changes applied",
                category="project_file_change",
                data={"project_id": project_id, "customer_id": customer_id,
                      "change_id": change_id, "files_changed": len(planned)},
            )
        return result

    def status(self):
        return {
            "available": True,
            "version": self.VERSION,
            "max_files_per_change": self.MAX_FILES,
            "max_file_bytes": self.MAX_FILE_BYTES,
            "max_total_bytes": self.MAX_TOTAL_BYTES,
            "supports_rollback": True,
            "executes_code": False,
        }
