import json
from datetime import datetime
from pathlib import Path


class CommerceOpportunityEngine:

    VERSION = 1

    VALID_TYPES = {
        "affiliate",
        "lead",
        "digital_product",
        "service",
        "advertising",
    }

    VALID_STATUSES = {
        "draft",
        "active",
        "expired",
        "disabled",
        "converted",
    }

    def __init__(
        self,
        file_path="data/commerce_opportunities.json",
        audit_log=None,
        revenue_tracker=None,
        opportunity_intelligence=None,
    ):
        self.file_path = Path(file_path)
        self.audit_log = audit_log
        self.revenue_tracker = revenue_tracker
        self.opportunity_intelligence = opportunity_intelligence

        self.opportunities = []

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.load()

    # -------------------------------------------------
    # LOAD
    # -------------------------------------------------

    def load(self):

        if not self.file_path.exists():
            self.opportunities = []
            return

        try:

            data = json.loads(
                self.file_path.read_text(
                    encoding="utf-8"
                )
            )

            if isinstance(data, list):
                self.opportunities = data
            else:
                self.opportunities = []

        except (
            OSError,
            json.JSONDecodeError,
        ):
            self.opportunities = []

    # -------------------------------------------------
    # SAVE
    # -------------------------------------------------

    def save(self):

        self.file_path.write_text(
            json.dumps(
                self.opportunities,
                indent=4,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return True

    # -------------------------------------------------
    # HELPERS
    # -------------------------------------------------

    def _text(
        self,
        value,
        default="",
    ):

        if value is None:
            return default

        return str(value).strip()

    # -------------------------------------------------
    # EXISTS
    # -------------------------------------------------

    def exists(
        self,
        opportunity_id,
    ):

        opportunity_id = self._text(
            opportunity_id
        )

        return any(
            item.get("opportunity_id")
            == opportunity_id
            for item in self.opportunities
        )

    # -------------------------------------------------
    # REGISTER COMMERCE OPPORTUNITY
    # -------------------------------------------------

    def register(
        self,
        opportunity_id,
        title,
        opportunity_type,
        source,
        destination_url,
        referral_url="",
        description="",
        currency="ZAR",
        commission_rate=0,
        commission_amount=0,
        expires_at=None,
        metadata=None,
    ):

        opportunity_id = self._text(
            opportunity_id
        )

        title = self._text(title)

        opportunity_type = self._text(
            opportunity_type
        ).lower()

        source = self._text(source)

        destination_url = self._text(
            destination_url
        )

        referral_url = self._text(
            referral_url
        )

        if not opportunity_id:
            raise ValueError(
                "Commerce opportunity ID is required."
            )

        if not title:
            raise ValueError(
                "Commerce opportunity title is required."
            )

        if opportunity_type not in self.VALID_TYPES:
            raise ValueError(
                "Unsupported commerce opportunity type."
            )

        if not source:
            raise ValueError(
                "Commerce opportunity source is required."
            )

        if not destination_url:
            raise ValueError(
                "Destination URL is required."
            )

        if self.exists(opportunity_id):
            return False

        try:
            commission_rate = float(
                commission_rate
            )
        except (
            TypeError,
            ValueError,
        ):
            commission_rate = 0.0

        try:
            commission_amount = float(
                commission_amount
            )
        except (
            TypeError,
            ValueError,
        ):
            commission_amount = 0.0

        record = {
            "opportunity_id": opportunity_id,
            "title": title,
            "type": opportunity_type,
            "source": source,
            "destination_url": destination_url,
            "referral_url": referral_url,
            "description": self._text(
                description
            ),
            "currency": self._text(
                currency,
                "ZAR",
            ).upper(),
            "commission_rate": max(
                0.0,
                commission_rate,
            ),
            "commission_amount": max(
                0.0,
                commission_amount,
            ),
            "expires_at": self._text(
                expires_at
            ),
            "status": "draft",
            "click_count": 0,
            "conversion_count": 0,
            "metadata": (
                metadata
                if isinstance(metadata, dict)
                else {}
            ),
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

        self.opportunities.append(record)

        self.save()

        if self.audit_log is not None:
            self.audit_log.record(
                "Commerce opportunity created",
                category="commerce",
                data={
                    "opportunity_id": opportunity_id,
                    "title": title,
                    "type": opportunity_type,
                    "source": source,
                },
            )

        return record

    # -------------------------------------------------
    # GET
    # -------------------------------------------------

    def get(
        self,
        opportunity_id,
    ):

        opportunity_id = self._text(
            opportunity_id
        )

        for record in self.opportunities:

            if (
                record.get("opportunity_id")
                == opportunity_id
            ):
                return record

        return None

    # -------------------------------------------------
    # LIST
    # -------------------------------------------------

    def list_opportunities(self):

        return list(
            self.opportunities
        )

    # -------------------------------------------------
    # ACTIVATE
    # -------------------------------------------------

    def activate(
        self,
        opportunity_id,
    ):

        record = self.get(
            opportunity_id
        )

        if record is None:
            return False

        record["status"] = "active"
        record["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        return record

    # -------------------------------------------------
    # DISABLE
    # -------------------------------------------------

    def disable(
        self,
        opportunity_id,
    ):

        record = self.get(
            opportunity_id
        )

        if record is None:
            return False

        record["status"] = "disabled"
        record["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        return record

    # -------------------------------------------------
    # RECORD CLICK
    # -------------------------------------------------

    def record_click(
        self,
        opportunity_id,
    ):

        record = self.get(
            opportunity_id
        )

        if record is None:
            return False

        if record.get("status") != "active":
            return False

        record["click_count"] = (
            int(
                record.get(
                    "click_count",
                    0,
                )
            )
            + 1
        )

        record["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        return True

    # -------------------------------------------------
    # RECORD CONVERSION
    # -------------------------------------------------

    def record_conversion(
        self,
        opportunity_id,
        conversion_reference,
    ):

        record = self.get(
            opportunity_id
        )

        if record is None:
            return False

        record["conversion_count"] = (
            int(
                record.get(
                    "conversion_count",
                    0,
                )
            )
            + 1
        )

        record["last_conversion_reference"] = (
            self._text(
                conversion_reference
            )
        )

        record["status"] = "converted"

        record["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        return record

    # -------------------------------------------------
    # RECORD COMMISSION REVENUE
    # -------------------------------------------------

    def record_commission(
        self,
        opportunity_id,
        transaction_id,
        amount,
        verification=False,
        customer_reference=None,
        evidence=None,
        record_type="real",
    ):
        """Record verified affiliate commission as revenue."""

        record = self.get(
            opportunity_id
        )

        if record is None:
            return False

        if self.revenue_tracker is None:
            print(
                "RevenueTracker is not connected."
            )
            return False

        try:
            amount = float(amount)
        except (
            TypeError,
            ValueError,
        ):
            return False

        if amount <= 0:
            print(
                "Commission amount must be greater than zero."
            )
            return False

        transaction_id = self._text(
            transaction_id
        )

        if not transaction_id:
            print(
                "Commission transaction ID is required."
            )
            return False

        result = self.revenue_tracker.record_payment(
            transaction_id=transaction_id,
            source=record.get(
                "source",
                "affiliate",
            ),
            amount=amount,
            currency=record.get(
                "currency",
                "ZAR",
            ),
            verification=verification,
            description=(
                f"Affiliate commission: "
                f"{record.get('title', opportunity_id)}"
            ),
            category="affiliate",
            customer_reference=customer_reference,
            evidence=evidence,
            metadata={
                "commerce_opportunity_id": opportunity_id,
                "opportunity_type": record.get(
                    "type",
                    "affiliate",
                ),
                "destination_url": record.get(
                    "destination_url",
                    "",
                ),
                "referral_url": record.get(
                    "referral_url",
                    "",
                ),
            },
            record_type=record_type,
        )

        if result is not True:
            return False

        record["commission_amount"] = amount
        record["last_revenue_transaction_id"] = (
            transaction_id
        )
        record["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        return True

    # -------------------------------------------------
    # DISCOVER COMMERCE-RELEVANT OPPORTUNITIES
    # -------------------------------------------------

    def discover_opportunities(
        self,
        status=None,
        category=None,
        source=None,
        skill=None,
        project=None,
    ):
        """
        Read opportunities from OpportunityIntelligence.

        This is a read-only bridge. The existing
        OpportunityIntelligence service remains the
        authoritative opportunity store.
        """

        if self.opportunity_intelligence is None:
            print(
                "OpportunityIntelligence is not connected."
            )
            return []

        return self.opportunity_intelligence.find_opportunities(
            status=status,
            category=category,
            source=source,
            skill=skill,
            project=project,
        )

    # -------------------------------------------------
    # QUALIFY COMMERCE CANDIDATES
    # -------------------------------------------------

    def qualify_opportunities(
        self,
        status=None,
        category=None,
        source=None,
        skill=None,
        project=None,
    ):
        """
        Return OpportunityIntelligence records that have
        enough commercial information to be considered
        Commerce candidates.

        This method is read-only.

        Existing opportunity and commerce records are
        never modified by qualification.
        """

        candidates = self.discover_opportunities(
            status=status,
            category=category,
            source=source,
            skill=skill,
            project=project,
        )

        qualified = []

        for opportunity in candidates:

            opportunity_id = self._text(
                opportunity.get("opportunity_id")
            )

            title = self._text(
                opportunity.get("title")
            )

            source_value = self._text(
                opportunity.get("source")
            )

            url = self._text(
                opportunity.get("url")
            )

            estimated_amount = opportunity.get(
                "estimated_amount",
                0,
            )

            try:
                estimated_amount = float(
                    estimated_amount
                )
            except (
                TypeError,
                ValueError,
            ):
                estimated_amount = 0.0

            # Never qualify known integration/test data
            test_source = (
                "test"
                in source_value.lower()
                or "integration"
                in source_value.lower()
            )

            test_id = (
                "test"
                in opportunity_id.lower()
            )

            if test_source or test_id:
                continue

            if not opportunity_id:
                continue

            if not title:
                continue

            if not url:
                continue

            if estimated_amount <= 0:
                continue

            qualified.append(opportunity)

        return qualified

    # -------------------------------------------------
    # PROMOTE QUALIFIED OPPORTUNITY TO COMMERCE
    # -------------------------------------------------

    def promote_opportunity(
        self,
        opportunity_id,
        opportunity_type="affiliate",
        commission_rate=0,
        referral_url="",
        metadata=None,
    ):
        """
        Promote one qualified OpportunityIntelligence
        record into the Commerce opportunity store.

        The original opportunity remains authoritative
        and is never modified by this method.
        """

        if self.opportunity_intelligence is None:
            print(
                "OpportunityIntelligence is not connected."
            )
            return False

        opportunity_id = self._text(
            opportunity_id
        )

        if not opportunity_id:
            return False

        candidates = self.qualify_opportunities()

        opportunity = None

        for candidate in candidates:
            if (
                candidate.get("opportunity_id")
                == opportunity_id
            ):
                opportunity = candidate
                break

        if opportunity is None:
            print(
                "Opportunity is not commercially qualified."
            )
            return False

        if self.exists(opportunity_id):
            print(
                "Commerce opportunity already exists."
            )
            return False

        destination_url = self._text(
            opportunity.get("url")
        )

        if not destination_url:
            return False

        opportunity_type = self._text(
            opportunity_type,
            "affiliate",
        ).lower()

        if opportunity_type not in self.VALID_TYPES:
            print(
                "Unsupported commerce opportunity type."
            )
            return False

        try:
            commission_rate = float(
                commission_rate
            )
        except (
            TypeError,
            ValueError,
        ):
            commission_rate = 0.0

        estimated_amount = opportunity.get(
            "estimated_amount",
            0,
        )

        try:
            estimated_amount = float(
                estimated_amount
            )
        except (
            TypeError,
            ValueError,
        ):
            estimated_amount = 0.0

        record_metadata = {}

        if isinstance(
            opportunity.get("metadata"),
            dict,
        ):
            record_metadata.update(
                opportunity.get("metadata")
            )

        if isinstance(metadata, dict):
            record_metadata.update(metadata)

        record_metadata.update(
            {
                "opportunity_intelligence_id": (
                    opportunity_id
                ),
                "opportunity_source": (
                    opportunity.get("source", "")
                ),
                "opportunity_category": (
                    opportunity.get("category", "")
                ),
                "estimated_amount": (
                    estimated_amount
                ),
            }
        )

        return self.register(
            opportunity_id=opportunity_id,
            title=self._text(
                opportunity.get("title")
            ),
            opportunity_type=opportunity_type,
            source=self._text(
                opportunity.get("source")
            ),
            destination_url=destination_url,
            referral_url=referral_url,
            description=self._text(
                opportunity.get("description")
            ),
            currency=self._text(
                opportunity.get(
                    "currency",
                    "ZAR",
                ),
                "ZAR",
            ).upper(),
            commission_rate=commission_rate,
            commission_amount=0,
            expires_at=opportunity.get(
                "deadline"
            ),
            metadata=record_metadata,
        )

    # -------------------------------------------------
    # PROMOTE ALL QUALIFIED OPPORTUNITIES
    # -------------------------------------------------

    def promote_qualified_opportunities(
        self,
        opportunity_type="affiliate",
        commission_rate=0,
        referral_url="",
        metadata=None,
    ):
        """
        Promote all currently qualified opportunities
        into Commerce.

        Existing Commerce records are skipped.

        The OpportunityIntelligence records remain
        authoritative and are not modified.
        """

        if self.opportunity_intelligence is None:
            print(
                "OpportunityIntelligence is not connected."
            )
            return []

        qualified = self.qualify_opportunities()

        results = []

        for opportunity in qualified:

            opportunity_id = self._text(
                opportunity.get("opportunity_id")
            )

            if not opportunity_id:
                continue

            if self.exists(opportunity_id):
                results.append(
                    {
                        "opportunity_id": opportunity_id,
                        "status": "already_exists",
                    }
                )
                continue

            promoted = self.promote_opportunity(
                opportunity_id=opportunity_id,
                opportunity_type=opportunity_type,
                commission_rate=commission_rate,
                referral_url=referral_url,
                metadata=metadata,
            )

            results.append(
                {
                    "opportunity_id": opportunity_id,
                    "status": (
                        "promoted"
                        if promoted
                        else "failed"
                    ),
                }
            )

        return results

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):

        total = len(
            self.opportunities
        )

        active = sum(
            1
            for item in self.opportunities
            if item.get("status")
            == "active"
        )

        expired = sum(
            1
            for item in self.opportunities
            if item.get("status")
            == "expired"
        )

        converted = sum(
            1
            for item in self.opportunities
            if item.get("status")
            == "converted"
        )

        clicks = sum(
            int(
                item.get(
                    "click_count",
                    0,
                )
            )
            for item in self.opportunities
        )

        conversions = sum(
            int(
                item.get(
                    "conversion_count",
                    0,
                )
            )
            for item in self.opportunities
        )

        return {
            "version": self.VERSION,
            "total": total,
            "active": active,
            "expired": expired,
            "converted": converted,
            "clicks": clicks,
            "conversions": conversions,
        }
