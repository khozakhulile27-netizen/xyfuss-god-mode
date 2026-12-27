import pytest

from core.funding_opportunity_intelligence import FundingOpportunityIntelligence


@pytest.fixture
def intelligence():
    return FundingOpportunityIntelligence()


@pytest.fixture
def eligible_call():
    return {
        "opportunity_id": "grant-001",
        "title": "AI Prototype Development Grant",
        "url": "https://funder.example.org/calls/ai-prototype",
        "application_url": "https://funder.example.org/apply",
        "source_type": "official_funder",
        "source_verification": "verified",
        "eligible_countries": ["South Africa", "Kenya"],
        "eligible_applicant_types": ["company", "research institution"],
        "geographic_scope": ["South Africa"],
        "sectors": ["artificial intelligence", "digital technology"],
        "supported_stages": ["prototype", "proof of concept"],
        "funding_type": "grant",
        "funding_amount": 500000,
        "currency": "ZAR",
        "deadline": "2027-03-31",
    }


def test_complete_strong_fit_is_shortlisted(intelligence, eligible_call):
    result = intelligence.assess(
        eligible_call,
        applicant_profile={
            "country": "South Africa",
            "applicant_type": "company",
            "stage": "prototype",
            "sectors": ["artificial intelligence", "software", "digital technology"],
        },
        as_of="2026-12-19",
    )

    assert result["status"] == "shortlist"
    assert result["score"] == 100
    assert result["eligibility"]["status"] == "eligible"
    assert result["source_assessment"]["verified_official_source"] is True


def test_missing_applicant_profile_facts_remain_unknown(intelligence, eligible_call):
    result = intelligence.assess(eligible_call, as_of="2026-12-19")

    assert result["status"] == "review"
    assert result["eligibility"]["status"] == "unknown"
    assert "applicant_country" in result["unknowns"]
    assert "applicant_type" in result["unknowns"]
    assert "applicant_type_not_eligible" not in result["blocking_reasons"]


def test_partial_applicant_profile_does_not_invent_legal_entity_type(
    intelligence, eligible_call
):
    result = intelligence.assess(
        eligible_call,
        applicant_profile={"country": "South Africa"},
        as_of="2026-12-19",
    )

    assert result["status"] == "review"
    assert result["eligibility"]["status"] == "unknown"
    assert "applicant_type" in result["unknowns"]
    assert "applicant_type_not_eligible" not in result["blocking_reasons"]


def test_explicit_unknown_profile_values_are_not_treated_as_mismatches(
    intelligence, eligible_call
):
    result = intelligence.assess(
        eligible_call,
        applicant_profile={
            "country": "unknown",
            "applicant_type": "not provided",
        },
        as_of="2026-12-19",
    )

    assert result["eligibility"]["status"] == "unknown"
    assert "applicant_country" in result["unknowns"]
    assert "applicant_type" in result["unknowns"]


def test_unknown_profile_does_not_receive_default_stage_or_geography_score(
    intelligence,
):
    result = intelligence.assess(
        {
            "title": "Technology support call",
            "url": "https://funder.example.org/call",
            "eligible_countries": ["South Africa"],
            "eligible_applicant_types": ["company"],
        },
        as_of="2026-12-19",
    )

    assert result["status"] == "review"
    assert result["score_components"]["geographic_fit"] == 0
    assert result["score_components"]["stage_fit"] == 0


def test_global_call_does_not_require_country_but_still_checks_applicant_type(
    intelligence, eligible_call
):
    eligible_call["eligible_countries"] = ["Global"]
    result = intelligence.assess(
        eligible_call,
        applicant_profile={"applicant_type": "company"},
        as_of="2026-12-19",
    )

    assert result["eligibility"]["status"] == "eligible"
    assert "applicant_country" not in result["unknowns"]


def test_unknown_eligibility_never_becomes_eligible(intelligence, eligible_call):
    eligible_call.pop("eligible_applicant_types")
    result = intelligence.assess(eligible_call, as_of="2026-12-19")

    assert result["status"] == "review"
    assert result["eligibility"]["status"] == "unknown"
    assert "eligible_applicant_types" in result["unknowns"]


def test_country_mismatch_is_blocked(intelligence, eligible_call):
    profile = {"country": "Brazil"}
    result = intelligence.assess(
        eligible_call, applicant_profile=profile, as_of="2026-12-19"
    )

    assert result["status"] == "hold"
    assert "applicant_country_not_eligible" in result["blocking_reasons"]


def test_applicant_type_mismatch_is_blocked(intelligence, eligible_call):
    profile = {"applicant_type": "individual"}
    result = intelligence.assess(
        eligible_call, applicant_profile=profile, as_of="2026-12-19"
    )

    assert result["status"] == "hold"
    assert "applicant_type_not_eligible" in result["blocking_reasons"]


def test_expired_deadline_is_blocked(intelligence, eligible_call):
    eligible_call["deadline"] = "2026-12-18"
    result = intelligence.assess(eligible_call, as_of="2026-12-19")

    assert result["status"] == "hold"
    assert "deadline_expired" in result["blocking_reasons"]


def test_unverified_or_non_official_source_requires_review(
    intelligence, eligible_call
):
    eligible_call["source_verification"] = "unverified"
    result = intelligence.assess(eligible_call, as_of="2026-12-19")

    assert result["status"] == "review"
    assert "official_source_not_verified" in result["warnings"]


def test_missing_deadline_requires_review(intelligence, eligible_call):
    eligible_call["deadline"] = None
    result = intelligence.assess(eligible_call, as_of="2026-12-19")

    assert result["status"] == "review"
    assert "deadline" in result["unknowns"]


def test_invalid_url_is_held(intelligence, eligible_call):
    eligible_call["url"] = "javascript:alert(1)"
    result = intelligence.assess(eligible_call, as_of="2026-12-19")

    assert result["status"] == "hold"
    assert "invalid_opportunity" in result["warnings"]


def test_rank_orders_shortlist_before_review_and_hold(
    intelligence, eligible_call
):
    review_call = dict(eligible_call, opportunity_id="grant-002")
    review_call["source_verification"] = "unverified"
    expired_call = dict(eligible_call, opportunity_id="grant-003")
    expired_call["deadline"] = "2026-12-18"

    ranked = intelligence.rank(
        [expired_call, review_call, eligible_call],
        applicant_profile={
            "country": "South Africa",
            "applicant_type": "company",
            "stage": "prototype",
            "sectors": ["artificial intelligence", "software", "digital technology"],
        },
        as_of="2026-12-19",
    )

    assert [item["status"] for item in ranked] == [
        "shortlist", "review", "hold"
    ]


def test_assessment_does_not_mutate_opportunity(intelligence, eligible_call):
    original = dict(eligible_call)
    intelligence.assess(eligible_call, as_of="2026-12-19")

    assert eligible_call == original


def test_non_dictionary_input_is_safely_held(intelligence):
    result = intelligence.assess(None, as_of="2026-12-19")

    assert result["status"] == "hold"
    assert "invalid_opportunity" in result["warnings"]


def test_global_call_accepts_country_without_false_exclusion(
    intelligence, eligible_call
):
    eligible_call["eligible_countries"] = ["Global"]
    eligible_call["geographic_scope"] = "Worldwide"

    result = intelligence.assess(
        eligible_call,
        applicant_profile={
            "applicant_type": "company",
            "sectors": ["artificial intelligence", "digital technology"],
        },
        as_of="2026-12-19",
    )

    assert result["eligibility"]["status"] == "eligible"
    assert result["status"] == "shortlist"


def test_status_reports_assessment_only_capabilities(intelligence):
    status = intelligence.status()
    assert status["status"] == "ready"
    assert status["mode"] == "structured_assessment_only"
    assert status["discovery_enabled"] is False
    assert status["source_verification_enabled"] is False
    assert status["application_submission_enabled"] is False
    assert status["external_actions_enabled"] is False
