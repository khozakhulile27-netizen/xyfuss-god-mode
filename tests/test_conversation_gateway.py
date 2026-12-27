from core.conversation_gateway import (
    ConversationGatewayError,
    KernelConversationGateway,
)


class FakeCentralIntelligence:
    def __init__(self):
        self.calls = []

    def consult(self, request, context=None, consent_scope=None):
        self.calls.append((request, context, consent_scope))
        return {
            "task_id": "ci-test",
            "specialists_consulted": 2,
            "specialists_with_handlers": 1,
            "specialists_not_implemented": ["health"],
            "specialist_failures": [],
            "reports": [
                {
                    "agent_id": "guidance",
                    "name": "Guidance Agent",
                    "status": "completed",
                    "summary": "The request needs one more detail.",
                    "findings": [{"summary": "Ask the person to clarify the deadline."}],
                    "limitations": [],
                },
                {
                    "agent_id": "health",
                    "name": "Health Agent",
                    "status": "not_implemented",
                    "summary": "No handler.",
                    "findings": [],
                    "limitations": [],
                },
            ],
            "limitations": ["Only local handlers were used."],
        }


class FakeIntegrationReport:
    def generate(self):
        return {
            "status": "connected",
            "components": {"conversation_gateway": True},
            "layers": {"foundation": {"status": "connected"}},
            "services": {"registered": 3},
            "agents": {"registered": 2, "handlers_active": 2},
            "communication": {"event_bus_available": True},
            "limitations": [],
        }


class FakeRegistry:
    services = {"kernel": object(), "memory": object(), "event_bus": object()}

    def get(self, name):
        return FakeIntegrationReport() if name == "system_integration_report" else None


class FakeServiceRouter:
    def inspect_request(self, request):
        return {
            "status": "completed",
            "groups": {"tasks": {"task_manager": {"status": "available", "total": 2}}},
            "limitations": ["Read-only aggregate data only."],
        }


class FakeCapabilities:
    capabilities = {"system_status": object(), "project_status": object()}


class FakeEventBus:
    def __init__(self):
        self.events = []

    def publish(self, name, data=None):
        self.events.append((name, data))


def build_gateway():
    intelligence = FakeCentralIntelligence()
    events = FakeEventBus()
    gateway = KernelConversationGateway(
        intelligence,
        FakeRegistry(),
        event_bus=events,
        capability_registry=FakeCapabilities(),
        service_router=FakeServiceRouter(),
    )
    return gateway, intelligence, events


def test_conversation_routes_to_central_intelligence_and_returns_plain_language():
    gateway, intelligence, events = build_gateway()

    result = gateway.respond("Can you help me understand my next step?")

    assert result["status"] == "partial"
    assert result["specialists_consulted"] == 2
    assert "I received your message:" in result["answer"]
    assert "Guidance Agent" in result["answer"]
    assert "Not yet available: Health Agent" in result["answer"]
    assert "memory" in result["connected_kernel_services"]
    assert result["relevant_kernel_service_context"]["groups"]["tasks"]["task_manager"]["total"] == 2
    assert "Relevant kernel services checked (read-only):" in result["answer"]
    assert intelligence.calls[0][1]["relevant_kernel_service_context"]["status"] == "completed"
    assert intelligence.calls[0][0] == "Can you help me understand my next step?"
    assert intelligence.calls[0][1]["conversation_mode"] == "full_specialist_consultation"
    assert intelligence.calls[0][1]["kernel_integration_snapshot"]["layers"]["foundation"]["status"] == "connected"
    assert "foundation" in result["connected_kernel_layers"]
    assert [name for name, _ in events.events] == [
        "conversation.received",
        "conversation.responded",
    ]
    assert result["external_action_performed"] is False


def test_empty_or_oversized_messages_are_rejected_before_dispatch():
    gateway, intelligence, _ = build_gateway()

    try:
        gateway.respond(" ")
        assert False, "Expected empty message to be rejected"
    except ConversationGatewayError:
        pass

    try:
        gateway.respond("x" * 4001)
        assert False, "Expected oversized message to be rejected"
    except ConversationGatewayError:
        pass

    assert intelligence.calls == []


def test_conversation_remembers_recent_turns_in_bounded_session_context():
    gateway, intelligence, _ = build_gateway()

    first = gateway.respond("My project is XYFUSS.")
    second = gateway.respond(
        "What should I do next?",
        conversation_id=first["conversation_id"],
    )

    assert second["conversation_id"] == first["conversation_id"]
    assert second["turn_count"] == 2
    history = intelligence.calls[1][1]["conversation_history"]
    assert history[0] == {"role": "user", "content": "My project is XYFUSS."}
    assert history[1]["role"] == "assistant"
    assert "XYFUSS" in history[1]["content"]


def test_non_dictionary_context_is_rejected():
    gateway, intelligence, _ = build_gateway()

    try:
        gateway.respond("Hello", context=[])
        assert False, "Expected invalid context to be rejected"
    except ConversationGatewayError:
        pass

    assert intelligence.calls == []
