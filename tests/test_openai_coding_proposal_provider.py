import json
import unittest
from unittest.mock import patch

from core.openai_coding_proposal_provider import OpenAICompatibleCodingProposalProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class OpenAICompatibleCodingProposalProviderTests(unittest.TestCase):
    def test_environment_requires_key_and_model(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(OpenAICompatibleCodingProposalProvider.from_environment())

    def test_parses_structured_patch_response(self):
        expected = {
            "problem": "Add a focused regression test.",
            "target_file": "module.py",
            "old_text": "VALUE = 1",
            "new_text": "VALUE = 2",
            "test_path": "tests",
        }
        payload = {"choices": [{"message": {"content": json.dumps(expected)}}]}
        provider = OpenAICompatibleCodingProposalProvider("test-key", "test-model")
        with patch(
            "core.openai_coding_proposal_provider.urlopen",
            return_value=FakeResponse(payload),
        ) as request:
            result = provider.propose_change({
                "recommendation": {"id": "test-gap"},
                "project_path": "/tmp/project",
                "repository_snapshot": {},
            })
        self.assertEqual(result, expected)
        self.assertIn("Bearer test-key", request.call_args.args[0].headers.values())
        sent = json.loads(request.call_args.args[0].data.decode("utf-8"))
        user_message = json.loads(sent["messages"][1]["content"])
        self.assertEqual(
            user_message["source_context"],
            {},
        )

    def test_rejects_non_json_model_output(self):
        payload = {"choices": [{"message": {"content": "not json"}}]}
        provider = OpenAICompatibleCodingProposalProvider("test-key", "test-model")
        with patch(
            "core.openai_coding_proposal_provider.urlopen",
            return_value=FakeResponse(payload),
        ):
            with self.assertRaises(ValueError):
                provider.propose_change({"recommendation": {"id": "gap"}})


if __name__ == "__main__":
    unittest.main()
