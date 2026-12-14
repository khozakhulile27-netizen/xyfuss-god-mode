"""Bounded in-process dispatcher for registered XYFUSS agents.

This is a transport/dispatch foundation, not an autonomous planner or security
boundary. Runtime authorisation and human approval remain separate controls.
"""

from core.agent_message import AgentMessageValidator
from core.agent_response import AgentResponseError, AgentResponseValidator
from core.handler_names import SPECIALIST_HANDLER_NAMES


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
        self._handler_aliases = {
            alias: agent_id
            for agent_id, aliases in SPECIALIST_HANDLER_NAMES.items()
            for alias in aliases
        }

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

    def resolve_handler_name(self, name):
        """Resolve an agent ID or any documented handler-name alias to its agent ID."""
        if not isinstance(name, str):
            return None
        key = name.strip().lower()
        if self.agent_registry.exists(key):
            return key
        return self._handler_aliases.get(key)

    def handler_names(self, agent_id=None):
        """Return documented aliases without changing the registered handler."""
        if agent_id is None:
            return {
                key: tuple(names)
                for key, names in SPECIALIST_HANDLER_NAMES.items()
            }
        resolved = self.resolve_handler_name(agent_id)
        if resolved is None:
            return ()
        return tuple(SPECIALIST_HANDLER_NAMES.get(resolved, ()))

    def get_handler(self, name):
        """Return a registered callable by agent ID or documented alias."""
        agent_id = self.resolve_handler_name(name)
        if agent_id is None:
            return None
        return self._handlers.get(agent_id)

    def unregister_handler(self, agent_id):
        """Remove a handler without deleting its agent identity."""
        resolved = self.resolve_handler_name(agent_id)
        if resolved is None:
            return False
        return self._handlers.pop(resolved, None) is not None

    def has_handler(self, agent_id):
        resolved = self.resolve_handler_name(agent_id)
        return resolved is not None and resolved in self._handlers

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
