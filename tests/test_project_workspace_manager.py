import json
from pathlib import Path

import pytest

from core.project_workspace_manager import ProjectWorkspaceManager


def test_create_project_provisions_isolated_workspace(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    project = manager.create_project("customer-a", "School Manager", "Manage learners")

    workspace = Path(project["workspace_path"])
    assert workspace.is_dir()
    assert workspace.parent == manager.root_path
    assert project["mode"] == "user_build"
    assert project["status"] == "active"
    assert json.loads((workspace / "xyfuss-project.json").read_text())["project_id"] == project["project_id"]


def test_customer_can_only_list_and_read_own_projects(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    first = manager.create_project("customer-a", "A")
    manager.create_project("customer-b", "B")

    assert [item["project_id"] for item in manager.list_projects("customer-a")] == [first["project_id"]]
    assert manager.get_project(first["project_id"], customer_id="customer-b") is None


def test_archive_marks_project_without_deleting_files(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    project = manager.create_project("customer-a", "Portfolio")
    source = Path(project["workspace_path"]) / "app.py"
    source.write_text("print('hello')", encoding="utf-8")

    archived = manager.archive_project(project["project_id"], "customer-a")

    assert archived["status"] == "archived"
    assert source.read_text(encoding="utf-8") == "print('hello')"


@pytest.mark.parametrize("project_id", ["../escape", "/tmp/outside", "not-a-project-id"])
def test_invalid_project_ids_are_rejected(tmp_path, project_id):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    with pytest.raises(ValueError):
        manager.get_project(project_id)


def test_symlinked_project_workspace_is_rejected(tmp_path):
    root = tmp_path / "workspaces"
    manager = ProjectWorkspaceManager(root)
    outside = tmp_path / "outside"
    outside.mkdir()
    link = root / ("a" * 32)
    link.symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError):
        manager.get_project("a" * 32)


def test_input_validation(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    with pytest.raises(ValueError):
        manager.create_project("", "App")
    with pytest.raises(ValueError):
        manager.create_project("customer", " ")


def test_status_does_not_claim_execution_features(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    status = manager.status()
    assert status["execution_enabled"] is False
    assert status["preview_enabled"] is False
    assert status["deployment_enabled"] is False
