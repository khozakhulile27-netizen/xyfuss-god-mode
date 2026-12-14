from datetime import datetime, timezone

from core.agent_catalog import build_default_agent_registry
from core.agent_coordinator import AgentCoordinator
from core.research_evidence_agent import ResearchEvidenceAgent


class FakeProvider:
    def __init__(self, results=None, error=None):
        self.results = results or []
        self.error = error

    def search(self, query, **kwargs):
        if self.error:
            raise self.error
        return self.results


class FakeCollector:
    def __init__(self, available=True):
        self.available = available
        self.urls = []

    def collect_url(self, url, source_name, source_type):
        self.urls.append(url)
        return {
            "source": {"url": url},
            "retrieval": {
                "status": "SUCCESS" if self.available else "HTTP_ERROR",
                "content_truncated": False,
            },
            "content_available": self.available,
            "content": b"Public listing. No fee required.",
            "collected_at": "2026-12-13T12:00:00",
        }

    def extract_text(self, observation, content, max_characters):
        return {"text": content.decode(), "available": True}

    def clean_extracted_text(self, extracted, max_characters):
        return extracted


class FakeEvidenceEngine:
    def __init__(self):
        self.records = []

    def create_record(self, **kwargs):
        self.records.append(kwargs)
        return kwargs


def make_message(payload):
    return {
        "schema_version": "1.0",
        "message_id": "research-msg-1",
        "task_id": "research-task-1",
        "sender_agent": "central_intelligence",
        "recipient_agent": "research_evidence",
        "message_type": "task.request",
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "purpose": "Research a question.",
        "payload": payload,
        "evidence": [],
        "limitations": ["Test scope only."],
        "requested_action": "Collect public source observations only.",
        "sensitivity": "public",
        "consent_scope": "Use this request only.",
    }


def test_research_agent_collects_and_persists_source_provenance():
    provider = FakeProvider([{
        "title": "Remote Python role",
        "url": "https://example.org/jobs/1",
        "description": "Remote Python work",
        "source": "Example",
        "source_type": "provider_opportunity",
    }])
    collector = FakeCollector()
    evidence = FakeEvidenceEngine()
    agent = ResearchEvidenceAgent({"example": provider}, collector, evidence)

    result = agent.handle(make_message({"client_request": "Find remote Python work"}))

    assert result["status"] == "completed"
    assert result["findings"][0]["source_url"] == "https://example.org/jobs/1"
    assert result["research_metadata"]["sources"][0]["retrieval_status"] == "SUCCESS"
    assert evidence.records[0]["verification"] == "unverified"
    assert evidence.records[0]["supporting_evidence"]["url"] == "https://example.org/jobs/1"


def test_duplicate_urls_are_collected_only_once():
    item = {"title": "Role", "url": "https://example.org/jobs/1"}
    agent = ResearchEvidenceAgent(
        {"one": FakeProvider([item]), "two": FakeProvider([item])},
        FakeCollector(),
    )

    result = agent.handle(make_message({"research_question": "Find roles"}))

    assert len(result["findings"]) == 1
    assert len(agent.collector.urls) == 1


def test_provider_failure_is_reported_without_fabricating_findings():
    agent = ResearchEvidenceAgent(
        {"broken": FakeProvider(error=RuntimeError("network unavailable"))},
        FakeCollector(),
    )

    result = agent.handle(make_message({"research_question": "Research this"}))

    assert result["status"] == "needs_input"
    assert result["findings"] == []
    assert result["research_metadata"]["failures"][0]["stage"] == "search"
    assert any("not exhaustive worldwide" in item for item in result["limitations"])


def test_risk_language_is_a_review_flag_not_a_fraud_verdict():
    agent = ResearchEvidenceAgent(
        {"example": FakeProvider([{
            "title": "Job with registration fee",
            "url": "https://example.org/job",
            "description": "Pay to apply",
        }])},
        FakeCollector(),
    )

    result = agent.handle(make_message({"research_question": "Check this job"}))

    assert result["risk_flags"][0]["type"] == "potential_risk_indicator"
    assert "not proof of fraud" in result["risk_flags"][0]["meaning"]
    assert not any("fraud confirmed" in item.lower() for item in result["limitations"])


def test_invalid_non_http_result_is_ignored():
    agent = ResearchEvidenceAgent(
        {"example": FakeProvider([{
            "title": "Bad URL",
            "url": "javascript:alert(1)",
        }])},
        FakeCollector(),
    )

    result = agent.handle(make_message({"research_question": "Research"}))

    assert result["findings"] == []
    assert agent.collector.urls == []

def test_conflicting_source_claims_are_reported_as_suspicious_not_scam():
    agent = ResearchEvidenceAgent(
        {
            "one": FakeProvider([{
                "title": "Remote Python role",
                "url": "https://employer.example/jobs/1",
            }]),
            "two": FakeProvider([{
                "title": "Hybrid Python role",
                "url": "https://jobs.example.org/role/1",
            }]),
        },
        FakeCollector(),
    )

    result = agent.handle(make_message({
        "research_question": "Check this Python opportunity"
    }))

    assert result["contradictions"]
    assert result["contradictions"][0]["claim"] == "work_mode"
    assert result["evidence_assessment"]["overall_opportunity_status"] == "suspicious"
    assert all(item["assessment"] == "suspicious" for item in result["findings"])
    assert "scam" not in result["summary"].lower()


def test_independent_matching_claims_are_only_partially_verified():
    agent = ResearchEvidenceAgent(
        {
            "one": FakeProvider([{
                "title": "Remote Python role",
                "url": "https://employer.example/jobs/1",
            }]),
            "two": FakeProvider([{
                "title": "Remote Python role",
                "url": "https://jobs.example.org/role/1",
            }]),
        },
        FakeCollector(),
    )

    result = agent.handle(make_message({
        "research_question": "Compare this Python opportunity"
    }))

    assert result["evidence_assessment"]["verified_claims"]
    assert result["evidence_assessment"]["overall_opportunity_status"] == "partially_verified"
    assert all(item["assessment"] == "partially_verified" for item in result["findings"])
    assert all(item["searched_at"] for item in result["findings"])
    assert all(item["retrieved_at"] for item in result["findings"])
