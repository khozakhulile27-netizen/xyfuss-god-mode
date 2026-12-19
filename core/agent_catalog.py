"""Canonical catalogue for fifteen domain specialists and one cross-domain information agent.

Central Intelligence is the coordinator and is intentionally not included in
this specialist registry. Definitions are metadata; registration does not
implement domain reasoning or grant runtime permissions.
"""

from core.agent_registry import AgentRegistry


_AGENT_DEFINITIONS = (
    {
        "agent_id": "education",
        "name": "Education Agent",
        "description": "Creates learning pathways, practice plans, and skills-development resources.",
        "input_schema": {"type": "object", "required": ["learning_goal"]},
        "output_schema": {"type": "object", "required": ["learning_pathway"]},
        "permissions": ["read:task_context"],
    },
    {
        "agent_id": "cash",
        "name": "Cash Agent",
        "description": "Explores income paths, jobs, freelancing, grants, and business models.",
        "input_schema": {"type": "object", "required": ["income_goal"]},
        "output_schema": {"type": "object", "required": ["options", "limitations"]},
        "permissions": ["read:task_context", "read:opportunity_data"],
    },
    {
        "agent_id": "health",
        "name": "Health Agent",
        "description": "Provides health education, prevention information, wellbeing guidance, and care navigation.",
        "input_schema": {"type": "object", "required": ["health_question"]},
        "output_schema": {"type": "object", "required": ["guidance", "limitations"]},
        "permissions": ["read:task_context"],
    },
    {
        "agent_id": "politics_civic",
        "name": "Politics and Civic Understanding Agent",
        "description": "Explains public institutions, government services, rights, laws, policy, elections, and civic processes.",
        "input_schema": {"type": "object", "required": ["civic_question"]},
        "output_schema": {"type": "object", "required": ["explanation", "sources"]},
        "permissions": ["read:task_context", "read:public_sources"],
    },
    {
        "agent_id": "guidance",
        "name": "Guidance Agent",
        "description": "Clarifies goals, compares options, explains trade-offs, and organises user-directed plans.",
        "input_schema": {"type": "object", "required": ["goal"]},
        "output_schema": {"type": "object", "required": ["options", "tradeoffs"]},
        "permissions": ["read:task_context"],
    },
    {
        "agent_id": "talent",
        "name": "Talent Agent",
        "description": "Identifies user-reported and demonstrated skills, experience, portfolios, strengths, and development gaps.",
        "input_schema": {"type": "object", "required": ["experience_context"]},
        "output_schema": {"type": "object", "required": ["skills", "evidence_gaps"]},
        "permissions": ["read:task_context", "read:user_provided_evidence"],
    },
    {
        "agent_id": "safety",
        "name": "Safety Agent",
        "description": "Assesses personal, digital, financial, operational, and information risks and recommends mitigations.",
        "input_schema": {"type": "object", "required": ["proposed_activity"]},
        "output_schema": {"type": "object", "required": ["risk_flags", "mitigations"]},
        "permissions": ["read:task_context", "read:proposed_action"],
    },
    {
        "agent_id": "research_evidence",
        "name": "Research and Evidence Agent",
        "description": "Finds, organises, compares, and assesses sources while preserving provenance and uncertainty.",
        "input_schema": {"type": "object", "required": ["research_question"]},
        "output_schema": {"type": "object", "required": ["findings", "evidence", "limitations"]},
        "permissions": ["read:task_context", "read:public_sources"],
    },
    {
        "agent_id": "coding_engineering",
        "name": "Coding and Engineering Agent",
        "description": "Inspects repositories, analyses technical requirements, proposes code changes, and writes tests.",
        "input_schema": {"type": "object", "required": ["engineering_task"]},
        "output_schema": {"type": "object", "required": ["analysis", "proposed_changes", "tests"]},
        "permissions": ["read:task_context", "read:repository"],
    },
    {
        "agent_id": "execution_delivery",
        "name": "Execution and Delivery Agent",
        "description": "Coordinates bounded authorised task execution and verifies deliverables against requirements.",
        "input_schema": {"type": "object", "required": ["approved_task"]},
        "output_schema": {"type": "object", "required": ["execution_status", "delivery_evidence"]},
        "permissions": ["read:task_context", "read:approval_status"],
    },
    {
        "agent_id": "payment_revenue",
        "name": "Payment and Revenue Agent",
        "description": "Tracks orders, payment evidence, reconciliation, revenue records, and payment lifecycle status.",
        "input_schema": {"type": "object", "required": ["payment_reference"]},
        "output_schema": {"type": "object", "required": ["payment_status", "evidence"]},
        "permissions": ["read:task_context", "read:payment_records"],
    },
    {
        "agent_id": "memory_learning",
        "name": "Memory and Learning Agent",
        "description": "Manages consent-scoped memory references, verified lessons, corrections, and outcome learning.",
        "input_schema": {"type": "object", "required": ["memory_task", "consent_scope"]},
        "output_schema": {"type": "object", "required": ["result", "limitations"]},
        "permissions": ["read:task_context", "read:consented_memory"],
    },
    {
        "agent_id": "opportunity_verification",
        "name": "Opportunity Verification Agent",
        "description": "Examines opportunity identity, source, terms, eligibility, deadlines, payment conditions, and evidence gaps.",
        "input_schema": {"type": "object", "required": ["opportunity_reference"]},
        "output_schema": {"type": "object", "required": ["assessment", "evidence", "unverified_items"]},
        "permissions": ["read:task_context", "read:opportunity_data", "read:public_sources"],
    },
    {
        "agent_id": "marketing",
        "name": "Marketing Agent",
        "description": "Plans evidence-aware marketing campaigns, audience messaging, channel tests, and performance measures without publishing or spending.",
        "input_schema": {"type": "object", "required": ["client_request"]},
        "output_schema": {"type": "object", "required": ["planning_framework", "measurement_plan"]},
        "permissions": ["read:task_context"],
    },
    {
        "agent_id": "customer_support",
        "name": "Customer Support Agent",
        "description": "Structures customer-support triage, policy checks, safe response guidance, and escalation without accessing accounts or sending messages.",
        "input_schema": {"type": "object", "required": ["client_request"]},
        "output_schema": {"type": "object", "required": ["triage_steps", "response_guidance"]},
        "permissions": ["read:task_context"],
    },
    {
        "agent_id": "world_information",
        "name": "World Information Agent",
        "description": "Researches general and cross-domain questions not owned by another specialist; searches available public sources worldwide, records URLs and timestamps, summarises findings, identifies uncertainty, and routes specialist-specific work to the relevant agent.",
        "input_schema": {"type": "object", "required": ["client_request"]},
        "output_schema": {"type": "object", "required": ["findings", "sources", "limitations"]},
        "permissions": ["read:task_context", "read:public_sources"],
    },
)


def build_default_agent_registry():
    """Build a fresh registry containing fifteen specialists and one general information agent."""
    registry = AgentRegistry()
    for definition in _AGENT_DEFINITIONS:
        registry.register(definition)
    return registry


def list_default_agent_definitions():
    """Return defensive copies of the canonical specialist definitions."""
    from copy import deepcopy

    return deepcopy(list(_AGENT_DEFINITIONS))
