from core.no_matric_opportunity_engine import NoMatricOpportunityEngine


def test_no_matric_is_not_an_automatic_exclusion():
    result = NoMatricOpportunityEngine().assess(
        {"education_level": "no_matric", "skills": ["cleaning"]},
        {"title": "Cleaner", "skills": ["cleaning"], "description": "Training provided."},
    )
    assert result["status"] == "potential_match"
    assert result["matched_skills"] == ["cleaning"]
    assert result["employment_guaranteed"] is False


def test_explicit_mandatory_matric_requirement_is_reported():
    result = NoMatricOpportunityEngine().assess(
        {"education_level": "no_matric"},
        {
            "title": "Office Administrator",
            "requirements": [
                {
                    "dimension": "education",
                    "modality": "MANDATORY",
                    "statement": "Matric is required.",
                }
            ],
        },
    )
    assert result["status"] == "not_eligible"
    assert result["education_gate_evidence"]


def test_preferred_matric_does_not_exclude_candidate():
    result = NoMatricOpportunityEngine().assess(
        {"education_level": "no_matric"},
        {
            "title": "Retail Assistant",
            "requirements": [
                {
                    "dimension": "education",
                    "modality": "OPTIONAL",
                    "statement": "Matric preferred.",
                }
            ],
        },
    )
    assert result["status"] == "potential_match"


def test_skill_gaps_are_development_needs_not_education_exclusions():
    result = NoMatricOpportunityEngine().assess(
        {"education_level": "grade_9", "skills": ["customer_service"]},
        {
            "title": "Junior Support",
            "skills": ["customer_service", "spreadsheets"],
        },
    )
    assert result["status"] == "potential_match"
    assert result["skill_gaps"] == ["spreadsheets"]


def test_description_only_mandatory_qualification_is_flagged():
    result = NoMatricOpportunityEngine().assess(
        {"education_level": "no_matric"},
        {
            "title": "Receptionist",
            "description": "Matric is required for this role.",
        },
    )
    assert result["status"] == "not_eligible"


def test_engine_never_applies_or_guarantees_employment():
    result = NoMatricOpportunityEngine().assess(
        {"education_level": "no_matric"},
        {"title": "General assistant"},
    )
    assert result["application_or_contact_performed"] is False
    assert result["employment_guaranteed"] is False
    assert result["human_review_required"] is True
