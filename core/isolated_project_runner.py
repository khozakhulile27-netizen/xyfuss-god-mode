"""Docker-backed isolated runner for untrusted project build/test commands.

Security model:
- Requires an explicitly configured, locally available image pinned by digest.
- Never pulls images, enables networking, mounts the Docker socket, or mounts
  paths outside the selected customer project.
- Uses a read-only container rootfs, non-root UID, dropped capabilities,
  no-new-privileges, resource limits, and a bounded wall-clock timeout.
- This is defense in depth, not a claim of perfect isolation from host/kernel
  vulnerabilities. Use a dedicated rootless Docker/Podman daemon or VM.
"""
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path, PurePosixPath


class IsolatedProjectRunner:
    VERSION = "0.1.0"
    IMAGE_PATTERN = re.compile(r"^[A-Za-z0-9./:_-]+@sha256:[a-f0-9]{64}$")
    MAX_TIMEOUT_SECONDS = 900
    MAX_OUTPUT_BYTES = 256 * 1024
    MAX_COMMAND_ITEMS = 64
    MAX_ARGUMENT_LENGTH = 4096

    def __init__(
        self,
        workspace_manager,
        image=None,
        container_cli=None,
        audit_log=None,
        popen_factory=None,
        clock=None,
    ):
        if workspace_manager is None:
            raise ValueError("A project workspace manager is required.")
        self.workspace_manager = workspace_manager
        self.image = (image or os.environ.get("XYFUSS_SANDBOX_IMAGE", "")).strip()
        self.container_cli = container_cli or shutil.which("docker")
        self.audit_log = audit_log
        self.popen_factory = popen_factory or subprocess.Popen
        self.clock = clock or time.monotonic
        self.last_run = None

    def _validate_image(self):
        if not self.IMAGE_PATTERN.fullmatch(self.image):
            raise ValueError(
                "Configure XYFUSS_SANDBOX_IMAGE with an image pinned by sha256 digest."
            )
        if not self.container_cli:
            raise RuntimeError("Docker CLI is unavailable; isolated execution is disabled.")

    def _workspace(self, project_id, customer_id):
        if not isinstance(project_id, str) or not re.fullmatch(r"[a-f0-9]{32}", project_id):
            raise ValueError("Project ID is invalid.")
        project = self.workspace_manager.get_project(project_id, customer_id=customer_id)
        if project is None or project.get("status") != "active":
            return None
        root = Path(project["workspace_path"])
        if root.is_symlink() or not root.is_dir():
            return None
        root = root.resolve()
        try:
            root.relative_to(self.workspace_manager.root_path.resolve())
        except ValueError:
            return None
        return root

    @staticmethod
    def _workdir(root, cwd):
        if cwd is None or cwd == ".":
            return root
        if not isinstance(cwd, str) or not cwd or "\x00" in cwd or "\\" in cwd:
            raise ValueError("Working directory must be a safe relative path.")
        relative = PurePosixPath(cwd)
        if relative.is_absolute() or any(part in {"", ".", ".."} for part in relative.parts):
            raise ValueError("Working directory must remain inside the project.")
        target = root.joinpath(*relative.parts)
        current = root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("Working directory cannot traverse symbolic links.")
        if not target.is_dir():
            raise ValueError("Working directory does not exist.")
        resolved = target.resolve()
        try:
            resolved.relative_to(root)
        except ValueError as error:
            raise ValueError("Working directory escaped the project.") from error
        return resolved

    @classmethod
    def _command(cls, command):
        if not isinstance(command, (list, tuple)) or not command:
            raise ValueError("Command must be a non-empty argument list.")
        if len(command) > cls.MAX_COMMAND_ITEMS:
            raise ValueError("Command contains too many arguments.")
        result = []
        for item in command:
            if not isinstance(item, str) or not item or "\x00" in item:
                raise ValueError("Every command argument must be non-empty text.")
            if len(item) > cls.MAX_ARGUMENT_LENGTH:
                raise ValueError("A command argument is too long.")
            result.append(item)
        return result

    def _container_command(self, root, workdir, command, name):
        container_workdir = "/workspace"
        if workdir != root:
            container_workdir += "/" + workdir.relative_to(root).as_posix()
        return [
            self.container_cli, "run", "--pull=never", "--rm",
            "--name", name,
            "--network=none",
            "--read-only",
            "--init",
            "--ipc=private",
            "--pids-limit=128",
            "--memory=512m",
            "--memory-swap=512m",
            "--cpus=1.0",
            "--ulimit", "nofile=1024:1024",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            "--user=" + str(os.getuid() if hasattr(os, "getuid") else 1000) + ":" + str(os.getgid() if hasattr(os, "getgid") else 1000),
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=64m",
            "--tmpfs", "/run:rw,noexec,nosuid,nodev,size=8m",
            "--mount", "type=bind,src=" + str(root) + ",dst=/workspace,rw",
            "--workdir", container_workdir,
            "--env", "HOME=/tmp",
            "--env", "TMPDIR=/tmp",
            self.image,
            *command,
        ]

    @staticmethod
    def _tail(file_handle, limit):
        file_handle.flush()
        file_handle.seek(0, os.SEEK_END)
        size = file_handle.tell()
        file_handle.seek(max(0, size - limit))
        data = file_handle.read(limit)
        return data.decode("utf-8", errors="replace"), size > limit

    def run(self, project_id, customer_id, command, *, cwd=".", timeout=120):
        if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= self.MAX_TIMEOUT_SECONDS:
            raise ValueError("Timeout must be between 1 and 900 seconds.")
        args = self._command(command)
        self._validate_image()
        root = self._workspace(project_id, customer_id)
        if root is None:
            return None
        workdir = self._workdir(root, cwd)

        # Verify that the exact digest is already present. Never auto-pull.
        inspect = subprocess.run(
            [self.container_cli, "image", "inspect", self.image],
            capture_output=True, text=True, timeout=15, shell=False, check=False,
        )
        if inspect.returncode != 0:
            raise RuntimeError("Pinned sandbox image is not available locally; automatic image pulls are disabled.")

        name = "xyfuss-run-" + uuid.uuid4().hex[:20]
        full_command = self._container_command(root, workdir, args, name)
        started = self.clock()
        started_wall = time.time()
        timed_out = False
        return_code = None
        execution_error = None
        with tempfile.TemporaryFile() as stdout_file, tempfile.TemporaryFile() as stderr_file:
            process = None
            try:
                process = self.popen_factory(
                    full_command,
                    stdin=subprocess.DEVNULL,
                    stdout=stdout_file,
                    stderr=stderr_file,
                    shell=False,
                    close_fds=True,
                )
                try:
                    return_code = process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    # Kill the named container even if the docker CLI itself
                    # is blocked waiting for it. Best-effort cleanup follows.
                    subprocess.run(
                        [self.container_cli, "kill", name],
                        capture_output=True, text=True, timeout=10,
                        shell=False, check=False,
                    )
                    try:
                        return_code = process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        return_code = process.wait(timeout=5)
            except OSError as error:
                execution_error = str(error)
            finally:
                if process is not None and process.poll() is None:
                    process.kill()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        pass
                if timed_out or execution_error:
                    subprocess.run(
                        [self.container_cli, "rm", "-f", name],
                        capture_output=True, text=True, timeout=10,
                        shell=False, check=False,
                    )
            stdout, stdout_truncated = self._tail(stdout_file, self.MAX_OUTPUT_BYTES)
            stderr, stderr_truncated = self._tail(stderr_file, self.MAX_OUTPUT_BYTES)

        finished_wall = time.time()
        result = {
            "project_id": project_id,
            "command": args,
            "working_directory": str(workdir.relative_to(root)) if workdir != root else ".",
            "image": self.image,
            "started_at": started_wall,
            "finished_at": finished_wall,
            "duration_seconds": round(max(0.0, self.clock() - started), 3),
            "return_code": return_code,
            "success": return_code == 0 and not timed_out and execution_error is None,
            "timed_out": timed_out,
            "timeout_seconds": timeout,
            "stdout": stdout,
            "stderr": stderr,
            "stdout_truncated": stdout_truncated,
            "stderr_truncated": stderr_truncated,
            "network_disabled": True,
            "project_mount_read_write": True,
            "container_root_read_only": True,
            "resource_limits": {"memory": "512m", "cpus": 1.0, "pids": 128},
            "execution_isolated_from_xyfuss_process": True,
            "os_level_isolation_guarantee": False,
        }
        if execution_error:
            result["execution_error"] = execution_error
        self.last_run = result
        if self.audit_log is not None:
            self.audit_log.record(
                "Isolated project command completed",
                category="project_execution",
                data={
                    "project_id": project_id,
                    "customer_id": str(customer_id).strip(),
                    "success": result["success"],
                    "timed_out": timed_out,
                    "return_code": return_code,
                    "image_digest": self.image.rsplit("@", 1)[-1],
                },
            )
        return result

    def status(self):
        return {
            "available": bool(self.container_cli and self.IMAGE_PATTERN.fullmatch(self.image)),
            "version": self.VERSION,
            "container_cli_available": bool(self.container_cli),
            "image_digest_pinned": bool(self.IMAGE_PATTERN.fullmatch(self.image)),
            "automatic_image_pull": False,
            "network_disabled": True,
            "resource_limits": {"memory": "512m", "cpus": 1.0, "pids": 128},
            "executes_untrusted_project_commands": True,
            "os_level_isolation_guarantee": False,
            "last_run": self.last_run,
        }
