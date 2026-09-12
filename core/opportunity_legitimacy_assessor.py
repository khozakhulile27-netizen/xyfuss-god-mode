"""
Conservative legitimacy and risk assessment for discovered work opportunities.

This component does not discover opportunities, collect pages, apply for work,
accept contracts, execute jobs, or make a final human decision.

It interprets evidence already attached to an opportunity candidate and returns
a structured recommendation for the existing WorkHunter decision gate.
"""


class OpportunityLegitimacyAssessor:
    """Assess opportunity legitimacy signals conservatively."""

    VERSION = 1

    VALID_STATUSES = {
        "pass",
        "review",
        "hold",
    }

    VALID_RISK_LEVELS = {
        "low",
        "medium",
        "high",
        "unknown",
    }

    def assess(self, candidate):
        """
        Assess an opportunity candidate using existing evidence and metadata.

        The assessor does not prove legitimacy. A passing result means only that
        no blocking risk signal was found in the evidence currently available.
        """
        if not isinstance(candidate, dict):
            return self._result(
                status="hold",
                risk_level="high",
                confidence="HIGH",
                reasons=["candidate must be a dictionary"],
                warning_signals=["invalid_candidate"],
                required_checks=["provide a valid opportunity candidate"],
                recommendation="hold",
            )

        evidence = candidate.get("evidence")
        evidence = evidence if isinstance(evidence, list) else []

        metadata = candidate.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}

        url = self._text(candidate.get("url"))
        source = self._text(candidate.get("source"))

        reasons = []
        warning_signals = []
        required_checks = []

        if not source:
            warning_signals.append("missing_source")

        if not url:
            warning_signals.append("missing_url")

        if not evidence:
            warning_signals.append("no_supporting_evidence")

        verification_values = {
            self._text(item.get("verification")).lower()
            for item in evidence
            if isinstance(item, dict)
            and self._text(item.get("verification"))
        }

        confidence_values = {
            self._text(item.get("confidence")).upper()
            for item in evidence
            if isinstance(item, dict)
            and self._text(item.get("confidence"))
        }

        if "rejected" in verification_values:
            warning_signals.append("rejected_verification")

        if "verified" in verification_values:
            reasons.append("at least one supplied evidence item is verified")
        else:
            required_checks.append("independent verification of the opportunity")

        application_mode = self._text(
            metadata.get("application_mode")
        ).lower()

        availability_status = self._text(
            metadata.get("availability_status")
        ).lower()

        if availability_status in {"closed", "expired"}:
            warning_signals.append(
                f"opportunity_{availability_status}"
            )

        if application_mode == "unknown":
            required_checks.append("confirm how the opportunity is applied for")

        if warning_signals:
            status = "hold"
            risk_level = "high" if any(
                signal in {
                    "rejected_evidence",
                    "rejected_verification",
                    "opportunity_closed",
                    "opportunity_expired",
                }
                for signal in warning_signals
            ) else "medium"
            recommendation = "hold"
        elif not evidence or not url:
            status = "hold"
            risk_level = "unknown"
            recommendation = "hold"
        elif "verified" not in verification_values:
            status = "review"
            risk_level = "medium"
            recommendation = "human_review"
        else:
            status = "pass"
            risk_level = "low"
            recommendation = "approval_required"

        if confidence_values == {"HIGH"}:
            confidence = "HIGH"
        elif "MEDIUM" in confidence_values:
            confidence = "MEDIUM"
        else:
            confidence = "LOW"

        if not reasons:
            reasons.append(
                "assessment is based only on currently available opportunity evidence"
            )

        return self._result(
            status=status,
            risk_level=risk_level,
            confidence=confidence,
            reasons=reasons,
            warning_signals=warning_signals,
            required_checks=required_checks,
            recommendation=recommendation,
        )

    @staticmethod
    def _text(value, default=""):
        if value is None:
            return default
        return str(value).strip()

    @classmethod
    def _result(
        cls,
        status,
        risk_level,
        confidence,
        reasons,
        warning_signals,
        required_checks,
        recommendation,
    ):
        return {
            "status": status,
            "risk_level": risk_level,
            "confidence": confidence,
            "reasons": reasons,
            "warning_signals": warning_signals,
            "required_checks": required_checks,
            "recommendation": recommendation,
        }
