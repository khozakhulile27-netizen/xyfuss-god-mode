"""Deterministic, explainable intent routing for XYFUSS conversations.

This planner selects relevant registered specialists from the canonical manifest.
It does not infer permissions, execute actions, or replace specialist validation.
"""

import re


class ConversationIntentPlanner:
    """Map request language to a small, explainable specialist set."""

    RULES = {
        "education": ("learn", "study", "teach", "course", "matric", "exam", "school", "training", "lesson", "skill"),
        "cash": ("income", "money", "job", "work", "funding", "grant", "freelance", "earn", "business", "salary"),
        "health": ("health", "medical", "symptom", "doctor", "medicine", "wellbeing", "sleep", "nutrition", "fitness"),
        "politics_civic": ("government", "sassa", "municipality", "law", "legal", "rights", "election", "department", "public service"),
        "guidance": ("advice", "help me decide", "what should", "plan", "choice", "options", "confused", "guide", "next step"),
        "talent": ("cv", "resume", "experience", "skills", "portfolio", "career", "qualification", "strengths"),
        "safety": ("scam", "fraud", "stolen", "unsafe", "risk", "security", "password", "hacked", "approve", "permission"),
        "research_evidence": ("research", "evidence", "source", "verify", "proof", "fact check", "compare", "investigate"),
        "coding_engineering": ("code", "coding", "python", "repository", "repo", "kernel", "software", "bug", "test", "build", "developer", "xyfuss", "api", "module"),
        "execution_delivery": ("execute", "deliver", "implement", "complete the task", "deploy", "submit", "create the file", "run the task"),
        "marketing": ("marketing", "promote", "campaign", "social media", "advertise", "audience", "post content"),
        "customer_support": ("customer", "support ticket", "complaint", "refund", "client message", "service issue"),
        "payment_revenue": ("payment", "paid", "invoice", "revenue", "transaction", "order", "bank transfer", "withdraw"),
        "memory_learning": ("remember", "recall", "memory", "forget", "learn from", "previous conversation"),
        "opportunity_verification": ("legitimate", "eligibility", "deadline", "application", "opportunity", "hiring", "vacancy", "is this real"),
    }

    SAFETY_TERMS = ("send", "publish", "purchase", "pay", "transfer", "delete", "deploy", "submit", "message them", "change permissions")

    def __init__(self, agent_definitions):
        if not isinstance(agent_definitions, (list, tuple)) or not agent_definitions:
            raise ValueError("agent_definitions must be a non-empty list or tuple.")
        self.agent_definitions = tuple(dict(item) for item in agent_definitions)
        self._known_ids = {
            item.get("agent_id") for item in self.agent_definitions
            if isinstance(item.get("agent_id"), str)
        }

    @staticmethod
    def _contains(text, phrase):
        pattern = r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])"
        return re.search(pattern, text) is not None

    def plan(self, request):
        """Return relevant specialists and the reasons they were selected."""
        if not isinstance(request, str) or not request.strip():
            raise ValueError("request must be a non-empty string.")

        text = request.casefold()
        selected = []
        reasons = {}
        matched_domains = []

        for agent_id, phrases in self.RULES.items():
            matches = [phrase for phrase in phrases if self._contains(text, phrase)]
            if matches and agent_id in self._known_ids:
                selected.append(agent_id)
                reasons[agent_id] = matches[:4]
                matched_domains.append(agent_id)

        action_sensitive = any(self._contains(text, phrase) for phrase in self.SAFETY_TERMS)
        if action_sensitive and "safety" in self._known_ids and "safety" not in selected:
            selected.append("safety")
            reasons["safety"] = ["consequential-action language"]

        # General questions and short/ambiguous requests still receive a useful
        # route without fanning out to every specialist.
        if not selected:
            fallback = [agent_id for agent_id in ("guidance", "world_information") if agent_id in self._known_ids]
            selected.extend(fallback)
            for agent_id in fallback:
                reasons[agent_id] = ["general or unmatched request"]

        # Cross-domain context is useful when several specialists are involved.
        if len(selected) > 1 and "world_information" in self._known_ids and "world_information" not in selected:
            selected.append("world_information")
            reasons["world_information"] = ["cross-domain context"]

        definitions = [
            {"agent_id": item["agent_id"], "name": item.get("name", item["agent_id"])}
            for item in self.agent_definitions if item.get("agent_id") in selected
        ]
        return {
            "status": "planned",
            "selected_agent_ids": selected,
            "selected_specialists": definitions,
            "matched_domains": matched_domains,
            "selection_reasons": reasons,
            "requires_clarification": False,
            "clarifying_question": None,
            "consequential_action_language_detected": action_sensitive,
            "limitations": [
                "Routing is deterministic keyword matching, not a generative understanding model.",
                "Specialist selection does not grant permission or authorize an action.",
            ],
        }
