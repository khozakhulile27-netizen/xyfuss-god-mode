"""XYFUSS Opportunity-to-Delivery Intelligence (ODI).

Coordinates existing challenge, evidence, validation, and audit services.
ODI does not promise funding, submit applications, or call work complete
without recorded artifacts and explicit validation evidence.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class OpportunityDeliveryIntelligence:
    VERSION = 1

    def __init__(
        self,
        challenge_registry,
        evidence_engine,
        evidence_evaluator,
        audit_log=None,
        event_bus=None,
        timeout=8,
    ):
        if challenge_registry is None:
            raise ValueError("challenge_registry is required")
        if evidence_engine is None:
            raise ValueError("evidence_engine is required")
        if evidence_evaluator is None:
            raise ValueError("evidence_evaluator is required")
        self.challenge_registry = challenge_registry
        self.evidence_engine = evidence_engine
        self.evidence_evaluator = evidence_evaluator
        self.audit_log = audit_log
        self.event_bus = event_bus
        self.timeout = max(1, min(int(timeout), 20))

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _emit(self, event, data):
        if self.event_bus is not None:
            self.event_bus.publish(event, data)

    def _audit(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(event, category="opportunity_delivery_intelligence", data=data)

    def _get(self, challenge_id):
        return self.challenge_registry.get(str(challenge_id))

    def _append_evidence(self, challenge, record):
        evidence = list(challenge.get("evidence", []))
        evidence.append(record)
        return self.challenge_registry.update(
            challenge["challenge_id"],
            evidence=evidence,
        )

    def record_artifact(self, challenge_id, title, path, artifact_type="deliverable"):
        """Record a real file by path, size, and SHA-256; presence is not quality proof."""
        challenge = self._get(challenge_id)
        title = str(title).strip()
        artifact_path = Path(path).expanduser()
        if not title:
            raise ValueError("Artifact title is required.")
        if not artifact_path.is_file():
            raise FileNotFoundError("Artifact file does not exist.")
        digest = hashlib.sha256()
        size = 0
        with artifact_path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
                size += len(chunk)
        record = {
            "evidence_id": "artifact_" + digest.hexdigest()[:16],
            "kind": "artifact",
            "artifact_type": str(artifact_type),
            "title": title,
            "path": str(artifact_path.resolve()),
            "sha256": digest.hexdigest(),
            "size_bytes": size,
            "status": "present_unverified",
            "verified": False,
            "recorded_at": self._now(),
            "limitations": [
                "File existence and hash are recorded; content quality and challenge compliance are not established."
            ],
        }
        self._append_evidence(challenge, record)
        self.evidence_engine.create_record(
            source=str(artifact_path.resolve()),
            observation=json.dumps(record, ensure_ascii=False),
            classification="observation",
            confidence="MEDIUM",
            verification="unverified",
            related_decision=challenge_id,
        )
        self._audit("odi.artifact_recorded", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "sha256": record["sha256"],
        })
        self._emit("odi.artifact_recorded", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "status": record["status"],
        })
        return record

    def verify_artifact_integrity(self, challenge_id, evidence_id):
        """Re-hash a recorded artifact; verifies identity/integrity, not quality."""
        challenge = self._get(challenge_id)
        evidence = list(challenge.get("evidence", []))
        for index, item in enumerate(evidence):
            if not isinstance(item, dict) or item.get("evidence_id") != evidence_id:
                continue
            if item.get("kind") != "artifact":
                raise ValueError("Evidence record is not a build artifact.")
            path = Path(item.get("path", ""))
            if not path.is_file():
                item["verified"] = False
                item["status"] = "missing"
                item["verified_at"] = self._now()
                self.challenge_registry.update(challenge_id, evidence=evidence)
                return dict(item)
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            passed = digest.hexdigest() == item.get("sha256")
            item["verified"] = passed
            item["status"] = "integrity_verified" if passed else "integrity_mismatch"
            item["verified_at"] = self._now()
            item["limitations"] = [
                "Hash comparison verifies that the recorded file has not changed; it does not prove correctness, safety, or compliance with challenge requirements."
            ]
            self.challenge_registry.update(challenge_id, evidence=evidence)
            self._audit("odi.artifact_integrity_checked", {
                "challenge_id": challenge_id,
                "evidence_id": evidence_id,
                "verified": passed,
            })
            self._emit("odi.artifact_integrity_checked", {
                "challenge_id": challenge_id,
                "evidence_id": evidence_id,
                "verified": passed,
            })
            return dict(item)
        raise KeyError("artifact evidence record not found")

    def record_demo_journey(self, challenge_id, name, execution_evidence, steps):
        """Record results from a real browser-driven demo journey test."""
        challenge = self._get(challenge_id)
        if not isinstance(steps, list) or not steps:
            raise ValueError("At least one tested demo journey step is required.")
        normalized_steps = []
        for step in steps:
            if not isinstance(step, dict) or not str(step.get("name", "")).strip():
                raise ValueError("Every demo journey step requires a name.")
            normalized_steps.append({
                "name": str(step["name"])[:200],
                "passed": step.get("passed") is True,
                "detail": str(step.get("detail", ""))[:1000],
            })
        evaluation = self.evidence_evaluator.evaluate(execution_evidence)
        passed = evaluation.get("sufficient") is True and all(
            item["passed"] for item in normalized_steps
        )
        record = {
            "evidence_id": "journey_" + hashlib.sha256(
                (str(challenge_id) + str(name) + self._now()).encode("utf-8")
            ).hexdigest()[:16],
            "kind": "demo_journey_test",
            "name": str(name).strip() or "Unnamed demo journey",
            "status": "passed" if passed else "failed",
            "verified": passed,
            "steps": normalized_steps,
            "evaluation": evaluation,
            "recorded_at": self._now(),
            "limitations": [
                "Journey results must come from an actual browser-driven test run; an HTTP smoke test alone is insufficient."
            ],
        }
        self._append_evidence(challenge, record)
        self.evidence_engine.create_record(
            source="odi.demo_journey_test",
            observation=json.dumps(record, ensure_ascii=False),
            classification="result" if passed else "observation",
            confidence="HIGH" if passed else "LOW",
            verification="verified" if passed else "unverified",
            related_decision=challenge_id,
        )
        self._audit("odi.demo_journey_recorded", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "status": record["status"],
        })
        self._emit("odi.demo_journey_recorded", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "status": record["status"],
        })
        return record

    def record_validation(self, challenge_id, name, execution_evidence, check_type="project_test_execution"):
        """Evaluate evidence produced by a real controlled check; never infer from a claim alone."""
        challenge = self._get(challenge_id)
        if not isinstance(execution_evidence, dict):
            raise TypeError("execution_evidence must be a dictionary.")
        if check_type == "project_test_execution":
            evaluation = self.evidence_evaluator.evaluate_problem(
                problem="Verify that the project test suite passes without regression failures.",
                evidence=execution_evidence,
                check_type=check_type,
            )
            evaluation = {
                **evaluation,
                "sufficient": evaluation.get("problem_resolved") is True,
            }
        else:
            evaluation = self.evidence_evaluator.evaluate(execution_evidence)
        record = {
            "evidence_id": "validation_" + hashlib.sha256(
                (str(challenge_id) + str(name) + self._now()).encode("utf-8")
            ).hexdigest()[:16],
            "kind": "validation",
            "name": str(name).strip() or "Unnamed validation",
            "check_type": str(check_type),
            "status": "passed" if evaluation.get("sufficient") else "failed",
            "verified": bool(evaluation.get("sufficient")),
            "evaluation": evaluation,
            "execution": {
                "command": str(execution_evidence.get("command", ""))[:500],
                "return_code": execution_evidence.get("return_code"),
                "timed_out": bool(execution_evidence.get("timed_out", False)),
                "stdout": str(execution_evidence.get("stdout", ""))[-4000:],
                "stderr": str(execution_evidence.get("stderr", ""))[-2000:],
            },
            "recorded_at": self._now(),
            "limitations": [
                "This records the supplied execution result; the caller must obtain it from the actual controlled test run."
            ],
        }
        self._append_evidence(challenge, record)
        self.evidence_engine.create_record(
            source="odi.controlled_validation",
            observation=json.dumps(record, ensure_ascii=False),
            classification="result" if record["verified"] else "observation",
            confidence="HIGH" if record["verified"] else "LOW",
            verification="verified" if record["verified"] else "unverified",
            related_decision=challenge_id,
        )
        self._audit("odi.validation_recorded", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "status": record["status"],
        })
        self._emit("odi.validation_recorded", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "status": record["status"],
        })
        return record

    def test_demo_url(self, challenge_id, url, expected_text=None):
        """Perform a real HTTPS GET smoke test; HTTP success is not a functional demo test."""
        challenge = self._get(challenge_id)
        parsed = urlparse(str(url).strip())
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Demo URL must be an absolute HTTPS URL.")
        if parsed.username or parsed.password:
            raise ValueError("Demo URL must not contain embedded credentials.")
        request = Request(
            url,
            headers={"User-Agent": "XYFUSS-ODI-Demo-Check/1.0"},
            method="GET",
        )
        status_code = None
        matched = None
        error = None
        try:
            with urlopen(request, timeout=self.timeout) as response:
                status_code = int(response.status)
                body = response.read(1024 * 1024).decode("utf-8", errors="replace")
            matched = (
                str(expected_text) in body
                if expected_text is not None
                else None
            )
            passed = status_code == 200 and matched is not False
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            passed = False
            error = type(exc).__name__ + ": " + str(exc)[:300]
        record = {
            "evidence_id": "demo_" + hashlib.sha256(
                (str(challenge_id) + str(url) + self._now()).encode("utf-8")
            ).hexdigest()[:16],
            "kind": "demo_smoke_test",
            "url": str(url),
            "status": "passed" if passed else "failed",
            "verified": bool(passed),
            "http_status": status_code,
            "expected_text": expected_text,
            "expected_text_found": matched,
            "error": error,
            "tested_at": self._now(),
            "test_scope": "HTTPS reachability and optional expected-text check only",
            "limitations": [
                "A successful HTTP smoke test does not prove that interactive demo workflows work or that judges can complete them."
            ],
        }
        self._append_evidence(challenge, record)
        self.evidence_engine.create_record(
            source="odi.demo_smoke_test",
            observation=json.dumps(record, ensure_ascii=False),
            classification="result" if passed else "observation",
            confidence="HIGH" if passed else "LOW",
            verification="verified" if passed else "unverified",
            related_decision=challenge_id,
        )
        self._audit("odi.demo_smoke_tested", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "status": record["status"],
            "url": str(url),
        })
        self._emit("odi.demo_smoke_tested", {
            "challenge_id": challenge_id,
            "evidence_id": record["evidence_id"],
            "status": record["status"],
        })
        return record

    def readiness_report(self, challenge_id):
        """Report evidence-backed readiness without upgrading challenge status."""
        challenge = self._get(challenge_id)
        evidence = challenge.get("evidence", [])
        evidence = evidence if isinstance(evidence, list) else []
        artifacts = [item for item in evidence if isinstance(item, dict) and item.get("kind") == "artifact"]
        # Re-check previously recorded hashes at report time so a file changed
        # after its first integrity check cannot remain marked ready.
        evidence_changed = False
        for artifact in artifacts:
            if artifact.get("status") != "integrity_verified":
                continue
            artifact_path = Path(artifact.get("path", ""))
            current_hash = None
            if artifact_path.is_file():
                digest = hashlib.sha256()
                with artifact_path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                current_hash = digest.hexdigest()
            still_matches = current_hash is not None and current_hash == artifact.get("sha256")
            if not still_matches:
                artifact["verified"] = False
                artifact["status"] = "missing" if current_hash is None else "integrity_mismatch"
                artifact["verified_at"] = self._now()
                evidence_changed = True
        if evidence_changed:
            self.challenge_registry.update(challenge_id, evidence=evidence)
        validations = [item for item in evidence if isinstance(item, dict) and item.get("kind") == "validation"]
        demos = [item for item in evidence if isinstance(item, dict) and item.get("kind") == "demo_smoke_test"]
        journeys = [item for item in evidence if isinstance(item, dict) and item.get("kind") == "demo_journey_test"]
        official_url = str(challenge.get("source_url", "")).strip()
        requirements = challenge.get("requirements", [])
        deliverables = challenge.get("deliverables", [])
        blockers = []
        if not official_url.startswith("https://"):
            blockers.append("Official challenge source URL is missing or is not HTTPS.")
        if not requirements:
            blockers.append("Challenge requirements have not been recorded.")
        if not deliverables:
            blockers.append("Required deliverables have not been recorded.")
        if not any(item.get("verified") is True and item.get("status") == "integrity_verified" for item in artifacts):
            blockers.append("No build artifact has passed a recorded integrity check.")
        if not any(item.get("verified") is True and item.get("status") == "passed" for item in validations):
            blockers.append("No passing validation evidence has been recorded.")
        if not any(item.get("verified") is True and item.get("status") == "passed" for item in demos):
            blockers.append("No passing demo URL smoke test has been recorded.")
        if not any(item.get("verified") is True and item.get("status") == "passed" for item in journeys):
            blockers.append("No passing browser-driven demo journey test has been recorded.")
        status = "ready_for_owner_review" if not blockers else "incomplete"
        return {
            "capability": "XYFUSS Opportunity-to-Delivery Intelligence",
            "version": self.VERSION,
            "challenge_id": challenge_id,
            "challenge_title": challenge.get("title"),
            "status": status,
            "submission_ready": not blockers,
            "owner_approval_required": True,
            "source": {
                "url": official_url or None,
                "status": "provided_not_independently_authenticated" if official_url else "missing",
            },
            "counts": {
                "requirements": len(requirements),
                "deliverables": len(deliverables),
                "artifacts": len(artifacts),
                "validations": len(validations),
                "demo_smoke_tests": len(demos),
                "demo_journey_tests": len(journeys),
            },
            "blockers": blockers,
            "limitations": [
                "A ready report means the minimum recorded ODI gates passed; it is not a guarantee of funding, winning, eligibility, or judge approval.",
                "Demo URL smoke tests do not replace end-to-end functional tests with judge-like user journeys.",
                "Owner review and approval are required before any external submission.",
            ],
        }
