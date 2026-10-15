"""
=========================================================
XYFUSS EVIDENCE ENGINE
=========================================================

Generation : 1
Version    : 1.0
Status     : Foundation

Purpose
-------
The Evidence Engine is responsible for collecting,
classifying, verifying, storing and reporting evidence.

Every future intelligence engine depends on this module.

Future Dependencies
-------------------
- Analysis Engine
- Mathematics Engine
- Algorithm Intelligence Engine
- Reasoning Engine
- Wisdom Engine
- Decision Engine
- Learning Engine
- Project Brain

Engineering Principles
----------------------
- Truth before assumptions.
- Evidence before conclusions.
- Explain before acting.
- Verify before learning.
- Confidence must be measurable.
"""

import json
import os
import tempfile
import uuid

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List

# =========================================================
# ENUMERATIONS
# =========================================================

class EvidenceType(Enum):
    """Classification of evidence."""

    FACT = "fact"
    OBSERVATION = "observation"
    ASSUMPTION = "assumption"
    HYPOTHESIS = "hypothesis"
    RESULT = "result"


class ConfidenceLevel(Enum):
    """Confidence assigned to evidence."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class VerificationStatus(Enum):
    """Verification state."""

    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    REJECTED = "rejected"


# =========================================================
# EVIDENCE RECORD
# =========================================================

@dataclass
class EvidenceRecord:

    title: str
    description: str

    evidence_type: EvidenceType

    confidence: ConfidenceLevel

    verification: VerificationStatus = (
        VerificationStatus.UNVERIFIED
    )

    source: str = ""

    tags: List[str] = field(
        default_factory=list
    )

    created: str = field(
        default_factory=lambda:
        datetime.now().isoformat()
    )

# =========================================================
# EVIDENCE ENGINE
# =========================================================

class EvidenceEngine:

    def __init__(
        self,
        registry=None,
        file_path="data/evidence.json"
    ):

        self.registry = registry
        self.file_path = file_path

        self.records = []
        self.load_error = None

        self.last_report = None

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        self.load_error = None

        if not os.path.exists(self.file_path):
            self.records = []
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

            if not isinstance(data, list):
                raise ValueError(
                    "Evidence history must contain a JSON list."
                )

            self.records = data

        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self.records = []
            self.load_error = exc

    def save(self):

        if self.load_error is not None:
            raise RuntimeError(
                "Evidence history could not be loaded safely; "
                "refusing to overwrite the existing file."
            ) from self.load_error

        serializable_records = []

        for record in self.records:
            item = dict(record)

            for key in (
                "evidence_type",
                "confidence",
                "verification"
            ):
                value = item.get(key)

                if isinstance(value, Enum):
                    item[key] = value.value

            serializable_records.append(item)

        folder = os.path.dirname(self.file_path)

        if folder:
            os.makedirs(folder, exist_ok=True)

        descriptor, temporary_path = tempfile.mkstemp(
            dir=folder or ".",
            prefix=".xyfuss_evidence_",
            suffix=".tmp",
        )

        try:
            with os.fdopen(
                descriptor,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    serializable_records,
                    file,
                    indent=4
                )
                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_path, self.file_path)

        except Exception:
            try:
                os.close(descriptor)
            except OSError:
                pass

            try:
                os.remove(temporary_path)
            except OSError:
                pass

            raise

    # -------------------------------------------------
    # RECORD CREATION
    # -------------------------------------------------

    def create_record(
        self,
        source,
        observation,
        classification="observation",
        confidence="LOW",
        supporting_evidence=None,
        verification=None,
        related_decision=None,
        outcome=None,
    ):
        classification_map = {
            "fact": EvidenceType.FACT,
            "observation": EvidenceType.OBSERVATION,
            "assumption": EvidenceType.ASSUMPTION,
            "hypothesis": EvidenceType.HYPOTHESIS,
            "result": EvidenceType.RESULT,
            "evidence": EvidenceType.FACT,
        }

        evidence_type = classification_map.get(
            str(classification).lower()
        )

        if evidence_type is None:
            raise ValueError(
                f"Invalid classification: {classification}"
            )

        confidence_map = {
            "LOW": ConfidenceLevel.LOW,
            "MEDIUM": ConfidenceLevel.MEDIUM,
            "HIGH": ConfidenceLevel.HIGH,
        }

        confidence_level = confidence_map.get(
            str(confidence).upper()
        )

        if confidence_level is None:
            raise ValueError(
                f"Invalid confidence: {confidence}"
            )

        verification_map = {
            None: VerificationStatus.UNVERIFIED,
            "verified": VerificationStatus.VERIFIED,
            "unverified": VerificationStatus.UNVERIFIED,
            "rejected": VerificationStatus.REJECTED,
        }

        verification_status = verification_map.get(
            str(verification).lower()
            if verification is not None
            else None
        )

        if verification_status is None:
            raise ValueError(
                f"Invalid verification: {verification}"
            )

        tags = []

        if supporting_evidence:
            tags.append("supporting_evidence")

        if related_decision:
            tags.append("related_decision")

        if outcome:
            tags.append("outcome")

        record = EvidenceRecord(
            title=str(observation),
            description=str(observation),
            evidence_type=evidence_type,
            confidence=confidence_level,
            verification=verification_status,
            source=str(source),
            tags=tags,
        )

        data = record.__dict__.copy()

        # -------------------------------------------------
        # LEGACY COMPATIBILITY FIELDS
        # -------------------------------------------------

        data["id"] = str(uuid.uuid4())
        data["timestamp"] = record.created
        data["observation"] = record.description
        data["classification"] = evidence_type.value
        data["confidence"] = confidence_level.value
        data["verification"] = verification_status.value

        if supporting_evidence:
            data["supporting_evidence"] = supporting_evidence

        if related_decision:
            data["related_decision"] = related_decision

        if outcome:
            data["outcome"] = outcome

        self.records.append(data)
        self.save()

        return data

    # -------------------------------------------------
    # GET RECORDS
    # -------------------------------------------------

    def get_records(self):
        return self.records

    # -------------------------------------------------
    # QUERY EVIDENCE
    # -------------------------------------------------

    def query_evidence(
        self,
        source=None,
        evidence_type=None,
        classification=None,
        confidence=None,
        verification=None,
        tag=None,
        text=None,
        problem_resolved=None,
        learnable=None,
        limit=None,
    ):
        """
        Query stored evidence records using existing evidence fields.

        All supplied filters are combined using AND semantics.
        Text searches title, description and observation fields.
        Returns matching records without modifying stored evidence.
        """

        records = list(self.records)

        requested_type = (
            evidence_type
            if evidence_type is not None
            else classification
        )

        if requested_type is not None:
            requested_type = str(requested_type).strip().lower()

        if confidence is not None:
            confidence = str(confidence).strip().lower()

        if verification is not None:
            verification = str(verification).strip().lower()

        if source is not None:
            source = str(source).strip().lower()

        if tag is not None:
            tag = str(tag).strip().lower()

        if text is not None:
            text = str(text).strip().lower()

        matches = []

        for record in records:
            record_source = str(
                record.get("source", "")
            ).strip().lower()

            record_type = str(
                record.get(
                    "evidence_type",
                    record.get("classification", "")
                )
            ).strip().lower()

            record_confidence = str(
                record.get("confidence", "")
            ).strip().lower()

            record_verification = str(
                record.get("verification", "")
            ).strip().lower()

            outcome = record.get("outcome", {})
            if not isinstance(outcome, dict):
                outcome = {}

            record_problem_resolved = outcome.get("problem_resolved")
            record_learnable = outcome.get("learnable")

            record_tags = [
                str(item).strip().lower()
                for item in record.get("tags", [])
            ]

            searchable_text = " ".join(
                str(record.get(field, ""))
                for field in (
                    "title",
                    "description",
                    "observation",
                )
            ).lower()

            if source is not None and record_source != source:
                continue

            if (
                requested_type is not None
                and record_type != requested_type
            ):
                continue

            if (
                confidence is not None
                and record_confidence != confidence
            ):
                continue

            if (
                verification is not None
                and record_verification != verification
            ):
                continue

            if tag is not None and tag not in record_tags:
                continue

            if text is not None and text not in searchable_text:
                continue

            if (
                problem_resolved is not None
                and record_problem_resolved != bool(problem_resolved)
            ):
                continue

            if (
                learnable is not None
                and record_learnable != bool(learnable)
            ):
                continue

            matches.append(record)

            if (
                limit is not None
                and len(matches) >= int(limit)
            ):
                break

        return matches

    # -------------------------------------------------
    # SHOW RECORDS
    # -------------------------------------------------

    def show_records(self):

        print("\n===== XYFUSS EVIDENCE RECORDS =====")

        if not self.records:
            print("No evidence records available.")
            return

        for record in self.records:

            print("\n----------------------------")
            print("Title:", record.get("title", ""))
            print(
                "Description:",
                record.get("description", "")
            )
            print(
                "Source:",
                record.get("source", "")
            )
            print(
                "Evidence Type:",
                record.get("evidence_type", "")
            )
            print(
                "Confidence:",
                record.get("confidence", "")
            )
            print(
                "Verification:",
                record.get("verification", "")
            )

    # -------------------------------------------------
    # AVAILABLE SOURCES
    # -------------------------------------------------

    def available_sources(self, registry=None):

        if registry is None:
            registry = self.registry

        if registry is None:
            return []

        services = getattr(
            registry,
            "services",
            {}
        )

        return list(services.keys())

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):

        verified = 0
        unverified = 0
        rejected = 0
        resolved = 0
        unresolved = 0
        learnable = 0
        not_learnable = 0

        for record in self.records:
            verification = str(
                record.get("verification", "")
            ).strip().lower()

            if verification == "verified":
                verified += 1
            elif verification == "unverified":
                unverified += 1
            elif verification == "rejected":
                rejected += 1

            outcome = record.get("outcome", {})
            if not isinstance(outcome, dict):
                outcome = {}

            if outcome.get("problem_resolved") is True:
                resolved += 1
            elif outcome.get("problem_resolved") is False:
                unresolved += 1

            if outcome.get("learnable") is True:
                learnable += 1
            elif outcome.get("learnable") is False:
                not_learnable += 1

        return {
            "records": len(self.records),

            "verification_counts": {
                "verified": verified,
                "unverified": unverified,
                "rejected": rejected,
            },

            "outcome_counts": {
                "resolved": resolved,
                "unresolved": unresolved,
                "learnable": learnable,
                "not_learnable": not_learnable,
            },

            "confidence_levels": [
                level.value
                for level in ConfidenceLevel
            ],

            "evidence_types": [
                evidence.value
                for evidence in EvidenceType
            ],

            "verification_statuses": [
                verification.value
                for verification in VerificationStatus
            ],

            "storage": self.file_path,
        }
