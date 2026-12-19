import hashlib
from pathlib import Path

import pytest

from core.multi_file_change_engine import MultiFileChangeEngine
from core.project_workspace_manager import ProjectWorkspaceManager


def setup_engine(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    engine = MultiFileChangeEngine(manager)
    project = manager.create_project("customer-a", "Demo")
    return manager, engine, project


def test_create_multiple_files_in_nested_directories(tmp_path):
    _, engine, project = setup_engine(tmp_path)
    result = engine.apply_changes(project["project_id"], "customer-a", [
        {"action": "create", "path": "src/main.py", "content": "print('hello')"},
        {"action": "create", "path": "README.md", "content": "# Demo"},
    ])
    root = Path(project["workspace_path"])
    assert result["status"] == "APPLIED"
    assert (root / "src/main.py").read_text() == "print('hello')"
    assert (root / "README.md").read_text() == "# Demo"
    assert result["execution_performed"] is False


def test_update_and_delete_require_expected_hash(tmp_path):
    _, engine, project = setup_engine(tmp_path)
    root = Path(project["workspace_path"])
    target = root / "app.txt"
    target.write_text("before")
    digest = hashlib.sha256(b"before").hexdigest()
    result = engine.apply_changes(project["project_id"], "customer-a", [
        {"action": "update", "path": "app.txt", "content": "after", "expected_sha256": digest}
    ])
    assert result["status"] == "APPLIED"
    digest = hashlib.sha256(b"after").hexdigest()
    engine.apply_changes(project["project_id"], "customer-a", [
        {"action": "delete", "path": "app.txt", "expected_sha256": digest}
    ])
    assert not target.exists()


def test_customer_cannot_change_another_customers_project(tmp_path):
    _, engine, project = setup_engine(tmp_path)
    assert engine.apply_changes(project["project_id"], "customer-b", [
        {"action": "create", "path": "x.txt", "content": "no"}
    ]) is None


@pytest.mark.parametrize("path", ["../escape", "/tmp/outside", "a/../../b", "C:/escape", "a\\b"])
def test_path_traversal_is_rejected(tmp_path, path):
    _, engine, project = setup_engine(tmp_path)
    with pytest.raises(ValueError):
        engine.apply_changes(project["project_id"], "customer-a", [
            {"action": "create", "path": path, "content": "x"}
        ])


def test_duplicate_paths_and_metadata_edits_are_rejected(tmp_path):
    _, engine, project = setup_engine(tmp_path)
    with pytest.raises(ValueError):
        engine.apply_changes(project["project_id"], "customer-a", [
            {"action": "create", "path": "a.txt", "content": "1"},
            {"action": "create", "path": "a.txt", "content": "2"},
        ])
    with pytest.raises(ValueError):
        engine.apply_changes(project["project_id"], "customer-a", [
            {"action": "create", "path": "xyfuss-project.json", "content": "{}"},
        ])


def test_existing_file_requires_matching_hash(tmp_path):
    _, engine, project = setup_engine(tmp_path)
    Path(project["workspace_path"], "a.txt").write_text("old")
    with pytest.raises(ValueError):
        engine.apply_changes(project["project_id"], "customer-a", [
            {"action": "update", "path": "a.txt", "content": "new", "expected_sha256": "wrong"}
        ])


def test_symlink_parent_is_rejected(tmp_path):
    _, engine, project = setup_engine(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    Path(project["workspace_path"], "linked").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        engine.apply_changes(project["project_id"], "customer-a", [
            {"action": "create", "path": "linked/evil.txt", "content": "x"}
        ])


def test_limits_and_no_execution_claim(tmp_path):
    _, engine, project = setup_engine(tmp_path)
    with pytest.raises(ValueError):
        engine.apply_changes(project["project_id"], "customer-a", [
            {"action": "create", "path": "big.txt", "content": "x" * (engine.MAX_FILE_BYTES + 1)}
        ])
    assert engine.status()["executes_code"] is False
