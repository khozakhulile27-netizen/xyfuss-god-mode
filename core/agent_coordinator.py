"""Bounded in-process dispatcher for registered XYFUSS agents.

This is a transport/dispatch foundation, not an autonomous planner or security
boundary. Runtime authorisation and human approval remain separate controls.
"""

from core.agent_message import AgentMessageValidator
from core.agent_response import AgentResponseError, AgentResponseValidator


class AgentCoordinatorError(RuntimeError):
    """Raised when an agent message or response cannot be handled safely."""


class AgentCoordinator:
    def __init__(
        self,
        agent_registry,
        message_validator=AgentMessageValidator,
        response_validator=AgentResponseValidator,
        trusted_sender_ids=(),
    ):
        if agent_registry is None:
            raise ValueError("agent_registry is required.")
        self.agent_registry = agent_registry
        self.message_validator = message_validator
        self.response_validator = response_validator
        self.trusted_sender_ids = tuple(trusted_sender_ids)
        self._handlers = {}

    def register_handler(self, agent_id, handler):
        """Attach one callable to an already registered agent identity."""
        if not isinstance(agent_id, str) or not self.agent_registry.exists(agent_id):
            raise AgentCoordinatorError(f"Unknown agent: {agent_id}")
        if not callable(handler):
            raise AgentCoordinatorError("handler must be callable.")
        key = agent_id.lower()
        if key in self._handlers:
            raise AgentCoordinatorError(f"Handler already registered: {key}")
        self._handlers[key] = handler

    def unregister_handler(self, agent_id):
        """Remove a handler without deleting its agent identity."""
        if not isinstance(agent_id, str):
            return False
        return self._handlers.pop(agent_id.lower(), None) is not None

    def has_handler(self, agent_id):
        return isinstance(agent_id, str) and agent_id.lower() in self._handlers

    def dispatch(self, message):
        """Validate, dispatch, and validate the recipient's structured response."""
        try:
            validated = self.message_validator.validate(
                message,
                agent_registry=self.agent_registry,
                trusted_sender_ids=self.trusted_sender_ids,
            )
        except (TypeError, ValueError) as exc:
            raise AgentCoordinatorError(f"Message rejected: {exc}") from exc

        recipient = validated["recipient_agent"]
        handler = self._handlers.get(recipient)
        if handler is None:
            raise AgentCoordinatorError(
                f"No handler registered for recipient: {recipient}"
            )

        try:
            result = handler(validated)
        except Exception as exc:
            raise AgentCoordinatorError(
                f"Agent handler failed for {recipient}: {exc}"
            ) from exc

        try:
            result = self.response_validator.validate(result)
        except (TypeError, ValueError) as exc:
            raise AgentCoordinatorError(f"Agent response rejected: {exc}") from exc

        if result["task_id"] != validated["task_id"]:
            raise AgentCoordinatorError("Agent response task_id does not match request.")
        if result["agent_id"] != recipient:
            raise AgentCoordinatorError("Agent response agent_id does not match recipient.")

        return result
