"""Validation for the versioned XYFUSS agent-message envelope.

Messages are treated as data. Validation does not authenticate agents, grant
permissions, or execute payload contents.
"""

from datetime import datetime, timezone
import re


class AgentMessageError(ValueError):
    """Raised when an agent message does not match the shared contract."""


class AgentMessageValidator:
    SCHEMA_VERSION = "1.0"
    MESSAGE_TYPES = {
        "task.request",
        "task.result",
        "evidence.report",
        "risk.report",
        "approval.request",
        "task.error",
    }
    REQUIRED_FIELDS = (
        "schema_version",
        "message_id",
        "task_id",
        "sender_agent",
        "recipient_agent",
        "message_type",
        "created_at",
        "purpose",
        "payload",
        "evidence",
        "limitations",
        "requested_action",
        "sensitivity",
        "consent_scope",
    )
    IDENTIFIER_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}$")
    AGENT_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]{1,63}$")

    @classmethod
    def validate(cls, message, agent_registry=None, trusted_sender_ids=()):
        """Validate an envelope; trusted sender IDs are explicit coordinator identities.

        This is identity-contract validation, not cryptographic authentication.
        """
        if isinstance(trusted_sender_ids, str):
            raise AgentMessageError("trusted_sender_ids must be an iterable of agent IDs.")
        try:
            trusted_senders = {
                item for item in trusted_sender_ids
                if isinstance(item, str) and cls.AGENT_ID_PATTERN.fullmatch(item)
            }
        except TypeError as exc:
            raise AgentMessageError("trusted_sender_ids must be iterable.") from exc
        if not isinstance(message, dict):
            raise AgentMessageError("Message must be a dictionary.")

        missing = [field for field in cls.REQUIRED_FIELDS if field not in message]
        if missing:
            raise AgentMessageError("Missing fields: " + ", ".join(missing))

        if message["schema_version"] != cls.SCHEMA_VERSION:
            raise AgentMessageError(
                f"Unsupported schema_version: {message['schema_version']!r}"
            )

        for field in ("message_id", "task_id"):
            value = message[field]
            if not isinstance(value, str) or not cls.IDENTIFIER_PATTERN.fullmatch(value):
                raise AgentMessageError(f"{field} must be a valid non-empty identifier.")

        for field in ("sender_agent", "recipient_agent"):
            value = message[field]
            if not isinstance(value, str) or not cls.AGENT_ID_PATTERN.fullmatch(value):
                raise AgentMessageError(f"{field} must be a valid lowercase agent ID.")
            if agent_registry is not None:
                known_agent = agent_registry.exists(value)
                trusted_sender = field == "sender_agent" and value in trusted_senders
                if not known_agent and not trusted_sender:
                    raise AgentMessageError(f"Unknown {field}: {value}")

        message_type = message["message_type"]
        if not isinstance(message_type, str) or message_type not in cls.MESSAGE_TYPES:
            raise AgentMessageError("Unsupported message_type.")

        created_at = message["created_at"]
        if not isinstance(created_at, str):
            raise AgentMessageError("created_at must be a UTC ISO 8601 string.")
        try:
            parsed = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise AgentMessageError("created_at must be a UTC ISO 8601 string.") from exc
        if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            raise AgentMessageError("created_at must include a UTC timezone.")

        for field in ("purpose", "requested_action", "sensitivity", "consent_scope"):
            if not isinstance(message[field], str) or not message[field].strip():
                raise AgentMessageError(f"{field} must be a non-empty string.")

        if not isinstance(message["payload"], dict):
            raise AgentMessageError("payload must be a dictionary.")

        if not isinstance(message["evidence"], list) or any(
            not isinstance(item, dict) for item in message["evidence"]
        ):
            raise AgentMessageError("evidence must be a list of dictionaries.")

        if not isinstance(message["limitations"], list) or any(
            not isinstance(item, str) or not item.strip()
            for item in message["limitations"]
        ):
            raise AgentMessageError("limitations must be a list of non-empty strings.")

        return dict(message)
