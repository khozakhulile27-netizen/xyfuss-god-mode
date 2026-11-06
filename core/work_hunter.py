import hashlib
import json
import os
from datetime import datetime


class WorkHunter:
    """
    Shared work-discovery orchestration for Xyfuss.

    Hunting lanes:
    - commerce
    - coding
    - xyfuss_capability
    - bounty (discovery and review only; execution is blocked)

    This first version is discovery/matching only.
    It does not apply for work, accept contracts, execute jobs,
    spend money, or perform external consequential actions.
    """

    VERSION = 1

    VALID_LANES = {
        "commerce",
        "coding",
        "xyfuss_capability",
        "bounty",
    }

    VALID_ACTIONS = {
        "reject",
        "hold",
        "approval_required",
    }

    def __init__(
        self,
        work_service_registry,
        work_service_matcher,
        opportunity_intelligence=None,
        collector=None,
        evidence_engine=None,
        legitimacy_assessor=None,
        approval_service=None,
        requirement_investigator=None,
        file_path="data/work_candidates.json",
    ):
        self.work_service_registry = work_service_registry
        self.work_service_matcher = work_service_matcher
        self.opportunity_intelligence = opportunity_intelligence
        self.collector = collector
        self.evidence_engine = evidence_engine
        self.legitimacy_assessor = legitimacy_assessor
        self.approval_service = approval_service
        self.requirement_investigator = requirement_investigator
        self.file_path = file_path

        self.candidates = []
        self.last_candidate = None

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):
        if not os.path.exists(self.file_path):
            self.candidates = []
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            self.candidates = (
                data if isinstance(data, list) else []
            )

        except (
            OSError,
            json.JSONDecodeError,
        ):
            self.candidates = []

    def save(self):
        folder = os.path.dirname(self.file_path)

        if folder:
            os.makedirs(
                folder,
                exist_ok=True,
            )

        with open(
            self.file_path,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                self.candidates,
                file,
                indent=4,
                ensure_ascii=False,
            )

    # -------------------------------------------------
    # HELPERS
    # -------------------------------------------------

    @staticmethod
    def _text(value, default=""):
        if value is None:
            return default

        return str(value).strip()

    @staticmethod
    def _normalise_lane(lane):
        return str(lane or "").strip().lower()

    @staticmethod
    def _candidate_id(source, url, title):
        raw = "|".join(
            [
                str(source or "").strip().lower(),
                str(url or "").strip(),
                str(title or "").strip().lower(),
            ]
        )

        digest = hashlib.sha256(
            raw.encode("utf-8")
        ).hexdigest()[:16]

        return "work_" + digest

    # -------------------------------------------------
    # DUPLICATE REVIEW
    # -------------------------------------------------

    @staticmethod
    def _normalise_duplicate_text(value):
        import re
        from html import unescape

        text = unescape(str(value or ""))
        text = re.sub(r"<[^>]+>", " ", text)
        return " ".join(text.strip().lower().split())

    def _duplicate_similarity(self, first, second):
        from difflib import SequenceMatcher

        first_text = self._normalise_duplicate_text(first)
        second_text = self._normalise_duplicate_text(second)

        if not first_text or not second_text:
            return 0.0

        return SequenceMatcher(
            None,
            first_text,
            second_text,
        ).ratio()

    def review_possible_duplicate(self, record):
        if not isinstance(record, dict):
            return {
                "status": "not_checked",
                "reason": "record_invalid",
            }

        metadata = (
            record.get("metadata")
            if isinstance(record.get("metadata"), dict)
            else {}
        )

        company = self._normalise_duplicate_text(
            metadata.get("company")
        )

        title = self._normalise_duplicate_text(
            record.get("title")
        )

        description = self._normalise_duplicate_text(
            record.get("description")
        )

        if not company or not title:
            return {
                "status": "not_checked",
                "reason": "insufficient_identity_fields",
            }

        best_match = None
        best_similarity = 0.0

        for existing in self.candidates:
            if not isinstance(existing, dict):
                continue

            if existing.get("candidate_id") == record.get(
                "candidate_id"
            ):
                continue

            existing_metadata = (
                existing.get("metadata")
                if isinstance(
                    existing.get("metadata"),
                    dict,
                )
                else {}
            )

            existing_company = self._normalise_duplicate_text(
                existing_metadata.get("company")
            )

            if not existing_company or existing_company != company:
                continue

            existing_title = self._normalise_duplicate_text(
                existing.get("title")
            )

            title_similarity = self._duplicate_similarity(
                title,
                existing_title,
            )

            description_similarity = self._duplicate_similarity(
                description,
                existing.get("description"),
            )

            similarity = (
                (title_similarity * 0.4)
                + (description_similarity * 0.6)
            )

            if similarity > best_similarity:
                best_similarity = similarity
                best_match = existing

        if best_match is None:
            return {
                "status": "not_duplicate",
                "similarity": 0.0,
            }

        if best_similarity >= 0.90:
            return {
                "status": "possible_duplicate",
                "similarity": round(
                    best_similarity,
                    4,
                ),
                "matched_candidate_id": best_match.get(
                    "candidate_id"
                ),
                "matched_url": best_match.get("url"),
                "review_required": True,
            }

        return {
            "status": "not_duplicate",
            "similarity": round(
                best_similarity,
                4,
            ),
        }

    # -------------------------------------------------
    # CANDIDATE VALIDATION
    # -------------------------------------------------

    def validate_candidate_input(self, candidate):
        if not isinstance(candidate, dict):
            return {
                "valid": False,
                "errors": ["candidate must be a dictionary"],
            }

        errors = []

        lane = self._normalise_lane(
            candidate.get("lane")
        )

        if lane not in self.VALID_LANES:
            errors.append(
                "lane must be commerce, coding, xyfuss_capability, or bounty (discovery only)"
            )

        if not self._text(candidate.get("title")):
            errors.append("title is required")

        if not self._text(candidate.get("source")):
            errors.append("source is required")

        return {
            "valid": not errors,
            "errors": errors,
        }

    # -------------------------------------------------
    # BASIC EVIDENCE CHECK
    # -------------------------------------------------

    def assess_evidence(self, candidate):
        evidence = candidate.get("evidence")

        if not isinstance(evidence, list):
            evidence = []

        url = self._text(candidate.get("url"))

        evidence_count = len(
            [
                item
                for item in evidence
                if isinstance(item, dict)
            ]
        )

        has_source = bool(
            self._text(candidate.get("source"))
        )

        has_url = bool(url)

        verified_evidence_count = sum(
            1
            for item in evidence
            if isinstance(item, dict)
            and self._text(item.get("verification")).lower() == "verified"
        )

        if has_source and has_url and verified_evidence_count > 0:
            status = "supported"
        elif has_source and has_url:
            status = "partial"
        else:
            status = "insufficient"

        return {
            "status": status,
            "evidence_count": evidence_count,
            "verified_evidence_count": verified_evidence_count,
            "has_source": has_source,
            "has_url": has_url,
        }

    # -------------------------------------------------
    # SERVICE MATCHING
    # -------------------------------------------------

    def match_service(self, candidate):
        try:
            result = self.work_service_matcher.best_match(
                candidate
            )
        except Exception as exc:
            return {
                "match": False,
                "error": type(exc).__name__,
                "message": str(exc),
            }

        if not result:
            return {
                "match": False,
                "service": None,
                "capability": None,
                "executor": None,
            }

        return result

    # -------------------------------------------------
    # HUNT CANDIDATE
    # -------------------------------------------------

    # -------------------------------------------------
    # RECORD REQUIREMENT CLARIFICATION
    # -------------------------------------------------

    def record_requirement_clarification(
        self,
        candidate_id,
        clarification,
        source="owner_clarification",
        confirmation_source="owner_explicit",
    ):
        """Record clarification evidence and re-run candidate qualification."""

        if self.evidence_engine is None:
            raise RuntimeError(
                "EvidenceEngine is not connected."
            )

        if self.requirement_investigator is None:
            raise RuntimeError(
                "WorkRequirementInvestigator is not connected."
            )

        clarification = self._text(clarification)
        if not clarification:
            raise ValueError(
                "clarification is required."
            )

        candidate = next(
            (
                item
                for item in self.candidates
                if item.get("candidate_id") == candidate_id
            ),
            None,
        )

        if candidate is None:
            raise ValueError(
                "candidate not found: " + self._text(candidate_id)
            )

        evidence_record = self.evidence_engine.create_record(
            source=source,
            observation=clarification,
            classification="observation",
            confidence="MEDIUM",
            verification="unverified",
            supporting_evidence={
                "candidate_id": candidate_id,
                "confirmation_source": confirmation_source,
            },
        )

        metadata = (
            dict(candidate.get("metadata"))
            if isinstance(candidate.get("metadata"), dict)
            else {}
        )

        original_request = self._text(
            metadata.get("requirement_request")
            or candidate.get("description")
            or candidate.get("title")
        )

        combined_request = "\n\n".join(
            part
            for part in (
                original_request,
                "Clarification provided:\n" + clarification,
            )
            if part
        )

        requirement_specification = (
            self.requirement_investigator.investigate(
                request=combined_request[:5000],
                source=self._text(candidate.get("source")),
                url=self._text(candidate.get("url")),
                metadata={
                    "request_type": "work_requirement_clarification",
                    "candidate_id": candidate_id,
                    "confirmation_source": confirmation_source,
                },
            )
        )

        metadata["requirement_request"] = original_request
        metadata["requirement_specification"] = (
            requirement_specification
        )
        metadata.setdefault(
            "requirement_clarifications",
            [],
        )

        metadata["requirement_clarifications"].append(
            {
                "clarification": clarification,
                "source": source,
                "confirmation_source": confirmation_source,
                "evidence_id": evidence_record.get("id"),
                "recorded_at": datetime.now().isoformat(),
            }
        )

        metadata["requirement_evidence"] = (
            requirement_specification.get(
                "requirement_evidence",
                [],
            )
        )

        updated_candidate = dict(candidate)
        updated_candidate["metadata"] = metadata

        existing_evidence = (
            updated_candidate.get("evidence")
            if isinstance(
                updated_candidate.get("evidence"),
                list,
            )
            else []
        )

        clarification_evidence = {
            "id": evidence_record.get("id"),
            "timestamp": evidence_record.get("timestamp"),
            "observation": evidence_record.get("observation"),
            "classification": evidence_record.get("classification"),
            "confidence": evidence_record.get("confidence"),
            "verification": evidence_record.get("verification"),
            "source": evidence_record.get("source"),
            "tags": evidence_record.get("tags", []),
            "supporting_evidence": evidence_record.get(
                "supporting_evidence",
                {},
            ),
        }

        updated_candidate["evidence"] = (
            existing_evidence + [clarification_evidence]
        )

        return self.hunt_candidate(updated_candidate)

    def hunt_candidate(self, candidate):
        validation = self.validate_candidate_input(
            candidate
        )

        if not validation["valid"]:
            raise ValueError(
                "; ".join(validation["errors"])
            )

        lane = self._normalise_lane(
            candidate.get("lane")
        )

        title = self._text(
            candidate.get("title")
        )

        source = self._text(
            candidate.get("source")
        )

        url = self._text(
            candidate.get("url")
        )

        candidate_id = (
            self._text(candidate.get("candidate_id"))
            or self._candidate_id(
                source,
                url,
                title,
            )
        )

        evidence_assessment = self.assess_evidence(
            candidate
        )

        service_match = self.match_service(
            candidate
        )

        if self.legitimacy_assessor is not None:
            legitimacy_assessment = (
                self.legitimacy_assessor.assess(candidate)
            )
        else:
            legitimacy_assessment = {
                "status": "hold",
                "risk_level": "unknown",
                "confidence": "LOW",
                "reasons": [
                    "legitimacy assessor is not configured"
                ],
                "warning_signals": [
                    "legitimacy_assessor_unavailable"
                ],
                "required_checks": [
                    "configure opportunity legitimacy assessment"
                ],
                "recommendation": "hold",
            }

        candidate_metadata = (
            candidate.get("metadata")
            if isinstance(candidate.get("metadata"), dict)
            else {}
        )
        current_availability = candidate_metadata.get(
            "current_availability"
        )
        temporal_hold = current_availability in {
            "expired",
            "closed",
            "stale",
        }

        candidate_metadata = (
            candidate.get("metadata")
            if isinstance(candidate.get("metadata"), dict)
            else {}
        )

        qualification = (
            candidate_metadata.get("qualification")
            if isinstance(candidate_metadata.get("qualification"), dict)
            else {}
        )

        qualified = bool(
            qualification.get("qualified")
        )

        requirement_specification = (
            candidate_metadata.get(
                "requirement_specification",
                {},
            )
            if isinstance(
                candidate_metadata.get(
                    "requirement_specification"
                ),
                dict,
            )
            else {}
        )

        if (
            qualified
            and not temporal_hold
            and evidence_assessment["status"] == "supported"
            and service_match.get("match")
            and legitimacy_assessment.get("status") == "pass"
            and legitimacy_assessment.get("recommendation")
            == "approval_required"
        ):
            next_action = "approval_required"
        elif (
            qualified
            and not temporal_hold
            and evidence_assessment["status"] == "supported"
            and service_match.get("match")
            and legitimacy_assessment.get("status") == "review"
            and legitimacy_assessment.get("recommendation")
            == "human_review"
        ):
            next_action = "approval_required"
        else:
            next_action = "hold"

        record = {
            "candidate_id": candidate_id,
            "lane": lane,
            "title": title,
            "source": source,
            "description": self._text(
                candidate.get("description")
            ),
            "url": url,
            "estimated_amount": max(
                0.0,
                float(
                    candidate.get(
                        "estimated_amount",
                        0,
                    )
                    or 0
                ),
            ),
            "currency": self._text(
                candidate.get(
                    "currency",
                    "ZAR",
                ),
                "ZAR",
            ).upper(),
            "category": self._text(
                candidate.get(
                    "category",
                    lane,
                ),
                lane,
            ),
            "skills": (
                candidate.get("skills")
                if isinstance(
                    candidate.get("skills"),
                    list,
                )
                else []
            ),
            "evidence": (
                candidate.get("evidence")
                if isinstance(
                    candidate.get("evidence"),
                    list,
                )
                else []
            ),
            "evidence_assessment": evidence_assessment,
            "qualification": qualification,
            "requirement_evidence": requirement_specification.get(
                "requirement_evidence", []
            ),
            "unknown_requirements": requirement_specification.get(
                "unknowns", []
            ),
            "investigation_status": requirement_specification.get(
                "investigation_status"
            ),
            "investigation_confidence": requirement_specification.get(
                "confidence"
            ),
            "service_match": service_match,
            "legitimacy_assessment": legitimacy_assessment,
            "next_action": next_action,
            "status": "candidate",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "metadata": (
                candidate.get("metadata")
                if isinstance(
                    candidate.get("metadata"),
                    dict,
                )
                else {}
            ),
        }

        existing = next(
            (
                item
                for item in self.candidates
                if item.get("candidate_id")
                == candidate_id
            ),
            None,
        )

        if existing is None:
            self.candidates.append(record)
        else:
            existing_metadata = existing.get("metadata")
            record_metadata = record.get("metadata")

            if isinstance(existing_metadata, dict):
                if not isinstance(record_metadata, dict):
                    record_metadata = {}
                    record["metadata"] = record_metadata

                promotion_approval = existing_metadata.get("promotion_approval")
                if isinstance(promotion_approval, dict):
                    record_metadata["promotion_approval"] = promotion_approval

            existing.update(record)
            record = existing

        duplicate_review = self.review_possible_duplicate(
            record
        )
        record["duplicate_review"] = duplicate_review

        if duplicate_review.get("status") == "possible_duplicate":
            record["next_action"] = "hold"

        self.last_candidate = record
        self.save()

        return record

    # -------------------------------------------------
    # REQUEST CANDIDATE PROMOTION APPROVAL
    # -------------------------------------------------

    def request_candidate_promotion(self, candidate_id):
        """Create a scoped human approval request for candidate promotion."""
        if self.approval_service is None:
            raise RuntimeError(
                "ApprovalService is not connected."
            )

        candidate = next(
            (
                item
                for item in self.candidates
                if item.get("candidate_id")
                == self._text(candidate_id)
            ),
            None,
        )

        if candidate is None:
            return None

        if candidate.get("next_action") != "approval_required":
            return {
                "status": "approval_not_required",
                "candidate_id": candidate["candidate_id"],
                "reason": "candidate_not_ready_for_approval",
            }

        active_approval = self.approval_service.find_active(
            "promote_work_candidate",
            candidate["candidate_id"],
        )
        if active_approval is not None:
            return {
                "status": "approval_already_pending",
                "candidate_id": candidate["candidate_id"],
                "approval_id": active_approval.get("approval_id"),
                "reason": "An active approval request already exists.",
            }

        approved_record = self.approval_service.find_approved(
            "promote_work_candidate",
            candidate["candidate_id"],
        )
        if approved_record is not None:
            return {
                "status": "approval_already_granted",
                "candidate_id": candidate["candidate_id"],
                "approval_id": approved_record.get("approval_id"),
                "reason": "A valid approval already exists for this candidate.",
            }

        approval = self.approval_service.create_request(
            action="promote_work_candidate",
            scope=f"work_candidate:{candidate['candidate_id']}",
            reason=(
                "Promote a verified Work Hunter candidate into "
                "OpportunityIntelligence."
            ),
            risk=candidate.get("legitimacy_assessment", {}).get("risk_level", ""),
            opportunity_id=candidate["candidate_id"],
            metadata={
                "candidate_id": candidate["candidate_id"],
                "lane": candidate.get("lane"),
                "service_match": candidate.get("service_match", {}),
            },
        )

        notified = self.approval_service.notify_request(approval)

        metadata = candidate.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
            candidate["metadata"] = metadata

        metadata["promotion_approval"] = {
            "approval_id": approval["approval_id"],
            "status": "awaiting_approval",
        }
        self.save()

        return {
            "status": "approval_required",
            "candidate_id": candidate["candidate_id"],
            "approval_id": approval["approval_id"],
            "token": approval["token"],
            "notified": notified,
        }

    def renew_expired_candidate_promotion(self, candidate_id):
        """Manually renew a candidate's expired promotion approval request."""
        if self.approval_service is None:
            raise RuntimeError("ApprovalService is not connected.")

        candidate_id = self._text(candidate_id)
        candidate = next(
            (
                item
                for item in self.candidates
                if item.get("candidate_id") == candidate_id
            ),
            None,
        )
        if candidate is None:
            return {
                "status": "candidate_not_found",
                "candidate_id": candidate_id,
            }

        if candidate.get("next_action") != "approval_required":
            return {
                "status": "approval_not_required",
                "candidate_id": candidate_id,
                "reason": "candidate_not_ready_for_approval",
            }

        metadata = candidate.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}

        previous = metadata.get("promotion_approval")
        if not isinstance(previous, dict):
            return {
                "status": "previous_approval_not_found",
                "candidate_id": candidate_id,
            }

        previous_id = self._text(previous.get("approval_id"))
        old_approval = self.approval_service.get(previous_id)
        if old_approval is None:
            return {
                "status": "previous_approval_not_found",
                "candidate_id": candidate_id,
            }

        expected_scope = f"work_candidate:{candidate_id}"
        if (
            old_approval.get("action") != "promote_work_candidate"
            or old_approval.get("scope") != expected_scope
            or old_approval.get("opportunity_id") != candidate_id
        ):
            return {
                "status": "previous_approval_scope_mismatch",
                "candidate_id": candidate_id,
            }

        if old_approval.get("approved") is True:
            return {
                "status": "approval_already_granted",
                "candidate_id": candidate_id,
                "approval_id": previous_id,
                "reason": "Previously approved requests cannot be renewed.",
            }

        if old_approval.get("status") not in {
            "awaiting_approval",
            "expired",
        }:
            return {
                "status": "approval_not_renewable",
                "candidate_id": candidate_id,
                "reason": "The previous approval was already resolved.",
            }

        if not self.approval_service._is_expired(old_approval):
            return {
                "status": "approval_not_expired",
                "candidate_id": candidate_id,
                "approval_id": previous_id,
                "reason": "The previous approval has not expired.",
            }

        return self.request_candidate_promotion(candidate_id)

    # -------------------------------------------------
    # REGISTER VERIFIED OPPORTUNITY
    # -------------------------------------------------

    def register_opportunity(
        self,
        candidate_id,
        approved=False,
        approval_id=None,
    ):
        """
        Promote a Work Hunter candidate into the existing
        authoritative OpportunityIntelligence store.

        This method does not accept the opportunity or execute work.
        """

        if self.opportunity_intelligence is None:
            raise RuntimeError(
                "OpportunityIntelligence is not connected."
            )

        candidate = next(
            (
                item
                for item in self.candidates
                if item.get("candidate_id")
                == self._text(candidate_id)
            ),
            None,
        )

        if candidate is None:
            return None

        if candidate.get("next_action") != "approval_required":
            return {
                "status": "not_registered",
                "reason": "candidate_not_ready_for_approval",
                "candidate_id": candidate["candidate_id"],
            }

        if self.approval_service is None:
            raise RuntimeError(
                "ApprovalService is not connected."
            )

        if not approval_id:
            return {
                "status": "not_registered",
                "reason": "approval_id_required",
                "candidate_id": candidate["candidate_id"],
            }

        approval_result = self.approval_service.consume(
            approval_id=approval_id,
            action="promote_work_candidate",
            opportunity_id=candidate["candidate_id"],
        )

        if not approval_result.get("consumed"):
            return {
                "status": "not_registered",
                "reason": approval_result.get(
                    "reason",
                    "candidate_promotion_approval_required",
                ),
                "candidate_id": candidate["candidate_id"],
                "approval_id": approval_id,
            }

        opportunity_id = (
            "opp_"
            + candidate["candidate_id"].replace(
                "work_",
                "",
            )
        )

        result = self.opportunity_intelligence.register(
            opportunity_id=opportunity_id,
            title=candidate["title"],
            source=candidate["source"],
            description=candidate.get(
                "description",
                "",
            ),
            url=candidate.get(
                "url",
                "",
            ),
            estimated_amount=candidate.get(
                "estimated_amount",
                0,
            ),
            currency=candidate.get(
                "currency",
                "ZAR",
            ),
            category=candidate.get(
                "category",
                candidate.get("lane", "general"),
            ),
            evidence=candidate.get(
                "evidence",
                [],
            ),
            metadata={
                **(
                    candidate.get("metadata")
                    if isinstance(
                        candidate.get("metadata"),
                        dict,
                    )
                    else {}
                ),
                "work_hunter_candidate_id": candidate[
                    "candidate_id"
                ],
                "work_hunter_lane": candidate.get(
                    "lane"
                ),
                "service_match": candidate.get(
                    "service_match",
                    {},
                ),
                "evidence_assessment": candidate.get(
                    "evidence_assessment",
                    {},
                ),
                "legitimacy_assessment": candidate.get(
                    "legitimacy_assessment",
                    {},
                ),
            },
            deadline=candidate.get(
                "deadline"
            ),
            project=candidate.get(
                "project",
                "",
            ),
            skills=candidate.get(
                "skills",
                [],
            ),
        )

        return result

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):
        return {
            "version": self.VERSION,
            "candidate_count": len(
                self.candidates
            ),
            "last_candidate": (
                self.last_candidate
                is not None
            ),
            "lanes": sorted(
                self.VALID_LANES
            ),
            "mode": "discovery_and_matching_only",
        }
