"""Verified coding examples for the XYFUSS-owned model training pipeline.

Only independently verified, learnable patches are eligible. The dataset is
append-only JSONL and is deliberately separate from general solution memory.
"""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\\s*[:=]\\s*['\"]?[^\\s'\";,]{8,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)bearer\\s+[a-z0-9._~+/-]{12,}"),
)


class CodingTrainingDataset:
    """Store bounded patch episodes only after evidence proves success."""

    VERSION = 1

    def __init__(self, file_path=None):
        self.file_path = Path(
            file_path or os.getenv(
                "XYFUSS_CODING_DATASET_PATH",
                "data/coding_training/verified_patches.jsonl",
            )
        )

    @staticmethod
    def _contains_secret(*values):
        text = "\\n".join(str(value or "") for value in values)
        return any(pattern.search(text) for pattern in _SECRET_PATTERNS)

    def record_verified_patch(
        self, *, problem, target_file, old_text, new_text,
        verification, evidence_summary=None,
    ):
        """Append one training example, or return a safe rejection result."""
        if not isinstance(verification, dict):
            return {"recorded": False, "reason": "verification_missing"}
        if not (
            verification.get("success") is True
            and verification.get("problem_resolved") is True
            and verification.get("learnable") is True
        ):
            return {"recorded": False, "reason": "verification_not_eligible"}

        fields = (problem, target_file, old_text, new_text)
        if not all(isinstance(value, str) and value.strip() for value in fields):
            return {"recorded": False, "reason": "patch_fields_incomplete"}
        if len(problem) > 4000 or len(target_file) > 500 or len(old_text) > 12000 or len(new_text) > 12000:
            return {"recorded": False, "reason": "patch_exceeds_dataset_limits"}
        if self._contains_secret(problem, target_file, old_text, new_text):
            return {"recorded": False, "reason": "possible_secret_detected"}

        record = {
            "schema_version": self.VERSION,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "instruction": problem.strip(),
            "target_file": target_file.strip(),
            "input_code": old_text,
            "target_patch": new_text,
            "verification": {
                "success": True,
                "problem_resolved": True,
                "learnable": True,
                "evidence_summary": str(evidence_summary or "")[:2000],
            },
        }
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False, sort_keys=True)
        with self.file_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\\n")
            handle.flush()
            os.fsync(handle.fileno())
        return {"recorded": True, "record_id": record["created_at"], "path": str(self.file_path)}

    def count(self):
        if not self.file_path.is_file():
            return 0
        with self.file_path.open("r", encoding="utf-8") as handle:
            return sum(1 for line in handle if line.strip())
