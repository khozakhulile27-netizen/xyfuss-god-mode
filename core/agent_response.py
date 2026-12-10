"""Validation for the shared XYFUSS specialist response contract."""

from datetime import datetime, timezone


class AgentResponseError(ValueError):
    """Raised when a specialist response violates the shared response contract."""


class AgentResponseValidator:
    STATUSES = {"completed", "partial", "needs_input", "blocked", "failed"}
    REQUIRED_FIELDS = (
        "task_id",
        "agent_id",
        "status",
        "summary",
        "findings",
        "limitations",
        "risk_flags",
        "recommended_next_step",
        "requires_human_approval",
        "created_at",
    )

    @classmethod
    def validate(cls, response):
        if not isinstance(response, dict):
            raise AgentResponseError("Response must be a dictionary.")

        missing = [field for field in cls.REQUIRED_FIELDS if field not in response]
        if missing:
            raise AgentResponseError("Missing fields: " + ", ".join(missing))

        for field in ("task_id", "agent_id", "summary", "recommended_next_step"):
            if not isinstance(response[field], str) or not response[field].strip():
                raise AgentResponseError(f"{field} must be a non-empty string.")

        if response["status"] not in cls.STATUSES:
            raise AgentResponseError("Unsupported response status.")

        for field in ("findings", "limitations", "risk_flags"):
            if not isinstance(response[field], list):
                raise AgentResponseError(f"{field} must be a list.")

        if any(not isinstance(item, dict) for item in response["findings"]):
            raise AgentResponseError("findings must contain dictionaries.")
        if any(not isinstance(item, str) or not item.strip() for item in response["limitations"]):
            raise AgentResponseError("limitations must contain non-empty strings.")
        if any(not isinstance(item, dict) for item in response["risk_flags"]):
            raise AgentResponseError("risk_flags must contain dictionaries.")

        if not isinstance(response["requires_human_approval"], bool):
            raise AgentResponseError("requires_human_approval must be a boolean.")

        created_at = response["created_at"]
        if not isinstance(created_at, str):
            raise AgentResponseError("created_at must be a UTC ISO 8601 string.")
        try:
            parsed = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise AgentResponseError("created_at must be a UTC ISO 8601 string.") from exc
        if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            raise AgentResponseError("created_at must include a UTC timezone.")

        return dict(response)
