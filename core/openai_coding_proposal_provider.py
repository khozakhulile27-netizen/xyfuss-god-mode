"""OpenAI-compatible coding proposal provider for XYFUSS Evolution.

The provider only proposes a bounded text patch. It never writes files,
executes commands, approves changes, or bypasses EvolutionBuildCoordinator.
"""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class OpenAICompatibleCodingProposalProvider:
    """Request a structured patch from an OpenAI-compatible Chat Completions API."""

    VERSION = "1.0.0"
    DEFAULT_ENDPOINT = "https://api.openai.com/v1/chat/completions"

    def __init__(self, api_key, model, endpoint=None, timeout=90):
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("A coding-provider API key is required.")
        if not isinstance(model, str) or not model.strip():
            raise ValueError("A coding-provider model name is required.")
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.endpoint = (endpoint or self.DEFAULT_ENDPOINT).strip()
        self.timeout = max(5, int(timeout))

    @classmethod
    def from_environment(cls):
        """Return a configured provider, or None when credentials are absent."""
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("XYFUSS_CODING_API_KEY")
        model = os.getenv("XYFUSS_CODING_MODEL")
        if not api_key or not model:
            return None
        return cls(
            api_key=api_key,
            model=model,
            endpoint=os.getenv("XYFUSS_CODING_API_URL") or cls.DEFAULT_ENDPOINT,
            timeout=os.getenv("XYFUSS_CODING_TIMEOUT", "90"),
        )

    def status(self):
        return {
            "provider": "openai_compatible_chat_completions",
            "model": self.model,
            "endpoint_configured": bool(self.endpoint),
            "credentials_configured": bool(self.api_key),
            "proposal_only": True,
        }

    @staticmethod
    def _extract_json(content):
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Coding model returned empty content.")
        value = content.strip()
        if value.startswith("```"):
            lines = value.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            value = "\n".join(lines).strip()
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as error:
            raise ValueError("Coding model response was not valid JSON.") from error
        if not isinstance(parsed, dict):
            raise ValueError("Coding model response must be a JSON object.")
        return parsed

    def propose_change(self, context):
        """Return one exact-text patch for coordinator validation and approval."""
        if not isinstance(context, dict):
            raise TypeError("Proposal context must be a dictionary.")
        recommendation = context.get("recommendation")
        snapshot = context.get("repository_snapshot", {})
        if not isinstance(recommendation, dict):
            raise ValueError("A current Evolution recommendation is required.")

        system_prompt = (
            "You are the code-proposal component of XYFUSS, an engineering "
            "intelligence system. Return ONLY a JSON object with string fields "
            "problem, target_file, old_text, new_text, and optional test_path. "
            "Propose one small, reviewable Python text replacement inside the "
            "provided project. Use source_context as the only source of existing "
            "code facts; choose target_file from those supplied paths. target_file "
            "and test_path must be relative paths. old_text must be an exact, "
            "non-empty snippet copied from that target file; "
            "new_text must be the complete replacement snippet. Do not propose "
            "shell commands, secrets, network access, dependency installation, "
            "deployment, or edits outside the project. If the context is "
            "insufficient to identify an exact safe patch, return JSON with "
            "problem explaining the limitation and empty target_file, old_text, "
            "and new_text strings."
        )
        user_payload = {
            "recommendation": recommendation,
            "project_path": context.get("project_path"),
            "repository_snapshot": snapshot,
            "source_context": context.get("source_context", {}),
            "required_output": {
                "problem": "why this change addresses the recommendation",
                "target_file": "relative Python file path",
                "old_text": "exact existing source text",
                "new_text": "replacement source text",
                "test_path": "existing test file or tests directory",
            },
        }
        body = json.dumps({
            "model": self.model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload)},
            ],
            "response_format": {"type": "json_object"},
        }).encode("utf-8")
        request = Request(
            self.endpoint,
            data=body,
            headers={
                "Authorization": "Bearer " + self.api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read(2048).decode("utf-8", errors="replace")
            raise RuntimeError(
                "Coding provider returned HTTP " + str(error.code) + ": " + detail
            ) from error
        except URLError as error:
            raise RuntimeError("Coding provider connection failed: " + str(error.reason)) from error
        except (TimeoutError, OSError) as error:
            raise RuntimeError("Coding provider request failed: " + str(error)) from error

        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError("Coding provider response did not contain a chat message.") from error
        return self._extract_json(content)
