import json
from pathlib import Path

import pytest

from core.project_intake import ProjectBlueprint, ProjectIntake
from core.project_workspace_manager import ProjectWorkspaceManager


def setup_intake(tmp_path):
    manager = ProjectWorkspaceManager(tmp_path / "workspaces")
    intake = ProjectIntake(manager)
    project = manager.create_project("customer-a", "School Manager", "Manage learners")
    return manager, intake, project


def test_create_and_retrieve_owner_scoped_blueprint(tmp_path):
    manager, intake, project = setup_intake(tmp_path)
    blueprint = intake.create_blueprint(
        project["project_id"], "customer-a",
        "Build a school management system for learner records and attendance.",
        target_users="Teachers and administrators",
        platform="web",
        constraints=["Must be simple to use"],
        requirements=["Register learners", "Record attendance"],
        acceptance_criteria=["A teacher can record daily attendance"],
    )

    saved = Path(project["workspace_path"]) / "xyfuss-blueprint.json"
    assert json.loads(saved.read_text(encoding="utf-8")) == blueprint
    assert blueprint["status"] == "PLANNED"
    assert blueprint["requirements"] == ["Register learners", "Record attendance"]
    assert intake.get_blueprint(project["project_id"], "customer-a") == blueprint
    assert intake.get_blueprint(project["project_id"], "customer-b") is None


def test_defaults_create_reviewable_requirements_and_criteria(tmp_path):
    _, intake, project = setup_intake(tmp_path)
    blueprint = intake.create_blueprint(
        project["project_id"], "customer-a", "Build an online store"
    )
    assert blueprint["requirements"]
    assert blueprint["acceptance_criteria"]
    assert [m["id"] for m in blueprint["milestones"]] == ["M1", "M2", "M3", "M4"]


@pytest.mark.parametrize("kwargs", [
    {"platform": "spaceship"},
    {"requirements": "not a list"},
    {"acceptance_criteria": [""]},
    {"constraints": ["x" * 501]},
])
def test_invalid_blueprint_details_are_rejected(tmp_path, kwargs):
    _, intake, project = setup_intake(tmp_path)
    with pytest.raises(ValueError):
        intake.create_blueprint(
            project["project_id"], "customer-a", "Build an application", **kwargs
        )


def test_archived_project_cannot_receive_new_blueprint(tmp_path):
    manager, intake, project = setup_intake(tmp_path)
    manager.archive_project(project["project_id"], "customer-a")
    assert intake.create_blueprint(
        project["project_id"], "customer-a", "Build an application"
    ) is None


def test_blueprint_does_not_claim_execution_or_deployment(tmp_path):
    _, intake, _ = setup_intake(tmp_path)
    status = intake.status()
    assert status["writes_source_code"] is False
    assert status["executes_code"] is False
    assert status["provides_preview"] is False
    assert status["deploys_projects"] is False


def test_symlinked_blueprint_is_rejected(tmp_path):
    _, intake, project = setup_intake(tmp_path)
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    link = Path(project["workspace_path"]) / "xyfuss-blueprint.json"
    link.symlink_to(outside)
    with pytest.raises(ValueError):
        intake.create_blueprint(project["project_id"], "customer-a", "Build an app")
