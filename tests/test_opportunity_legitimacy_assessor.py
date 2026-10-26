import pytest

from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor


@pytest.fixture
def assessor():
    return OpportunityLegitimacyAssessor()


@pytest.fixture
def valid_candidate():
    return {
        "source": "Example public job board",
        "url": "https://example.com/jobs/123",
        "evidence": [
            {
                "verification": "verified",
                "confidence": "HIGH",
            }
        ],
        "metadata": {
            "application_mode": "website",
            "availability_status": "open",
        },
    }


def test_invalid_candidate_is_held(assessor):
    result = assessor.assess(None)

    assert result["status"] == "hold"
    assert result["risk_level"] == "high"
    assert result["recommendation"] == "hold"
    assert "invalid_candidate" in result["warning_signals"]


@pytest.mark.parametrize(
    ("field", "warning"),
    [
        ("source", "missing_source"),
        ("url", "missing_url"),
    ],
)
def test_missing_source_or_url_is_held(
    assessor, valid_candidate, field, warning
):
    valid_candidate[field] = ""

    result = assessor.assess(valid_candidate)

    assert result["status"] == "hold"
    assert result["recommendation"] == "hold"
    assert warning in result["warning_signals"]


def test_missing_evidence_is_held(assessor, valid_candidate):
    valid_candidate["evidence"] = []

    result = assessor.assess(valid_candidate)

    assert result["status"] == "hold"
    assert result["recommendation"] == "hold"
    assert "no_supporting_evidence" in result["warning_signals"]


def test_unverified_evidence_requires_human_review(
    assessor, valid_candidate
):
    valid_candidate["evidence"] = [
        {"verification": "unverified", "confidence": "MEDIUM"}
    ]

    result = assessor.assess(valid_candidate)

    assert result["status"] == "review"
    assert result["risk_level"] == "medium"
    assert result["recommendation"] == "human_review"
    assert (
        "independent verification of the opportunity"
        in result["required_checks"]
    )


def test_rejected_evidence_is_held(assessor, valid_candidate):
    valid_candidate["evidence"] = [
        {"verification": "rejected", "confidence": "HIGH"}
    ]

    result = assessor.assess(valid_candidate)

    assert result["status"] == "hold"
    assert result["risk_level"] == "high"
    assert result["recommendation"] == "hold"
    assert "rejected_verification" in result["warning_signals"]


@pytest.mark.parametrize("availability", ["closed", "expired"])
def test_closed_or_expired_listing_is_held(
    assessor, valid_candidate, availability
):
    valid_candidate["metadata"]["availability_status"] = availability

    result = assessor.assess(valid_candidate)

    assert result["status"] == "hold"
    assert result["risk_level"] == "high"
    assert result["recommendation"] == "hold"
    assert f"opportunity_{availability}" in result["warning_signals"]


def test_verified_evidence_still_requires_separate_approval(
    assessor, valid_candidate
):
    result = assessor.assess(valid_candidate)

    assert result["status"] == "pass"
    assert result["risk_level"] == "low"
    assert result["recommendation"] == "approval_required"
    assert result["confidence"] == "HIGH"
    assert "warning_signals" in result
    assert "required_checks" in result


def test_rejected_evidence_overrides_verified_evidence(
    assessor, valid_candidate
):
    valid_candidate["evidence"] = [
        {"verification": "verified", "confidence": "HIGH"},
        {"verification": "rejected", "confidence": "HIGH"},
    ]

    result = assessor.assess(valid_candidate)

    assert result["status"] == "hold"
    assert result["recommendation"] == "hold"
    assert "rejected_verification" in result["warning_signals"]


@pytest.mark.parametrize(
    "availability",
    ["CLOSED", "Expired", " expired "],
)
def test_closed_or_expired_status_is_case_and_space_insensitive(
    assessor, valid_candidate, availability
):
    valid_candidate["metadata"]["availability_status"] = availability

    result = assessor.assess(valid_candidate)

    assert result["status"] == "hold"
    assert result["recommendation"] == "hold"
    assert any(
        signal in result["warning_signals"]
        for signal in ("opportunity_closed", "opportunity_expired")
    )
