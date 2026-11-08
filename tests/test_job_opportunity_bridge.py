import pytest

from core.job_opportunity_bridge import JobOpportunityBridge
from core.job_seeker_registry import JobSeekerRegistry


class FakeWorkHunter:
    candidates = [
        {
            "candidate_id": "work_123",
            "title": "Junior Data Assistant",
            "source": "Example Job Board",
            "url": "https://jobs.example.test/vacancy/123",
            "metadata": {"company": "Example Employer"},
        }
    ]


def make_seeker(registry):
    return registry.register_job_seeker(
        name="Test Candidate",
        email="candidate@example.com",
        location="South Africa",
        skills=["data entry"],
        job_types=["remote"],
        consent_to_data_processing=True,
    )


def test_bridge_tracks_discovery_without_claiming_verification(tmp_path):
    registry = JobSeekerRegistry(str(tmp_path / "employment.json"))
    seeker = make_seeker(registry)
    bridge = JobOpportunityBridge(registry, FakeWorkHunter())

    application = bridge.track_discovered_opportunity(
        seeker["job_seeker_id"], "work_123"
    )

    assert application["status"] == "discovered"
    assert application["employer"] == "Example Employer"
    assert application["role"] == "Junior Data Assistant"
    assert application["source_verified"] is False
    assert application["vacancy_url"].startswith("https://")


def test_bridge_requires_existing_discovery(tmp_path):
    registry = JobSeekerRegistry(str(tmp_path / "employment.json"))
    seeker = make_seeker(registry)
    bridge = JobOpportunityBridge(registry, FakeWorkHunter())

    with pytest.raises(ValueError, match="not found"):
        bridge.track_discovered_opportunity(seeker["job_seeker_id"], "missing")


def test_bridge_rejects_non_public_url(tmp_path):
    registry = JobSeekerRegistry(str(tmp_path / "employment.json"))
    seeker = make_seeker(registry)
    hunter = FakeWorkHunter()
    hunter.candidates = [dict(FakeWorkHunter.candidates[0], url="javascript:alert(1)")]
    bridge = JobOpportunityBridge(registry, hunter)

    with pytest.raises(ValueError, match="HTTP"):
        bridge.track_discovered_opportunity(seeker["job_seeker_id"], "work_123")


def test_bridge_respects_withdrawn_consent(tmp_path):
    registry = JobSeekerRegistry(str(tmp_path / "employment.json"))
    seeker = make_seeker(registry)
    registry.withdraw_consent(seeker["job_seeker_id"])
    bridge = JobOpportunityBridge(registry, FakeWorkHunter())

    with pytest.raises(ValueError, match="active"):
        bridge.track_discovered_opportunity(seeker["job_seeker_id"], "work_123")
