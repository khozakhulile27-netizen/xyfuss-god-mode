from pathlib import Path

import pytest

from core.multi_file_change_engine import MultiFileChangeEngine
from core.project_intake import ProjectIntake
from core.project_verification import ProjectVerificationEngine
from core.project_workspace_manager import ProjectWorkspaceManager
from core.web_app_scaffold import WebAppScaffoldBuilder


def setup_builder(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    intake = ProjectIntake(manager)
    changes = MultiFileChangeEngine(manager)
    builder = WebAppScaffoldBuilder(intake, changes)
    verifier = ProjectVerificationEngine(manager)
    project = manager.create_project("customer-a", "Community Directory", "A directory for local services.")
    intake.create_blueprint(project["project_id"], "customer-a", project["description"], platform="web")
    return manager, intake, builder, verifier, project


def test_scaffold_creates_a_complete_static_web_project(tmp_path):
    _, _, builder, verifier, project = setup_builder(tmp_path)
    built = builder.build(project["project_id"], "customer-a")
    assert built["status"] == "BUILT_NOT_TESTED"
    root = Path(project["workspace_path"])
    assert set(built["files_created"]) == {"index.html", "styles.css", "app.js", "README.md"}
    assert all((root / name).is_file() for name in built["files_created"])
    report = verifier.verify_web_scaffold(project["project_id"], "customer-a")
    assert report["status"] == "STATIC_CHECKS_PASSED"
    assert report["checks_failed"] == 0
    assert report["execution_performed"] is False


def test_scaffold_does_not_overwrite_existing_project_files(tmp_path):
    _, _, builder, _, project = setup_builder(tmp_path)
    root = Path(project["workspace_path"])
    (root / "index.html").write_text("user content", encoding="utf-8")
    with pytest.raises(ValueError):
        builder.build(project["project_id"], "customer-a")
    assert (root / "index.html").read_text(encoding="utf-8") == "user content"


def test_scaffold_and_verifier_enforce_customer_scope(tmp_path):
    _, _, builder, verifier, project = setup_builder(tmp_path)
    assert builder.build(project["project_id"], "customer-b") is None
    assert verifier.verify_web_scaffold(project["project_id"], "customer-b") is None


def test_scaffold_rejects_non_web_blueprint(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    intake = ProjectIntake(manager)
    builder = WebAppScaffoldBuilder(intake, MultiFileChangeEngine(manager))
    project = manager.create_project("customer-a", "Mobile App")
    intake.create_blueprint(project["project_id"], "customer-a", "Create a mobile app", platform="mobile")
    with pytest.raises(ValueError):
        builder.build(project["project_id"], "customer-a")


def test_verifier_detects_missing_or_modified_assets(tmp_path):
    _, _, builder, verifier, project = setup_builder(tmp_path)
    builder.build(project["project_id"], "customer-a")
    root = Path(project["workspace_path"])
    (root / "styles.css").unlink()
    report = verifier.verify_web_scaffold(project["project_id"], "customer-a")
    assert report["status"] == "STATIC_CHECKS_FAILED"
    assert report["checks_failed"] > 0


def test_verifier_reports_unknown_project_without_leaking_data(tmp_path):
    _, _, _, verifier, project = setup_builder(tmp_path)
    assert verifier.verify_web_scaffold("f" * 32, "customer-a") is None
