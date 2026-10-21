from core.work_opportunity_source_classifier import (
    WorkOpportunitySourceClassifier,
)


def test_classifies_structured_job_posting_as_individual_opportunity():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/jobs/python-developer",
        title="Python Developer",
        text="Build and maintain Python applications. Apply now.",
        structured_data={
            "records": [
                {
                    "@type": "JobPosting",
                    "title": "Python Developer",
                }
            ]
        },
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "individual_opportunity"
    assert result["confidence"] == "high"


def test_classifies_job_board_as_opportunity_index():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/jobs",
        title="Remote Jobs",
        text="Find remote jobs. Browse 271 open jobs.",
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "opportunity_index"


def test_index_evidence_overrides_structured_job_posting():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/jobs",
        title="Remote Python Jobs",
        text="Browse 271 open jobs and search available positions.",
        structured_data={
            "records": [
                {
                    "@type": "JobPosting",
                    "title": "Example Python Developer",
                }
            ]
        },
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "opportunity_index"


def test_classifies_company_careers_page():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/careers",
        title="Careers",
        text="Join our team and explore current career opportunities.",
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "company_careers"


def test_classifies_discussion_as_information():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://www.reddit.com/r/example/comments/123",
        title="Remote Python Developers",
        text="Does anyone make a living working remotely? Discussion and comments.",
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "discussion_information"


def test_classifies_binary_content_as_invalid():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/file",
        title="Unknown",
        text="\ufffd\ufffd\ufffd\ufffd\ufffd\ufffd binary data",
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "application/octet-stream",
            }
        },
    )

    assert result["page_type"] == "invalid_content"


def test_classifies_insufficient_evidence_as_unknown():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/about",
        title="Welcome",
        text="Welcome to our website.",
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "unknown"


def test_classifies_natural_language_freelance_opportunity():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/freelance/data-cleaning",
        title="API Data Cleaning Specialist",
        text=(
            "We need a freelancer to extract data from an API "
            "and organize it into a clean, structured format. "
            "This is a freelance project. Payment: ZAR 500."
        ),
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "individual_opportunity"


def test_classifies_freelancer_job_search_as_opportunity_index():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url=(
            "https://www.freelancer.com/"
            "job-search/python-pandas-data-cleaning/"
        ),
        title="Python pandas data cleaning Jobs, Employment - Freelancer",
        text=(
            "Search for jobs related to Python pandas data cleaning "
            "or hire on the world's largest freelancing marketplace. "
            "It's free to sign up and bid."
        ),
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "opportunity_index"


def test_classifies_retrieval_failure_separately_from_invalid_content():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/remote-python-job",
        title="Remote Python Developer",
        text="",
        observation={
            "retrieval": {
                "status": "HTTP_ERROR",
                "content_type": "",
            }
        },
    )

    assert result["page_type"] == "retrieval_failed"
    assert result["confidence"] == "low"


def test_classifies_unavailable_product_page_as_invalid_content():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/jobs/data-cleaning",
        title="Data Cleaning and Preparation",
        text="Sorry, this product is unavailable. Please choose another product.",
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "invalid_content"


def test_classifies_unavailable_item_message_as_invalid_content():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/catalog/item",
        title="Data Cleaning Service",
        text="This item is unavailable right now.",
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "invalid_content"


def test_genuine_freelance_opportunity_with_availability_details_remains_actionable():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/freelance/data-cleaning-project",
        title="Freelance Data Cleaning Project",
        text=(
            "We need a freelancer to clean and validate a dataset. "
            "Responsibilities include removing duplicates and checking "
            "missing values. Requirements include Python and pandas. "
            "The successful applicant must be available this week."
        ),
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "individual_opportunity"


def test_service_advertisement_is_not_misclassified_as_a_work_opportunity():
    classifier = WorkOpportunitySourceClassifier()

    result = classifier.classify(
        url="https://example.com/services/data-cleaning",
        title="Freelance Data Cleaning Services",
        text=(
            "We offer freelance data-cleaning services. "
            "Our responsibilities include data validation and reporting. "
            "Contract services are available for businesses."
        ),
        observation={
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "text/html",
            }
        },
    )

    assert result["page_type"] == "unknown"
