"""Shared execution-safety classification for restricted opportunity types."""


BOUNTY_REQUIRED_CONTROLS = [
    "verified_program_identity",
    "explicit_in_scope_targets",
    "permitted_testing_methods",
    "program_dates_and_disclosure_rules",
    "dedicated_bounty_executor",
    "human_execution_approval",
]


def is_bounty_opportunity(opportunity):
    """Recognise bounty work from preserved classification and lane metadata."""
    if not isinstance(opportunity, dict):
        return False

    metadata = opportunity.get("metadata")
    if not isinstance(metadata, dict):
        metadata = {}

    classification = metadata.get("opportunity_type_classification")
    if not isinstance(classification, dict):
        classification = {}

    opportunity_type = (
        classification.get("opportunity_type")
        or metadata.get("opportunity_type")
        or opportunity.get("opportunity_type")
    )
    lane = (
        metadata.get("work_hunter_lane")
        or metadata.get("lane")
        or opportunity.get("lane")
    )

    restricted_types = {"bounty", "bug_bounty", "bug bounty", "security_bounty", "security bounty"}
    return (
        str(opportunity_type or "").strip().lower() in restricted_types
        or str(lane or "").strip().lower() == "bounty"
    )


def bounty_execution_block(opportunity_id):
    """Return the common fail-closed response for bounty execution attempts."""
    return {
        "status": "blocked",
        "reason": (
            "Bounty execution is disabled until a dedicated program-scope "
            "verifier and bounty-specific executor are configured."
        ),
        "opportunity_id": str(opportunity_id or "").strip(),
        "required_controls": list(BOUNTY_REQUIRED_CONTROLS),
    }
