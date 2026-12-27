import json
import copy

import pytest

from core.job_seeker_registry import JobSeekerRegistry


def make_registry(tmp_path):
    return JobSeekerRegistry(str(tmp_path / "employment.json"))


def make_seeker(registry):
    return registry.register_job_seeker(
        name="Test Candidate",
        email="candidate@example.com",
        location="Malalane, Mpumalanga",
        skills=["Python", "Data cleaning"],
        job_types=["remote", "contract"],
        consent_to_data_processing=True,
    )


def test_registration_requires_explicit_consent(tmp_path):
    registry = make_registry(tmp_path)
    with pytest.raises(ValueError, match="consent"):
        registry.register_job_seeker(
            "Candidate", "candidate@example.com", "South Africa",
            ["Python"], ["remote"], consent_to_data_processing=False,
        )
    assert registry.list_job_seekers() == []


def test_register_and_persist_job_seeker(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    loaded = make_registry(tmp_path)
    assert loaded.get_job_seeker(seeker["job_seeker_id"])["skills"] == [
        "data cleaning", "python"
    ]


def test_duplicate_vacancy_is_not_added_twice(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    first = registry.add_application(seeker["job_seeker_id"], "vac-1", "Employer", "Analyst")
    second = registry.add_application(seeker["job_seeker_id"], "vac-1", "Employer", "Analyst")
    assert first["application_id"] == second["application_id"]
    assert len(registry.list_applications()) == 1


def test_submission_requires_candidate_approval(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    app = registry.add_application(seeker["job_seeker_id"], "vac-2", "Employer", "Analyst")
    with pytest.raises(ValueError, match="explicitly approve"):
        registry.update_application_status(app["application_id"], "submitted")
    submitted = registry.update_application_status(
        app["application_id"], "submitted", seeker_approved=True
    )
    assert submitted["status"] == "submitted"


def test_consent_withdrawal_blocks_new_applications_and_updates(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    app = registry.add_application(seeker["job_seeker_id"], "vac-3", "Employer", "Analyst")
    registry.withdraw_consent(seeker["job_seeker_id"])
    with pytest.raises(ValueError, match="active"):
        registry.add_application(seeker["job_seeker_id"], "vac-4", "Employer", "Analyst")
    with pytest.raises(ValueError, match="consent"):
        registry.update_application_status(app["application_id"], "interview")


def test_placement_requires_employer_confirmation_agreement_and_evidence(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    app = registry.add_application(seeker["job_seeker_id"], "vac-5", "Employer", "Analyst")
    registry.update_application_status(app["application_id"], "offer")
    with pytest.raises(ValueError, match="confirmation"):
        registry.confirm_placement(
            app["application_id"], employer_confirmed=False,
            employer_fee_agreed=True, evidence_reference="offer-letter",
            fee_amount=2000,
        )
    placement = registry.confirm_placement(
        app["application_id"], employer_confirmed=True,
        employer_fee_agreed=True, evidence_reference="employer-confirmation-123",
        fee_amount=2000,
    )
    assert placement["payer"] == "employer"
    assert placement["job_seeker_fee"] == 0
    assert placement["payment_status"] == "agreed_unpaid"


def test_placement_requires_offer_or_hired_status(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    app = registry.add_application(seeker["job_seeker_id"], "vac-6", "Employer", "Analyst")
    with pytest.raises(ValueError, match="offer or hired"):
        registry.confirm_placement(
            app["application_id"], employer_confirmed=True,
            employer_fee_agreed=True, evidence_reference="evidence", fee_amount=1000,
        )


def test_status_update_rolls_back_history_when_persistence_fails(tmp_path, monkeypatch):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    app = registry.add_application(seeker["job_seeker_id"], "vac-rollback", "Employer", "Analyst")
    before = copy.deepcopy(registry.list_applications()[0]["status_history"])

    def fail_save():
        raise OSError("disk unavailable")

    monkeypatch.setattr(registry, "save", fail_save)
    with pytest.raises(OSError, match="disk unavailable"):
        registry.update_application_status(app["application_id"], "interview")

    restored = registry.applications[app["application_id"]]
    assert restored["status"] == "discovered"
    assert restored["status_history"] == before


def test_non_finite_employer_fee_is_rejected(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    app = registry.add_application(seeker["job_seeker_id"], "vac-nan", "Employer", "Analyst")
    registry.update_application_status(app["application_id"], "offer")
    with pytest.raises(ValueError, match="finite amount"):
        registry.confirm_placement(
            app["application_id"], employer_confirmed=True,
            employer_fee_agreed=True, evidence_reference="owner-reported",
            fee_amount=float("nan"),
        )


def test_corrupt_store_is_not_overwritten(tmp_path):
    path = tmp_path / "employment.json"
    path.write_text("{broken", encoding="utf-8")
    registry = JobSeekerRegistry(str(path))
    with pytest.raises(RuntimeError, match="refusing to overwrite"):
        registry.register_job_seeker(
            "Candidate", "candidate@example.com", "South Africa",
            ["Python"], ["remote"], consent_to_data_processing=True,
        )
    assert path.read_text(encoding="utf-8") == "{broken"


def test_status_reports_aggregate_counts_without_personal_data(tmp_path):
    registry = make_registry(tmp_path)
    seeker = make_seeker(registry)
    registry.add_application(seeker["job_seeker_id"], "vac-status", "Employer", "Analyst")

    status = registry.status()
    assert status["status"] == "ready"
    assert status["job_seeker_count"] == 1
    assert status["active_consent_count"] == 1
    assert status["application_count"] == 1
    assert status["placement_count"] == 0
    assert "candidate@example.com" not in str(status)
    assert "Test Candidate" not in str(status)
