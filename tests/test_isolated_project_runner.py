import re
import subprocess
from pathlib import Path

import pytest

from core.project_workspace_manager import ProjectWorkspaceManager
from core.isolated_project_runner import IsolatedProjectRunner


IMAGE = "registry.example/xyfuss-runner@sha256:" + "a" * 64


class FakeProcess:
    def __init__(self, command, **kwargs):
        self.command = command
        self.kwargs = kwargs
        self.returncode = 0
        self.killed = False

    def wait(self, timeout=None):
        return self.returncode

    def poll(self):
        return self.returncode

    def kill(self):
        self.killed = True
        self.returncode = -9


def setup_runner(tmp_path, **kwargs):
    manager = ProjectWorkspaceManager(tmp_path / "projects")
    project = manager.create_project("owner-1", "Runner test")
    calls = []

    def fake_run(command, **options):
        calls.append((command, options))
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")
    fake_run.calls = calls

    processes = []

    def popen(command, **options):
        process = FakeProcess(command, **options)
        processes.append(process)
        return process

    runner = IsolatedProjectRunner(
        manager, image=IMAGE, container_cli="/usr/bin/docker",
        popen_factory=popen, **kwargs
    )
    runner._inspect_image = lambda: None
    return manager, project, runner, calls, processes, fake_run


def test_container_command_has_strict_isolation_flags(tmp_path):
    _, project, runner, _, _, _ = setup_runner(tmp_path)
    root = Path(project["workspace_path"])
    command = runner._container_command(root, root, ["python", "-m", "pytest"], "xyfuss-run-test")
    assert "--network=none" in command
    assert "--read-only" in command
    assert "--cap-drop=ALL" in command
    assert "--security-opt=no-new-privileges:true" in command
    assert "--memory=512m" in command
    assert "--cpus=1.0" in command
    assert "--pids-limit=128" in command
    assert "--pull=never" in command
    assert "--user=" + str(__import__("os").getuid()) + ":" + str(__import__("os").getgid()) in command
    assert "type=bind,src=" + str(root) + ",dst=/workspace,rw" in command


def test_image_must_be_pinned_by_digest(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "projects")
    with pytest.raises(ValueError):
        IsolatedProjectRunner(manager, image="python:3.12", container_cli="docker")._validate_image()


def test_command_must_be_an_argument_list(tmp_path):
    _, project, runner, _, _, _ = setup_runner(tmp_path)
    with pytest.raises(ValueError):
        runner._command("python -c 'print(1)'")
    with pytest.raises(ValueError):
        runner._command(["python", "x\x00y"])


def test_workdir_rejects_traversal_and_symlinks(tmp_path):
    _, project, runner, _, _, _ = setup_runner(tmp_path)
    root = Path(project["workspace_path"])
    with pytest.raises(ValueError):
        runner._workdir(root, "../")
    (root / "link").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError):
        runner._workdir(root, "link")


def test_run_uses_pinned_image_and_owner_scoped_workspace(tmp_path, monkeypatch):
    _, project, runner, _, processes, fake_run = setup_runner(tmp_path)
    monkeypatch.setattr("core.isolated_project_runner.subprocess.run", fake_run)
    result = runner.run(project["project_id"], "owner-1", ["python", "--version"])
    assert result["success"] is True
    assert result["network_disabled"] is True
    assert result["os_level_isolation_guarantee"] is False
    assert processes[0].command[-2:] == [IMAGE, "python", "--version"]
    assert runner.run(project["project_id"], "other-owner", ["true"]) is None


def test_timeout_kills_container_and_cli(tmp_path, monkeypatch):
    _, project, runner, _, processes, fake_run = setup_runner(tmp_path)
    class TimeoutProcess(FakeProcess):
        def wait(self, timeout=None):
            if timeout == 10:
                return 0
            if timeout == 120:
                raise subprocess.TimeoutExpired("docker", timeout)
            return 0
    def popen(command, **kwargs):
        process = TimeoutProcess(command, **kwargs)
        processes.append(process)
        return process
    runner.popen_factory = popen
    monkeypatch.setattr("core.isolated_project_runner.subprocess.run", fake_run)
    result = runner.run(project["project_id"], "owner-1", ["python", "-c", "pass"])
    assert result["timed_out"] is True
    assert any(call[0][1] == "kill" for call in fake_run.calls)
    assert any(call[0][1] == "rm" for call in fake_run.calls)


def test_timeout_range_is_enforced(tmp_path):
    _, project, runner, _, _, _ = setup_runner(tmp_path)
    with pytest.raises(ValueError):
        runner.run(project["project_id"], "owner-1", ["true"], timeout=3600)
