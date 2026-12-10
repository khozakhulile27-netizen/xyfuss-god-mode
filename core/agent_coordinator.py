"""Bounded in-process dispatcher for registered XYFUSS agents.

This is a transport/dispatch foundation, not an autonomous planner or security
boundary. Runtime authorisation and human approval remain separate controls.
"""

from core.agent_message import AgentMessageValidator


class AgentCoordinatorError(RuntimeError):
    """Raised when an agent message cannot be dispatched safely."""


class AgentCoordinator:
    def __init__(self, agent_registry, message_validator=AgentMessageValidator):
        if agent_registry is None:
            raise ValueError("agent_registry is required.")
        self.agent_registry = agent_registry
        self.message_validator = message_validator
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
        """Validate and synchronously dispatch one message to its recipient."""
        try:
            validated = self.message_validator.validate(
                message,
                agent_registry=self.agent_registry,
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

        if not isinstance(result, dict):
            raise AgentCoordinatorError(
                f"Agent handler for {recipient} must return a dictionary."
            )
        return result
