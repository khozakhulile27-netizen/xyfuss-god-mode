"""Loopback-only static preview lifecycle for verified XYFUSS web scaffolds.

This is NOT an OS/container sandbox. It never runs project-supplied code:
it serves a whitelist of static assets using Python's standard HTTP server,
bound to 127.0.0.1 only. Do not expose it to untrusted networks.
"""
import atexit
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
import re


class ProjectPreviewRuntime:
    VERSION = "0.1.0"
    STATIC_FILES = ("index.html", "styles.css", "app.js")
    MAX_LIFETIME_SECONDS = 1800

    def __init__(
        self,
        workspace_manager,
        verification_engine,
        preview_root="data/user_previews",
        audit_log=None,
        popen_factory=None,
        port_allocator=None,
        readiness_check=None,
        max_lifetime_seconds=MAX_LIFETIME_SECONDS,
    ):
        if workspace_manager is None or verification_engine is None:
            raise ValueError("Workspace manager and verification engine are required.")
        if not isinstance(max_lifetime_seconds, int) or not 30 <= max_lifetime_seconds <= self.MAX_LIFETIME_SECONDS:
            raise ValueError("Preview lifetime must be between 30 and 1800 seconds.")
        self.workspace_manager = workspace_manager
        self.verification_engine = verification_engine
        self.audit_log = audit_log
        self.preview_root = Path(preview_root).expanduser()
        self.popen_factory = popen_factory or subprocess.Popen
        self.port_allocator = port_allocator or self._free_port
        self.readiness_check = readiness_check or self._wait_until_ready
        self.max_lifetime_seconds = max_lifetime_seconds
        self._sessions = {}
        atexit.register(self.stop_all)

    @staticmethod
    def _valid_project_id(project_id):
        return isinstance(project_id, str) and re.fullmatch(r"[a-f0-9]{32}", project_id) is not None

    @staticmethod
    def _free_port():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            return sock.getsockname()[1]

    @staticmethod
    def _wait_until_ready(process, port, timeout=3.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if process.poll() is not None:
                return False
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.15):
                    return True
            except OSError:
                time.sleep(0.05)
        return False

    def _owned_workspace(self, project_id, customer_id, active=True):
        if not self._valid_project_id(project_id):
            return None
        project = self.workspace_manager.get_project(project_id, customer_id=customer_id)
        if project is None or (active and project.get("status") != "active"):
            return None
        workspace = Path(project["workspace_path"])
        if workspace.is_symlink() or not workspace.is_dir():
            return None
        workspace = workspace.resolve()
        try:
            workspace.relative_to(self.workspace_manager.root_path.resolve())
        except ValueError:
            return None
        return workspace

    def _prepare_static_root(self, project_id, workspace):
        if self.preview_root.exists() and self.preview_root.is_symlink():
            raise ValueError("Preview root cannot be a symbolic link.")
        self.preview_root.mkdir(parents=True, exist_ok=True)
        if self.preview_root.is_symlink() or not self.preview_root.is_dir():
            raise ValueError("Preview root must be a real directory.")
        root = self.preview_root.resolve()
        target = root / project_id
        if target.is_symlink():
            raise ValueError("Preview project directory cannot be a symbolic link.")
        if target.exists():
            if not target.is_dir():
                raise ValueError("Preview project path is not a directory.")
            for child in target.iterdir():
                if child.name not in self.STATIC_FILES or child.is_symlink() or not child.is_file():
                    raise ValueError("Preview directory contains an unexpected file.")
                child.unlink()
        else:
            target.mkdir(mode=0o700)
        try:
            target.resolve().relative_to(root)
        except ValueError as error:
            raise ValueError("Preview directory escaped its configured root.") from error

        for name in self.STATIC_FILES:
            source = workspace / name
            if source.is_symlink() or not source.is_file():
                raise ValueError("Verified static asset is missing or unsafe: " + name)
            data = source.read_bytes()
            destination = target / name
            temporary = target / (".xyfuss-" + name + ".tmp")
            try:
                with temporary.open("xb") as handle:
                    handle.write(data)
                os.replace(temporary, destination)
            finally:
                if temporary.exists():
                    temporary.unlink()
        try:
            target.chmod(0o700)
        except OSError:
            pass
        return target

    def start_preview(self, project_id, customer_id):
        if not self._valid_project_id(project_id):
            raise ValueError("Project ID is invalid.")
        workspace = self._owned_workspace(project_id, customer_id)
        if workspace is None:
            return None

        # Reject symbolic links before static verification: Path.is_file() follows
        # symlinks, so the verifier alone must not decide whether an asset is safe.
        for asset_name in self.STATIC_FILES:
            asset = workspace / asset_name
            if asset.is_symlink():
                raise ValueError("Verified static asset cannot be a symbolic link: " + asset_name)

        existing = self._sessions.get(project_id)
        if existing and existing["customer_id"] == str(customer_id).strip():
            if existing["process"].poll() is None and time.monotonic() < existing["expires_at"]:
                return self._public_session(project_id, existing, "already_running")
            self.stop_preview(project_id, customer_id)

        report = self.verification_engine.verify_web_scaffold(project_id, customer_id)
        if not isinstance(report, dict) or report.get("project_id") != project_id or report.get("status") != "STATIC_CHECKS_PASSED":
            return {
                "status": "verification_required",
                "project_id": project_id,
                "reason": "A passing static scaffold verification is required before preview.",
            }

        static_root = self._prepare_static_root(project_id, workspace)
        port = int(self.port_allocator())
        if not 1024 <= port <= 65535:
            raise ValueError("Preview port allocator returned an invalid port.")

        command = [
            sys.executable, "-I", "-m", "http.server", str(port),
            "--bind", "127.0.0.1", "--directory", str(static_root),
        ]
        process = None
        try:
            process = self.popen_factory(
                command,
                cwd=str(static_root),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
                close_fds=True,
                start_new_session=(os.name == "posix"),
            )
            if not self.readiness_check(process, port):
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=2)
                raise RuntimeError("Static preview server did not become ready.")
        except Exception:
            self._remove_static_root(static_root)
            raise

        now = time.monotonic()
        session = {
            "project_id": project_id,
            "customer_id": str(customer_id).strip(),
            "port": port,
            "process": process,
            "started_at_monotonic": now,
            "expires_at": now + self.max_lifetime_seconds,
            "static_root": static_root,
        }
        self._sessions[project_id] = session
        if self.audit_log is not None:
            self.audit_log.record(
                "Local static project preview started",
                category="project_preview",
                data={"project_id": project_id, "customer_id": str(customer_id).strip(),
                      "port": port, "bind": "127.0.0.1"},
            )
        return self._public_session(project_id, session, "running")

    @staticmethod
    def _public_session(project_id, session, status):
        remaining = max(0, int(session["expires_at"] - time.monotonic()))
        return {
            "status": status,
            "project_id": project_id,
            "url": "http://127.0.0.1:" + str(session["port"]) + "/",
            "bind_address": "127.0.0.1",
            "remaining_seconds": remaining,
            "serves_static_files_only": True,
            "project_code_executed": False,
            "publicly_accessible": False,
        }

    @staticmethod
    def _remove_static_root(path):
        path = Path(path)
        if path.is_symlink() or not path.exists() or not path.is_dir():
            return
        for child in path.iterdir():
            if child.name in ProjectPreviewRuntime.STATIC_FILES and child.is_file() and not child.is_symlink():
                child.unlink()
        try:
            path.rmdir()
        except OSError:
            pass

    def stop_preview(self, project_id, customer_id):
        session = self._sessions.get(project_id)
        if session is None or session["customer_id"] != str(customer_id).strip():
            return None
        self._sessions.pop(project_id, None)
        process = session["process"]
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
        self._remove_static_root(session["static_root"])
        if self.audit_log is not None:
            self.audit_log.record(
                "Local static project preview stopped",
                category="project_preview",
                data={"project_id": project_id, "customer_id": str(customer_id).strip()},
            )
        return {"status": "stopped", "project_id": project_id, "project_code_executed": False}

    def status(self, project_id=None, customer_id=None):
        if project_id is not None:
            session = self._sessions.get(project_id)
            if session is None or session["customer_id"] != str(customer_id).strip():
                return None
            if session["process"].poll() is not None:
                self._sessions.pop(project_id, None)
                self._remove_static_root(session["static_root"])
                return {"status": "exited", "project_id": project_id}
            if time.monotonic() >= session["expires_at"]:
                self.stop_preview(project_id, customer_id)
                return {"status": "expired", "project_id": project_id}
            return self._public_session(project_id, session, "running")
        return {
            "available": True,
            "version": self.VERSION,
            "active_previews": len(self._sessions),
            "bind_address": "127.0.0.1",
            "serves_static_files_only": True,
            "executes_project_code": False,
            "os_level_sandbox": False,
            "maximum_lifetime_seconds": self.max_lifetime_seconds,
        }

    def stop_all(self):
        for project_id, session in list(self._sessions.items()):
            self.stop_preview(project_id, session["customer_id"])
