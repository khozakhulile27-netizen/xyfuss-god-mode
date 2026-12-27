"""End-to-end smoke test for the real Xyfuss kernel startup path."""

import io
from contextlib import redirect_stdout

from core.kernel import XyfussKernel


def test_kernel_constructs_and_boots_with_isolated_storage(monkeypatch, tmp_path):
    """Exercise the actual kernel wiring without touching user project data."""
    monkeypatch.chdir(tmp_path)

    with redirect_stdout(io.StringIO()):
        kernel = XyfussKernel(
            authentication_path=str(tmp_path / "authentication.json")
        )
        assert kernel.boot() is True

    assert kernel.registry.exists("command_center")
    assert kernel.registry.exists("work_opportunity_discovery_coordinator")
    assert kernel.registry.exists("work_lifecycle_coordinator")
    assert kernel.registry.exists("work_execution_coordinator")
    assert "work discover" in kernel.command_center.commands
    assert "work mission execute" in kernel.command_center.commands

    # Every catalogue identity has an active, independently dispatchable handler.
    assert kernel.agent_registry.count() == 16
    expected_agents = {
        "education", "cash", "health", "politics_civic", "guidance", "talent",
        "safety", "research_evidence", "coding_engineering", "execution_delivery",
        "payment_revenue", "memory_learning", "opportunity_verification",
        "marketing", "customer_support", "world_information",
    }
    assert all(kernel.agent_coordinator.has_handler(agent_id) for agent_id in expected_agents)
    assert len(kernel.specialist_agents) == 12
    assert kernel.registry.exists("agent_registry")
    assert kernel.registry.exists("agent_coordinator")
    assert kernel.registry.exists("central_agent_mode")
    assert kernel.registry.exists("change_proposal_manager")
    assert kernel.central_agent_mode.status()["agent_identity"] == "central_xyfuss_agent"
    assert kernel.change_proposal_manager.root.is_dir()
    assert kernel.registry.exists("client_identity_service")
    assert kernel.registry.exists("authorization_policy")
    assert kernel.registry.exists("task_activity_store")
    assert kernel.registry.exists("funding_opportunity_intelligence")
    funding_assessment = kernel.get_service("funding_opportunity_intelligence").assess(
        {
            "title": "Example funding call",
            "url": "https://example.org/funding",
        },
        as_of="2026-12-27",
    )
    assert funding_assessment["status"] == "review"
    assert funding_assessment["source_assessment"]["verified_official_source"] is False

    talent_result = kernel.delegate_agent_task(
        recipient_agent="talent",
        task_id="kernel-talent-smoke-001",
        purpose="Record explicitly reported skills",
        payload={
            "experience_context": {
                "reported_skills": ["cooking", "farm work"],
                "evidence": ["test fixture supplied by the test"],
            }
        },
        requested_action="Return reported skills only",
        consent_scope="Use only for this isolated kernel smoke test",
    )
    assert talent_result["agent_id"] == "talent"
    assert talent_result["status"] == "completed"

    education_result = kernel.delegate_agent_task(
        recipient_agent="education",
        task_id="kernel-education-smoke-001",
        purpose="Create a beginner learning pathway",
        payload={"learning_goal": "basic food safety"},
        requested_action="Return a general learning pathway only",
        consent_scope="Use only for this isolated kernel smoke test",
    )
    assert education_result["agent_id"] == "education"
    assert education_result["status"] == "completed"
    assert len(education_result["findings"][0]["pathway"]) == 4


    # The requested Central Intelligence and system-level entry points are present.
    for handler_name in (
        "handle_agent_selection", "handle_agent_delegation",
        "handle_agent_coordination", "handle_parallel_execution",
        "handle_agent_results", "handle_evidence_verification",
        "handle_evidence_conflicts", "handle_permission_check",
        "handle_agent_errors", "handle_task_recovery",
        "handle_final_response", "handle_learning_feedback",
    ):
        assert callable(getattr(kernel.central_intelligence, handler_name))

    for handler_name in (
        "handle_memory_storage", "handle_memory_retrieval",
        "handle_web_search", "handle_data_collection",
        "handle_source_validation", "handle_security_check",
        "handle_user_approval", "handle_payment_tracking",
        "handle_opportunity_tracking", "handle_audit_logging",
    ):
        assert callable(getattr(kernel, handler_name))
