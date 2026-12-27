from pathlib import Path

import pytest

from core.multi_file_change_engine import MultiFileChangeEngine
from core.project_intake import ProjectIntake
from core.project_verification import ProjectVerificationEngine
from core.project_workspace_manager import ProjectWorkspaceManager
from core.project_preview_runtime import ProjectPreviewRuntime
from core.web_app_scaffold import WebAppScaffoldBuilder


class FakeProcess:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.returncode = None
        self.terminated = False

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = 0

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        self.returncode = -9


def setup_runtime(tmp_path, readiness=lambda process, port: True):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    intake = ProjectIntake(manager)
    changes = MultiFileChangeEngine(manager)
    verifier = ProjectVerificationEngine(manager)
    builder = WebAppScaffoldBuilder(intake, changes)
    project = manager.create_project("customer-a", "Preview Demo", "Static preview test")
    intake.create_blueprint(project["project_id"], "customer-a", project["description"], platform="web")
    builder.build(project["project_id"], "customer-a")
    processes = []

    def popen(*args, **kwargs):
        process = FakeProcess(*args, **kwargs)
        processes.append(process)
        return process

    runtime = ProjectPreviewRuntime(
        manager, verifier, preview_root=tmp_path / "previews",
        popen_factory=popen, port_allocator=lambda: 18765,
        readiness_check=readiness,
    )
    return runtime, project, processes


def test_start_preview_serves_only_static_assets_on_loopback(tmp_path):
    runtime, project, processes = setup_runtime(tmp_path)
    result = runtime.start_preview(project["project_id"], "customer-a")
    assert result["status"] == "running"
    assert result["url"] == "http://127.0.0.1:18765/"
    assert result["serves_static_files_only"] is True
    assert result["project_code_executed"] is False
    command = processes[0].args[0]
    assert command[command.index("--bind") + 1] == "127.0.0.1"
    assert command[command.index("--directory") + 1].endswith(project["project_id"])


def test_preview_requires_successful_static_verification(tmp_path):
    runtime, project, _ = setup_runtime(tmp_path)
    root = Path(project["workspace_path"])
    (root / "styles.css").unlink()
    result = runtime.start_preview(project["project_id"], "customer-a")
    assert result["status"] == "verification_required"


def test_preview_is_customer_scoped_and_can_be_stopped(tmp_path):
    runtime, project, processes = setup_runtime(tmp_path)
    assert runtime.start_preview(project["project_id"], "customer-b") is None
    runtime.start_preview(project["project_id"], "customer-a")
    assert runtime.status(project["project_id"], "customer-b") is None
    stopped = runtime.stop_preview(project["project_id"], "customer-a")
    assert stopped["status"] == "stopped"
    assert processes[0].terminated is True
    assert not (tmp_path / "previews" / project["project_id"]).exists()


def test_preview_start_failure_cleans_staging_directory(tmp_path):
    runtime, project, _ = setup_runtime(tmp_path, readiness=lambda process, port: False)
    with pytest.raises(RuntimeError):
        runtime.start_preview(project["project_id"], "customer-a")
    assert not (tmp_path / "previews" / project["project_id"]).exists()


def test_preview_refuses_symlinked_static_asset(tmp_path):
    runtime, project, _ = setup_runtime(tmp_path)
    root = Path(project["workspace_path"])
    css = root / "styles.css"
    css.unlink()
    outside = tmp_path / "outside.css"
    outside.write_text("body {}", encoding="utf-8")
    css.symlink_to(outside)
    with pytest.raises(ValueError):
        runtime.start_preview(project["project_id"], "customer-a")


def test_preview_lifetime_is_bounded(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    verifier = ProjectVerificationEngine(manager)
    with pytest.raises(ValueError):
        ProjectPreviewRuntime(manager, verifier, max_lifetime_seconds=3600)
