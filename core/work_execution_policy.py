"""
Conservative policy layer for Xyfuss work execution.

This component decides whether a work opportunity is:
- AUTO_EXECUTE
- APPROVAL_REQUIRED
- HOLD

It does not execute work, approve work, contact customers, spend money,
or replace Guardian, WorkExecutionCoordinator, WorkServiceRegistry,
legitimacy assessment, or delivery verification.

Fail-closed principle:
uncertainty or missing required evidence results in approval or hold.
"""

from core.work_execution_safety import is_bounty_opportunity, bounty_execution_block


class WorkExecutionPolicy:
    VERSION = "1.0"

    AUTO_EXECUTE = "AUTO_EXECUTE"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    HOLD = "HOLD"

    VALID_DECISIONS = {
        AUTO_EXECUTE,
        APPROVAL_REQUIRED,
        HOLD,
    }

    VALID_RISK_LEVELS = {
        "low",
        "medium",
        "high",
        "unknown",
    }

    VALID_AUTONOMY = {
        "automatic",
        "approval_required",
        "manual",
        "disabled",
    }

    RISK_ORDER = {
        "low": 0,
        "medium": 1,
        "high": 2,
    }

    def __init__(self, configuration, work_service_registry):
        if configuration is None:
            raise ValueError("configuration is required.")

        if work_service_registry is None:
            raise ValueError("work_service_registry is required.")

        self.configuration = configuration
        self.work_service_registry = work_service_registry
        self.last_decision = None

    @staticmethod
    def _text(value):
        return str(value or "").strip()

    def _risk_allowed(self, service_risk):
        service_risk = self._text(service_risk).lower()
        maximum_risk = self._text(
            self.configuration.get(
                "maximum_automatic_work_risk"
            )
        ).lower()

        if service_risk not in self.RISK_ORDER:
            return False

        if maximum_risk not in self.RISK_ORDER:
            return False

        return (
            self.RISK_ORDER[service_risk]
            <= self.RISK_ORDER[maximum_risk]
        )

    def _base_checks(self, opportunity, service):
        if not isinstance(opportunity, dict):
            return False, "Opportunity must be a dictionary."

        if not isinstance(service, dict):
            return False, "Registered work service is missing."

        if service.get("status") != "available":
            return False, "Work service is not available."

        if not self.configuration.get("continuous_runtime_enabled"):
            return False, "Continuous runtime is disabled."

        if not self.configuration.get("work_execution_enabled"):
            return False, "Work execution is disabled."

        if not self.configuration.get(
            "automatic_work_execution_enabled"
        ):
            return False, "Automatic work execution is disabled."

        return True, ""

    def decide(self, opportunity):
        """
        Evaluate an opportunity and return a fail-closed execution decision.
        """
        if not isinstance(opportunity, dict):
            decision = {
                "decision": self.HOLD,
                "reason": "Opportunity must be a dictionary.",
            }
            self.last_decision = decision
            return decision

        metadata = opportunity.get("metadata")

        if not isinstance(metadata, dict):
            decision = {
                "decision": self.HOLD,
                "reason": "Opportunity metadata is missing.",
            }
            self.last_decision = decision
            return decision

        if is_bounty_opportunity(opportunity):
            blocked = bounty_execution_block(
                str(opportunity.get("opportunity_id", "")).strip()
            )
            decision = {
                "decision": self.HOLD,
                "reason": blocked["reason"],
                "opportunity_id": blocked["opportunity_id"],
                "required_controls": blocked["required_controls"],
            }
            self.last_decision = decision
            return decision

        service_match = metadata.get("service_match")

        if not isinstance(service_match, dict):
            decision = {
                "decision": self.HOLD,
                "reason": "Confirmed service match is missing.",
            }
            self.last_decision = decision
            return decision

        if service_match.get("match") is not True:
            decision = {
                "decision": self.HOLD,
                "reason": "Opportunity does not have a confirmed service match.",
            }
            self.last_decision = decision
            return decision

        service_name = self._text(
            service_match.get("service")
        )

        if not service_name:
            decision = {
                "decision": self.HOLD,
                "reason": "Matched service name is missing.",
            }
            self.last_decision = decision
            return decision

        service = self.work_service_registry.get(service_name)

        base_ok, base_reason = self._base_checks(
            opportunity,
            service,
        )

        if not base_ok:
            decision = {
                "decision": self.APPROVAL_REQUIRED,
                "reason": base_reason,
                "service": service_name,
            }
            self.last_decision = decision
            return decision

        legitimacy = opportunity.get("legitimacy_assessment")
        if not isinstance(legitimacy, dict):
            legitimacy = metadata.get("legitimacy_assessment")

        if not isinstance(legitimacy, dict):
            decision = {
                "decision": self.HOLD,
                "reason": "Legitimacy assessment is missing.",
                "service": service_name,
            }
            self.last_decision = decision
            return decision

        if legitimacy.get("status") != "pass":
            decision = {
                "decision": self.APPROVAL_REQUIRED,
                "reason": "Opportunity legitimacy has not passed.",
                "service": service_name,
                "legitimacy_status": legitimacy.get("status"),
            }
            self.last_decision = decision
            return decision

        evidence = opportunity.get("evidence_assessment")
        if not isinstance(evidence, dict):
            evidence = metadata.get("evidence_assessment")

        if not isinstance(evidence, dict):
            decision = {
                "decision": self.HOLD,
                "reason": "Evidence assessment is missing.",
                "service": service_name,
            }
            self.last_decision = decision
            return decision

        if evidence.get("status") != "supported":
            decision = {
                "decision": self.APPROVAL_REQUIRED,
                "reason": "Evidence is not sufficiently supported.",
                "service": service_name,
                "evidence_status": evidence.get("status"),
            }
            self.last_decision = decision
            return decision

        risk_level = self._text(
            service.get("risk_level", "unknown")
        ).lower()

        if risk_level not in self.VALID_RISK_LEVELS:
            decision = {
                "decision": self.HOLD,
                "reason": "Service risk level is unknown or invalid.",
                "service": service_name,
                "risk_level": risk_level,
            }
            self.last_decision = decision
            return decision

        if not self._risk_allowed(risk_level):
            decision = {
                "decision": self.APPROVAL_REQUIRED,
                "reason": "Service risk exceeds the automatic execution limit.",
                "service": service_name,
                "risk_level": risk_level,
                "maximum_automatic_work_risk": self.configuration.get(
                    "maximum_automatic_work_risk"
                ),
            }
            self.last_decision = decision
            return decision

        autonomy = self._text(
            service.get("autonomy", "approval_required")
        ).lower()

        if autonomy != "automatic":
            decision = {
                "decision": self.APPROVAL_REQUIRED,
                "reason": (
                    "The registered service does not explicitly permit "
                    "automatic execution."
                ),
                "service": service_name,
                "autonomy": autonomy,
            }
            self.last_decision = decision
            return decision

        if opportunity.get("status") != "accepted":
            decision = {
                "decision": self.APPROVAL_REQUIRED,
                "reason": (
                    "Opportunity must be accepted before execution."
                ),
                "service": service_name,
                "status": opportunity.get("status"),
            }
            self.last_decision = decision
            return decision

        decision = {
            "decision": self.AUTO_EXECUTE,
            "reason": (
                "All automatic execution policy checks passed. "
                "Guardian authorization and controlled execution "
                "remain required."
            ),
            "service": service_name,
            "risk_level": risk_level,
            "autonomy": autonomy,
        }

        self.last_decision = decision
        return decision

    def status(self):
        return {
            "version": self.VERSION,
            "available": True,
            "last_decision": self.last_decision,
        }
