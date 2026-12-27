"""Evidence-led assessment and prioritisation of funding opportunities.

This module is deliberately provider-neutral and side-effect free. It assesses
structured opportunity records produced by an upstream discovery workflow; it
does not search the web, verify a funder, submit applications, contact anyone,
or promise funding.
"""
from datetime import date, datetime
from urllib.parse import urlparse


class FundingOpportunityIntelligence:
    """Assess fit, eligibility gaps, urgency, and evidence for funding calls."""

    VERSION = 1
    VALID_STATUSES = {"shortlist", "review", "monitor", "hold"}
    VALID_ELIGIBILITY = {"eligible", "ineligible", "unknown"}

    def status(self):
        """Describe the safe scope of this assessment component."""
        return {
            "version": self.VERSION,
            "status": "ready",
            "mode": "structured_assessment_only",
            "discovery_enabled": False,
            "source_verification_enabled": False,
            "application_submission_enabled": False,
            "external_actions_enabled": False,
        }

    # Never infer legal applicant type, maturity stage, or eligibility from
    # a generic default. Missing applicant facts must remain unknown.
    DEFAULT_PROFILE = {
        "country": "",
        "applicant_type": "",
        "stage": "",
        "sectors": [],
    }

    def assess(self, opportunity, applicant_profile=None, as_of=None):
        """Return a transparent assessment without changing the input record.

        Required opportunity fields are intentionally minimal: title and URL.
        Unknown eligibility facts remain unknown; they are never treated as
        permission to apply.
        """
        if not isinstance(opportunity, dict):
            return self._held("invalid_opportunity", "Opportunity must be a dictionary.")

        title = self._text(opportunity.get("title"))
        url = self._text(opportunity.get("url"))
        if not title or not self._valid_public_url(url):
            return self._held(
                "invalid_opportunity",
                "A title and valid public HTTP(S) URL are required.",
            )

        profile = dict(self.DEFAULT_PROFILE)
        if isinstance(applicant_profile, dict):
            profile.update(applicant_profile)

        today = self._as_date(as_of) or date.today()
        deadline = self._as_date(opportunity.get("deadline"))
        warnings = []
        unknowns = []
        hard_blocks = []

        if deadline is None:
            unknowns.append("deadline")
        elif deadline < today:
            hard_blocks.append("deadline_expired")

        eligibility = self._eligibility(opportunity, profile)
        if eligibility["status"] == "ineligible":
            hard_blocks.extend(eligibility["reasons"])
        elif eligibility["status"] == "unknown":
            unknowns.extend(eligibility["unknowns"])

        source_type = self._text(opportunity.get("source_type")).lower()
        source_verification = self._text(
            opportunity.get("source_verification")
        ).lower()
        source_verified = (
            source_type == "official_funder"
            and source_verification == "verified"
        )
        if not source_verified:
            warnings.append("official_source_not_verified")

        components = self._fit_components(opportunity, profile)
        score = sum(components.values())

        if hard_blocks:
            status = "hold"
        elif unknowns or not source_verified:
            status = "review"
        elif score >= 70:
            status = "shortlist"
        else:
            status = "monitor"

        days_remaining = (deadline - today).days if deadline else None
        if days_remaining is not None and 0 <= days_remaining <= 14:
            warnings.append("deadline_within_14_days")

        return {
            "version": self.VERSION,
            "opportunity_id": self._text(opportunity.get("opportunity_id")) or None,
            "title": title,
            "url": url,
            "status": status,
            "score": score,
            "score_components": components,
            "eligibility": eligibility,
            "source_assessment": {
                "source_type": source_type or "unknown",
                "source_verification": source_verification or "unknown",
                "verified_official_source": source_verified,
            },
            "deadline": deadline.isoformat() if deadline else None,
            "days_remaining": days_remaining,
            "unknowns": sorted(set(unknowns)),
            "warnings": sorted(set(warnings)),
            "blocking_reasons": sorted(set(hard_blocks)),
            "next_actions": self._next_actions(
                status, eligibility, source_verified, unknowns, hard_blocks
            ),
            "assessment_basis": (
                "Structured opportunity data and the supplied applicant profile; "
                "not an independent verification or funding decision."
            ),
        }

    def rank(self, opportunities, applicant_profile=None, as_of=None):
        """Assess and sort opportunities; preserve every result, including holds."""
        results = [
            self.assess(item, applicant_profile=applicant_profile, as_of=as_of)
            for item in opportunities
        ]
        order = {"shortlist": 0, "review": 1, "monitor": 2, "hold": 3}
        return sorted(
            results,
            key=lambda item: (
                order.get(item["status"], 4),
                -item["score"],
                item["days_remaining"] if item["days_remaining"] is not None else 10**9,
                item["title"].casefold(),
            ),
        )

    @classmethod
    def _eligibility(cls, opportunity, profile):
        reasons = []
        unknowns = []
        eligible_countries = opportunity.get("eligible_countries")
        eligible_types = opportunity.get("eligible_applicant_types")

        profile_country = cls._normal(profile.get("country"))
        profile_type = cls._normal(profile.get("applicant_type"))
        unknown_profile_values = {"", "unknown", "not provided", "unspecified"}

        if not isinstance(eligible_countries, list) or not eligible_countries:
            unknowns.append("eligible_countries")
        else:
            allowed_countries = {cls._normal(value) for value in eligible_countries}
            global_scope = bool(
                {"global", "worldwide", "international"} & allowed_countries
            )
            if not global_scope and profile_country in unknown_profile_values:
                unknowns.append("applicant_country")
            elif not global_scope and profile_country not in allowed_countries:
                reasons.append("applicant_country_not_eligible")

        if not isinstance(eligible_types, list) or not eligible_types:
            unknowns.append("eligible_applicant_types")
        elif profile_type in unknown_profile_values:
            unknowns.append("applicant_type")
        elif profile_type not in {
            cls._normal(value) for value in eligible_types
        }:
            reasons.append("applicant_type_not_eligible")

        if reasons:
            status = "ineligible"
        elif unknowns:
            status = "unknown"
        else:
            status = "eligible"

        return {
            "status": status,
            "reasons": reasons,
            "unknowns": unknowns,
        }

    @classmethod
    def _fit_components(cls, opportunity, profile):
        sectors = cls._as_list(opportunity.get("sectors"))
        profile_sectors = cls._as_list(profile.get("sectors"))
        stages = cls._as_list(opportunity.get("supported_stages"))
        profile_stage = cls._normal(profile.get("stage"))

        sector_match = bool(
            {cls._normal(x) for x in sectors}
            & {cls._normal(x) for x in profile_sectors}
        )
        stage_match = (
            profile_stage not in {"", "unknown", "not provided", "unspecified"}
            and profile_stage in {cls._normal(x) for x in stages}
        )

        geography = opportunity.get("geographic_scope")
        country = cls._normal(profile.get("country"))
        geography_values = {cls._normal(x) for x in geography} if isinstance(
            geography, list
        ) else {cls._normal(geography)}
        geography_match = bool(
            {"global", "worldwide", "international"} & geography_values
        ) or (
            country not in {"", "unknown", "not provided", "unspecified"}
            and country in geography_values
        )

        return {
            "sector_fit": 35 if sector_match else 0,
            "geographic_fit": 25 if geography_match else 0,
            "stage_fit": 20 if stage_match else 0,
            "programme_detail": cls._programme_detail_score(opportunity),
        }

    @classmethod
    def _programme_detail_score(cls, opportunity):
        fields = (
            "funding_type",
            "funding_amount",
            "currency",
            "deadline",
            "application_url",
        )
        present = sum(
            1 for field in fields
            if cls._has_value(opportunity.get(field))
        )
        return present * 4

    @staticmethod
    def _next_actions(status, eligibility, source_verified, unknowns, hard_blocks):
        if hard_blocks:
            return ["Do not apply; confirm whether the blocking condition can be corrected."]
        actions = []
        if not source_verified:
            actions.append("Verify the call and its terms through the funder's official channel.")
        if eligibility["status"] == "unknown":
            actions.append("Confirm applicant and geographic eligibility in the official call rules.")
        if "deadline" in unknowns:
            actions.append("Confirm the closing date and time zone.")
        if status == "shortlist":
            actions.append("Prepare an evidence-backed application pack for human review.")
        elif status == "monitor":
            actions.append("Review fit and missing programme details before prioritising.")
        return actions or ["Review the opportunity requirements before taking action."]

    @staticmethod
    def _valid_public_url(value):
        try:
            parsed = urlparse(value)
            return (
                parsed.scheme in {"http", "https"}
                and bool(parsed.hostname)
                and not parsed.username
                and not parsed.password
            )
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _as_date(value):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if not isinstance(value, str) or not value.strip():
            return None
        try:
            return date.fromisoformat(value.strip()[:10])
        except ValueError:
            return None

    @staticmethod
    def _as_list(value):
        if isinstance(value, str):
            return [value] if value.strip() else []
        if isinstance(value, (list, tuple, set)):
            return [item for item in value if isinstance(item, str) and item.strip()]
        return []

    @staticmethod
    def _has_value(value):
        return value is not None and value != "" and value != []

    @staticmethod
    def _text(value):
        return str(value).strip() if value is not None else ""

    @classmethod
    def _normal(cls, value):
        return cls._text(value).casefold().replace("_", " ").strip()

    @staticmethod
    def _held(code, message):
        return {
            "version": FundingOpportunityIntelligence.VERSION,
            "status": "hold",
            "score": 0,
            "score_components": {
                "sector_fit": 0,
                "geographic_fit": 0,
                "stage_fit": 0,
                "programme_detail": 0,
            },
            "eligibility": {
                "status": "unknown",
                "reasons": [],
                "unknowns": ["opportunity_record"],
            },
            "warnings": [code],
            "blocking_reasons": [message],
            "unknowns": ["opportunity_record"],
            "next_actions": ["Correct the opportunity record before assessment."],
        }
