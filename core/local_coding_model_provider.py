"""Local XYFUSS fine-tuned coding model adapter.

The adapter loads only a local checkpoint and has no network/download path.
Model output remains an untrusted proposal handled by the normal approval flow.
"""
import os
from pathlib import Path

from core.openai_coding_proposal_provider import OpenAICompatibleCodingProposalProvider


class LocalXyfussCodingModelProvider:
    VERSION = "1.0.0"

    def __init__(self, model_path, max_new_tokens=700):
        self.model_path = Path(model_path).resolve()
        if not self.model_path.is_dir():
            raise ValueError("A local XYFUSS coding model directory is required.")
        self.max_new_tokens = max(64, min(int(max_new_tokens), 2048))
        self._model = None
        self._tokenizer = None
        self._torch = None

    @classmethod
    def from_environment(cls):
        model_path = os.getenv("XYFUSS_CODING_MODEL_PATH")
        if not model_path or not Path(model_path).is_dir():
            return None
        return cls(
            model_path=model_path,
            max_new_tokens=os.getenv("XYFUSS_CODING_MAX_NEW_TOKENS", "700"),
        )

    def _load(self):
        if self._model is not None:
            return
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as error:
            raise RuntimeError(
                "Install requirements-coding-training.txt to use the local XYFUSS model."
            ) from error

        self._torch = torch
        self._tokenizer = AutoTokenizer.from_pretrained(
            str(self.model_path), local_files_only=True
        )
        self._model = AutoModelForCausalLM.from_pretrained(
            str(self.model_path), local_files_only=True
        )
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        self._model.to(self._device)
        self._model.eval()

    def status(self):
        return {
            "provider": "xyfuss_local_finetuned_causal_model",
            "version": self.VERSION,
            "model_path": str(self.model_path),
            "loaded": self._model is not None,
            "network_downloads": False,
            "proposal_only": True,
        }

    def propose_change(self, context):
        if not isinstance(context, dict):
            raise TypeError("Proposal context must be a dictionary.")
        recommendation = context.get("recommendation")
        if not isinstance(recommendation, dict):
            raise ValueError("A current Evolution recommendation is required.")

        source_context = context.get("source_context", {})
        if not isinstance(source_context, dict):
            source_context = {}
        bounded_sources = {}
        remaining = 30000
        for name, source in sorted(source_context.items()):
            if not isinstance(name, str) or not isinstance(source, str):
                continue
            if len(source) > remaining:
                continue
            bounded_sources[name] = source
            remaining -= len(source)
            if remaining <= 0:
                break

        prompt = (
            "Return one JSON object only. Required string fields: problem, "
            "target_file, old_text, new_text. Optional: test_path. "
            "Choose target_file only from source_context. old_text must be "
            "copied exactly from that file. Do not include shell commands, "
            "secrets, or unrelated changes. If no safe exact patch is possible, "
            "return empty target_file, old_text, and new_text.\\n"
            "Recommendation: " + str(recommendation)[:4000] + "\\n"
            "Source context: " + __import__("json").dumps(
                bounded_sources, ensure_ascii=False
            )
            + "\\nJSON proposal:"
        )
        self._load()
        encoded = self._tokenizer(
            prompt, return_tensors="pt", truncation=True, max_length=4096
        )
        encoded = {key: value.to(self._device) for key, value in encoded.items()}
        with self._torch.inference_mode():
            generated = self._model.generate(
                **encoded,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,
                pad_token_id=self._tokenizer.eos_token_id,
            )
        prompt_length = encoded["input_ids"].shape[1]
        response = self._tokenizer.decode(
            generated[0][prompt_length:], skip_special_tokens=True
        )
        return OpenAICompatibleCodingProposalProvider._extract_json(response)
