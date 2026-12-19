"""Canonical names for XYFUSS specialist, coordinator, and system handlers.

Specialist aliases are active lookup names for existing registered handlers.
Coordinator and system names are a naming directory only: they are not
implemented callables until their corresponding capabilities are built.
"""

SPECIALIST_HANDLER_NAMES = {
    "education": (
        "handle_education",
        "education_agent_handler",
        "xyfuss_education_handler",
    ),
    "cash": (
        "handle_cash",
        "cash_agent_handler",
        "xyfuss_cash_handler",
    ),
    "health": (
        "handle_health",
        "health_agent_handler",
        "xyfuss_health_handler",
    ),
    "politics_civic": (
        "handle_politics_civic",
        "politics_civic_agent_handler",
        "xyfuss_politics_civic_handler",
    ),
    "guidance": (
        "handle_guidance",
        "guidance_agent_handler",
        "xyfuss_guidance_handler",
    ),
    "talent": (
        "handle_talent",
        "talent_agent_handler",
        "xyfuss_talent_handler",
    ),
    "safety": (
        "handle_safety",
        "safety_agent_handler",
        "xyfuss_safety_handler",
    ),
    "research_evidence": (
        "handle_research_evidence",
        "research_evidence_agent_handler",
        "xyfuss_research_evidence_handler",
    ),
    "coding_engineering": (
        "handle_coding_engineering",
        "coding_engineering_agent_handler",
        "xyfuss_coding_engineering_handler",
    ),
    "execution_delivery": (
        "handle_execution_delivery",
        "execution_delivery_agent_handler",
        "xyfuss_execution_delivery_handler",
    ),
    "payment_revenue": (
        "handle_payment_revenue",
        "payment_revenue_agent_handler",
        "xyfuss_payment_revenue_handler",
    ),
    "memory_learning": (
        "handle_memory_learning",
        "memory_learning_agent_handler",
        "xyfuss_memory_learning_handler",
    ),
    "opportunity_verification": (
        "handle_opportunity_verification",
        "opportunity_verification_agent_handler",
        "xyfuss_opportunity_verification_handler",
    ),
    "marketing": (
        "handle_marketing",
        "marketing_agent_handler",
        "xyfuss_marketing_handler",
    ),
    "customer_support": (
        "handle_customer_support",
        "customer_support_agent_handler",
        "xyfuss_customer_support_handler",
    ),
    "world_information": (
        "handle_world_information",
        "world_information_agent_handler",
        "xyfuss_world_information_handler",
    ),
}

# Proposed Central Intelligence method names; not separate specialist agents.
CENTRAL_INTELLIGENCE_HANDLER_NAMES = (
    "handle_incoming_task",
    "handle_user_request",
    "handle_agent_selection",
    "handle_agent_delegation",
    "handle_agent_coordination",
    "handle_parallel_execution",
    "handle_agent_results",
    "handle_evidence_verification",
    "handle_evidence_conflicts",
    "handle_permission_check",
    "handle_agent_errors",
    "handle_task_recovery",
    "handle_final_response",
    "handle_learning_feedback",
)

# Proposed system-level names. These remain planned until implemented and tested.
SYSTEM_HANDLER_NAMES = (
    "handle_memory_storage",
    "handle_memory_retrieval",
    "handle_web_search",
    "handle_data_collection",
    "handle_source_validation",
    "handle_security_check",
    "handle_user_approval",
    "handle_payment_tracking",
    "handle_opportunity_tracking",
    "handle_audit_logging",
)
