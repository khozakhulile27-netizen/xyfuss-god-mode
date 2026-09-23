"""Contract for connecting commerce opportunities to shared Xyfuss work flow.

This module does not execute commerce, create payments, record revenue, or
replace the canonical opportunity lifecycle. It provides a small boundary
between commerce-specific tracking and the shared work architecture.
"""


class CommerceLaneContract:
    """Describe how a commerce opportunity can participate in Xyfuss."""

    VERSION = "1.0"
    LANE = "commerce"

    REQUIRED_FIELDS = {
        "opportunity_id",
        "title",
        "source",
        "url",
        "estimated_amount",
    }

    def __init__(self, commerce_opportunity, work_service_matcher=None):
        if commerce_opportunity is None:
            raise ValueError("CommerceOpportunityEngine is required.")

        self.commerce_opportunity = commerce_opportunity
        self.work_service_matcher = work_service_matcher

    @staticmethod
    def _text(value):
        if value is None:
            return ""
        return str(value).strip()

    def validate(self, opportunity):
        """Validate a commerce opportunity without changing it."""
        if not isinstance(opportunity, dict):
            return {
                "valid": False,
                "reason": "Opportunity must be a dictionary.",
            }

        lane = self._text(opportunity.get("lane")).lower()

        metadata = opportunity.get("metadata")
        if not lane and isinstance(metadata, dict):
            lane = self._text(
                metadata.get("work_hunter_lane")
            ).lower()

        if lane != self.LANE:
            return {
                "valid": False,
                "reason": "Opportunity is not classified as commerce.",
            }

        missing = sorted(
            field
            for field in self.REQUIRED_FIELDS
            if field not in opportunity
            or (
                field != "estimated_amount"
                and not self._text(opportunity.get(field))
            )
        )

        try:
            estimated_amount = float(opportunity.get("estimated_amount", 0))
        except (TypeError, ValueError):
            estimated_amount = 0.0

        if estimated_amount <= 0:
            missing.append("estimated_amount")

        if missing:
            return {
                "valid": False,
                "reason": "Commerce opportunity is missing required information.",
                "missing": sorted(set(missing)),
            }

        return {
            "valid": True,
            "reason": "Commerce opportunity is valid.",
        }

    def find_work_service(self, opportunity):
        """Report a matching executable service without executing anything."""
        if self.work_service_matcher is None:
            return {
                "match": False,
                "reason": "No work service matcher is configured.",
            }

        match = self.work_service_matcher.best_match(opportunity)

        if not isinstance(match, dict):
            return {
                "match": False,
                "reason": "No executable work service matched.",
            }

        return match

    def promote(self, opportunity_id, **kwargs):
        """Delegate commerce promotion to the existing commerce engine."""
        return self.commerce_opportunity.promote_opportunity(
            opportunity_id=opportunity_id,
            **kwargs,
        )

    def inspect(self, opportunity):
        """Return the commerce/work boundary state without executing work."""
        validation = self.validate(opportunity)

        if not validation["valid"]:
            return {
                "contract_version": self.VERSION,
                "lane": self.LANE,
                "valid": False,
                "commerce_ready": False,
                "work_service": {
                    "match": False,
                    "reason": "Opportunity failed commerce validation.",
                },
                "validation": validation,
            }

        service_match = self.find_work_service(opportunity)

        return {
            "contract_version": self.VERSION,
            "lane": self.LANE,
            "valid": True,
            "commerce_ready": True,
            "work_service": service_match,
            "validation": validation,
        }
