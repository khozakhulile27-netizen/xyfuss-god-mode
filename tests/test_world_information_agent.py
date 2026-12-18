from core.world_information_agent import WorldInformationAgent


class FakeSearch:
    def search(self, query, **kwargs):
        return [{
            "url": "https://example.org/research",
            "title": "Example research",
            "description": "A public research result.",
        }]


class FakeCollector:
    def collect_url(self, url, **kwargs):
        return {
            "collected_at": "2026-12-14T10:00:00Z",
            "retrieval": {"status": "success"},
            "content_available": True,
            "content": b"Example page content",
        }

    def extract_text(self, observation, content, **kwargs):
        return {"text": "Example page content"}

    def clean_extracted_text(self, extracted, **kwargs):
        return extracted


def make_message(query="Tell me about an international science discovery."):
    return {
        "task_id": "world-info-test",
        "payload": {"client_request": query},
    }


def test_world_information_agent_collects_sources_and_timestamps():
    agent = WorldInformationAgent(FakeSearch(), FakeCollector())
    result = agent.handle(make_message())

    assert result["status"] == "completed"
    assert result["agent_id"] == "world_information"
    assert result["evidence_assessment"]["sources"][0]["url"] == "https://example.org/research"
    assert result["evidence_assessment"]["sources"][0]["searched_at"]
    assert result["evidence_assessment"]["sources"][0]["retrieved_at"]
    assert "not an exhaustive search" in result["limitations"][0]


def test_world_information_agent_reports_disabled_search_without_fabricating_findings():
    class DisabledSearch:
        def search(self, query, **kwargs):
            raise RuntimeError("disabled")

    agent = WorldInformationAgent(DisabledSearch(), FakeCollector())
    result = agent.handle(make_message())

    assert result["status"] == "blocked"
    assert result["findings"] == []
    assert any("No worldwide web search was completed" in item for item in result["limitations"])


def test_world_information_agent_rejects_empty_question():
    agent = WorldInformationAgent(FakeSearch(), FakeCollector())
    try:
        agent.handle(make_message(" "))
    except ValueError:
        pass
    else:
        raise AssertionError("Expected empty request to be rejected.")
