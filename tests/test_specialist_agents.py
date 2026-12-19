from core.education_agent import EducationAgent
from core.talent_agent import TalentAgent


def message(agent_id, payload):
    return {"task_id": "task-agent-test", "recipient_agent": agent_id, "payload": payload}


def test_talent_agent_only_records_explicitly_reported_skills():
    result = TalentAgent().handle(message("talent", {
        "experience_context": {
            "reported_skills": ["cleaning", "cooking"],
            "evidence": ["user-described work experience"],
        }
    }))

    assert result["status"] == "completed"
    assert [item["skill"] for item in result["findings"]] == ["cleaning", "cooking"]
    assert all(item["evidence_status"] == "user_reported" for item in result["findings"])


def test_talent_agent_does_not_infer_skills_when_none_are_supplied():
    result = TalentAgent().handle(message("talent", {
        "experience_context": {"reported_skills": [], "evidence": []}
    }))

    assert result["status"] == "needs_input"
    assert result["findings"] == []
    assert "cannot infer" in result["limitations"][0]


def test_talent_agent_rejects_invalid_skill_input():
    try:
        TalentAgent().handle(message("talent", {
            "experience_context": {"reported_skills": "cooking"}
        }))
    except ValueError as error:
        assert "reported_skills" in str(error)
    else:
        raise AssertionError("Expected invalid reported_skills to be rejected")


def test_education_agent_builds_a_four_stage_learning_pathway():
    result = EducationAgent().handle(message("education", {
        "learning_goal": "basic computer skills"
    }))

    pathway = result["findings"][0]["pathway"]
    assert result["status"] == "completed"
    assert len(pathway) == 4
    assert pathway[0]["title"] == "Understand the foundations"
    assert "not an accredited curriculum" in result["limitations"][0]


def test_education_agent_requires_a_learning_goal():
    try:
        EducationAgent().handle(message("education", {"learning_goal": " "}))
    except ValueError as error:
        assert "learning_goal" in str(error)
    else:
        raise AssertionError("Expected an empty learning goal to be rejected")


# Operational coverage for the twelve additional specialist handlers.
from datetime import datetime, timezone
from core.agent_catalog import build_default_agent_registry
from core.agent_coordinator import AgentCoordinator
from core.specialist_agents import (
    CashAgent, HealthAgent, PoliticsCivicAgent, GuidanceAgent, SafetyAgent,
    CodingEngineeringAgent, ExecutionDeliveryAgent, PaymentRevenueAgent,
    MemoryLearningAgent, OpportunityVerificationAgent, MarketingAgent, CustomerSupportAgent,
)


class FakeSearchProvider:
    def __init__(self, results=None):
        self.results = results or []
        self.queries = []

    def search(self, query, **kwargs):
        self.queries.append(query)
        return self.results


def specialist_message(agent_id, payload, consent_scope="test-only consent"):
    return {
        "schema_version": "1.0", "message_id": "test-message-001",
        "task_id": "test-task-001", "sender_agent": "central_intelligence",
        "recipient_agent": agent_id, "message_type": "task.request",
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "purpose": "Test specialist handler", "payload": payload, "evidence": [],
        "limitations": [], "requested_action": "Bounded analysis only",
        "sensitivity": "low", "consent_scope": consent_scope,
    }


def test_all_twelve_additional_agents_register_and_dispatch():
    agents = [
        CashAgent(), HealthAgent(), PoliticsCivicAgent(), GuidanceAgent(),
        SafetyAgent(), CodingEngineeringAgent(), ExecutionDeliveryAgent(),
        PaymentRevenueAgent(), MemoryLearningAgent(), OpportunityVerificationAgent(),
        MarketingAgent(), CustomerSupportAgent(),
    ]
    registry = build_default_agent_registry()
    coordinator = AgentCoordinator(registry, trusted_sender_ids=("central_intelligence",))
    for agent in agents:
        coordinator.register_handler(agent.agent_id, agent.handle)
        result = coordinator.dispatch(specialist_message(
            agent.agent_id, {"client_request": "Assess this test request", "task_context": {}}
        ))
        assert result["agent_id"] == agent.agent_id
        assert result["status"] in {"completed", "partial", "needs_input"}
        assert isinstance(result["findings"], list)
        assert isinstance(result["limitations"], list)


def test_public_search_agents_preserve_source_urls_and_domain_queries():
    provider = FakeSearchProvider([{
        "url": "https://example.org/official-info",
        "title": "Official information",
        "description": "A test result",
        "source": "test-search",
    }])
    agents = (CashAgent(provider), HealthAgent(provider), PoliticsCivicAgent(provider),
              SafetyAgent(provider), OpportunityVerificationAgent(provider))
    for agent in agents:
        result = agent.handle(specialist_message(
            agent.agent_id, {"client_request": "How does this work?", "task_context": {}}
        ))
        assert result["status"] == "completed"
        assert result["sources"][0]["url"] == "https://example.org/official-info"
        assert provider.queries[-1]


def test_search_unavailable_is_reported_as_partial_not_fabricated():
    result = CashAgent().handle(specialist_message(
        "cash", {"client_request": "Find funding", "task_context": {}}
    ))
    assert result["status"] == "partial"
    assert result["sources"] == []
    assert any("unavailable" in item.lower() for item in result["limitations"])


def test_execution_agent_blocks_without_explicit_approval():
    result = ExecutionDeliveryAgent().handle(specialist_message(
        "execution_delivery", {"client_request": "Deploy this change", "task_context": {}}
    ))
    assert result["findings"][0]["execution_status"] == "blocked_pending_explicit_approval"
    assert result["findings"][0]["external_action_performed"] is False


def test_payment_agent_only_uses_supplied_records_and_warns_about_secrets():
    result = PaymentRevenueAgent().handle(specialist_message(
        "payment_revenue", {"client_request": "Reconcile payment", "task_context": {
            "payment_records": [{"reference": "REF-1", "status": "pending", "amount": "900", "currency": "ZAR"}]
        }}
    ))
    assert result["findings"][0]["records"][0]["reference"] == "REF-1"
    assert any("PIN" in item for item in result["limitations"])


def test_memory_agent_requires_consent_and_does_not_persist():
    agent = MemoryLearningAgent()
    message = specialist_message("memory_learning", {
        "client_request": "Review memory",
        "task_context": {"memory_items": ["lesson one"]},
    }, consent_scope="")
    result = agent.handle(message)
    assert result["findings"][0]["status"] == "needs_consent"
    message["consent_scope"] = "Review supplied learning notes only"
    result = agent.handle(message)
    assert result["findings"][0]["persistence"] == "none"


def test_marketing_agent_creates_a_bounded_campaign_plan_without_external_actions():
    result = MarketingAgent().handle(specialist_message(
        "marketing",
        {"client_request": "Plan a campaign for a small online store", "task_context": {
            "campaign_context": {
                "product_or_service": "Laptop bags",
                "target_audience": "Students and remote workers",
                "campaign_objective": "Generate qualified store visits",
                "channels": ["Facebook", "TikTok"],
            }
        }},
    ))
    finding = result["findings"][0]
    assert result["agent_id"] == "marketing"
    assert finding["execution_status"] == "planning_only"
    assert finding["campaign_context_supplied"]["product_or_service"] == "Laptop bags"
    assert finding["external_action_performed"] is False
    assert any("guaranteed" in item.lower() for item in result["limitations"])


def test_customer_support_agent_triages_shipping_and_never_sends_a_message():
    result = CustomerSupportAgent().handle(specialist_message(
        "customer_support",
        {"client_request": "Help respond to a delayed parcel complaint", "task_context": {
            "support_context": {
                "issue_type": "shipping delay",
                "customer_message": "My delivery is late",
                "order_reference": "ORDER-123",
            }
        }},
    ))
    finding = result["findings"][0]
    assert result["agent_id"] == "customer_support"
    assert finding["suggested_category"] == "delivery_or_tracking_review"
    assert finding["external_action_performed"] is False
    assert "No message was sent" in " ".join(result["limitations"])
