from core.work_opportunity_lane_classifier import (
    WorkOpportunityLaneClassifier,
)


def test_classifies_coding():
    result = WorkOpportunityLaneClassifier.classify(
        {
            "title": "Python Backend Developer",
            "skills": ["python", "api development"],
        }
    )

    assert result["lane"] == "coding"
    assert result["confidence"] == "medium"


def test_classifies_commerce():
    result = WorkOpportunityLaneClassifier.classify(
        {
            "title": "Affiliate Marketing Commission",
            "category": "affiliate marketing",
        }
    )

    assert result["lane"] == "commerce"
    assert result["confidence"] == "medium"


def test_classifies_xyfuss_capability():
    result = WorkOpportunityLaneClassifier.classify(
        {
            "title": "Data Cleaning Project",
            "skills": ["data_cleaning"],
        }
    )

    assert result["lane"] == "xyfuss_capability"
    assert result["confidence"] == "low"


def test_ambiguous_opportunity_returns_unknown():
    result = WorkOpportunityLaneClassifier.classify(
        {
            "title": "Python Data Analyst",
            "skills": ["python", "data analysis"],
        }
    )

    assert result["lane"] == "unknown"
    assert result["confidence"] == "low"


def test_empty_opportunity_returns_unknown():
    result = WorkOpportunityLaneClassifier.classify({})

    assert result["lane"] == "unknown"
    assert result["confidence"] == "low"


def test_status():
    result = WorkOpportunityLaneClassifier().status()

    assert result["status"] == "ready"
    assert "coding" in result["lanes"]
    assert "commerce" in result["lanes"]
    assert "xyfuss_capability" in result["lanes"]
    assert "unknown" in result["lanes"]
