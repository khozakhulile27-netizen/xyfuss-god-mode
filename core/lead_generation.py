import json
import os
from datetime import datetime


class LeadGenerationEngine:

    VERSION = 1

    VALID_STATUSES = {
        "new",
        "contacted",
        "qualified",
        "converted",
        "rejected",
    }

    def __init__(
        self,
        file_path="data/leads.json",
        customer_intelligence=None,
        opportunity_intelligence=None,
        audit_log=None,
    ):
        self.file_path = file_path

        self.customer_intelligence = (
            customer_intelligence
        )

        self.opportunity_intelligence = (
            opportunity_intelligence
        )

        self.audit_log = audit_log

        self.leads = []

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(self.file_path):
            self.leads = []
            return

        try:

            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:

                data = json.load(file)

            self.leads = (
                data
                if isinstance(data, list)
                else []
            )

        except (
            OSError,
            json.JSONDecodeError,
        ):

            self.leads = []

    def save(self):

        folder = os.path.dirname(
            self.file_path
        )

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
                self.leads,
                file,
                indent=4,
                ensure_ascii=False,
            )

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

    def _score(self, value):

        try:
            value = int(value)
        except (
            TypeError,
            ValueError,
        ):
            value = 0

        return max(
            0,
            min(
                100,
                value,
            ),
        )

    # -------------------------------------------------
    # DUPLICATE SAFETY
    # -------------------------------------------------

    def exists(
        self,
        lead_id,
    ):

        lead_id = self._text(
            lead_id
        )

        return any(
            lead.get("lead_id")
            == lead_id
            for lead in self.leads
        )

    # -------------------------------------------------
    # GET LEAD
    # -------------------------------------------------

    def get(
        self,
        lead_id,
    ):

        lead_id = self._text(
            lead_id
        )

        for lead in self.leads:

            if (
                lead.get("lead_id")
                == lead_id
            ):
                return lead

        return None

    # -------------------------------------------------
    # CAPTURE LEAD
    # -------------------------------------------------

    def capture_lead(
        self,
        lead_id,
        name,
        company="",
        email="",
        phone="",
        source="unknown",
        description="",
        score=0,
        metadata=None,
    ):

        lead_id = self._text(
            lead_id
        )

        name = self._text(
            name
        )

        company = self._text(
            company
        )

        email = self._text(
            email
        )

        phone = self._text(
            phone
        )

        source = self._text(
            source,
            "unknown",
        )

        description = self._text(
            description
        )

        if not lead_id:
            raise ValueError(
                "Lead ID is required."
            )

        if not name:
            raise ValueError(
                "Lead name is required."
            )

        if self.exists(lead_id):
            return False

        now = datetime.now().isoformat()

        record = {
            "lead_id": lead_id,
            "name": name,
            "company": company,
            "contact": {
                "email": email,
                "phone": phone,
            },
            "source": source,
            "description": description,
            "score": self._score(score),
            "status": "new",
            "customer_id": None,
            "opportunity_id": None,
            "history": [
                {
                    "event": "lead_captured",
                    "timestamp": now,
                }
            ],
            "metadata": (
                metadata
                if isinstance(metadata, dict)
                else {}
            ),
            "created_at": now,
            "updated_at": now,
        }

        self.leads.append(record)

        self.save()

        if self.audit_log is not None:

            self.audit_log.record(
                "Lead captured",
                category="lead",
                data={
                    "lead_id": lead_id,
                    "name": name,
                    "source": source,
                },
            )

        return record

    # -------------------------------------------------
    # QUALIFY LEAD
    # -------------------------------------------------

    def qualify_lead(
        self,
        lead_id,
        score=None,
        details=None,
    ):

        lead = self.get(
            lead_id
        )

        if lead is None:
            return None

        if score is not None:
            lead["score"] = self._score(
                score
            )

        lead["status"] = "qualified"

        now = datetime.now().isoformat()

        lead.setdefault(
            "history",
            [],
        ).append(
            {
                "event": "lead_qualified",
                "timestamp": now,
                "details": (
                    details
                    if isinstance(
                        details,
                        dict,
                    )
                    else {}
                ),
            }
        )

        lead["updated_at"] = now

        self.save()

        if self.audit_log is not None:

            self.audit_log.record(
                "Lead qualified",
                category="lead",
                data={
                    "lead_id": lead_id,
                    "score": lead.get(
                        "score",
                        0,
                    ),
                },
            )

        return lead

    # -------------------------------------------------
    # ADD HISTORY
    # -------------------------------------------------

    def add_history(
        self,
        lead_id,
        event,
        details=None,
    ):

        lead = self.get(
            lead_id
        )

        if lead is None:
            return None

        now = datetime.now().isoformat()

        history_record = {
            "event": self._text(
                event
            ),
            "timestamp": now,
            "details": (
                details
                if isinstance(
                    details,
                    dict,
                )
                else {}
            ),
        }

        lead.setdefault(
            "history",
            [],
        ).append(
            history_record
        )

        lead["updated_at"] = now

        self.save()

        return history_record

    # -------------------------------------------------
    # CONVERT LEAD → CUSTOMER
    # -------------------------------------------------

    def convert_lead(
        self,
        lead_id,
        customer_id=None,
        customer_type="one_time",
        notes="",
    ):

        lead = self.get(
            lead_id
        )

        if lead is None:
            return None

        if (
            lead.get("status")
            == "converted"
            and lead.get("customer_id")
        ):
            return False

        if self.customer_intelligence is None:
            raise RuntimeError(
                "CustomerIntelligence is not connected."
            )

        if not customer_id:

            customer_id = (
                "CUST-"
                + self._text(
                    lead_id
                )
            )

        existing_customer = (
            self.customer_intelligence.get_customer(
                customer_id
            )
        )

        if existing_customer is None:

            customer = (
                self.customer_intelligence.register_customer(
                    customer_id=customer_id,
                    name=lead.get(
                        "name",
                        "",
                    ),
                    company=lead.get(
                        "company",
                        "",
                    ),
                    email=lead.get(
                        "contact",
                        {},
                    ).get(
                        "email",
                        "",
                    ),
                    phone=lead.get(
                        "contact",
                        {},
                    ).get(
                        "phone",
                        "",
                    ),
                    customer_type=customer_type,
                    status="prospect",
                    notes=(
                        notes
                        or lead.get(
                            "description",
                            "",
                        )
                    ),
                )
            )

        else:

            customer = existing_customer

        lead["customer_id"] = customer_id
        lead["status"] = "converted"

        now = datetime.now().isoformat()

        lead.setdefault(
            "history",
            [],
        ).append(
            {
                "event": "lead_converted",
                "timestamp": now,
                "details": {
                    "customer_id": customer_id,
                },
            }
        )

        lead["updated_at"] = now

        self.save()

        if self.audit_log is not None:

            self.audit_log.record(
                "Lead converted to customer",
                category="lead",
                data={
                    "lead_id": lead_id,
                    "customer_id": customer_id,
                },
            )

        return customer

    # -------------------------------------------------
    # CONVERT LEAD → OPPORTUNITY
    # -------------------------------------------------

    def create_opportunity(
        self,
        lead_id,
        opportunity_id,
        title=None,
        category="lead",
        estimated_amount=0,
        currency="ZAR",
        url="",
        project="",
        skills=None,
        evidence=None,
        metadata=None,
    ):

        lead = self.get(
            lead_id
        )

        if lead is None:
            return None

        if self.opportunity_intelligence is None:
            raise RuntimeError(
                "OpportunityIntelligence is not connected."
            )

        customer_id = lead.get(
            "customer_id"
        )

        if not customer_id:

            customer = self.convert_lead(
                lead_id
            )

            if customer is None:
                return None

            customer_id = lead.get(
                "customer_id"
            )

        opportunity_title = (
            title
            or (
                "Lead opportunity: "
                + lead.get(
                    "name",
                    lead_id,
                )
            )
        )

        result = (
            self.opportunity_intelligence.register(
                opportunity_id=opportunity_id,
                title=opportunity_title,
                source=lead.get(
                    "source",
                    "lead_generation",
                ),
                description=lead.get(
                    "description",
                    "",
                ),
                url=url,
                estimated_amount=estimated_amount,
                currency=currency,
                category=category,
                evidence=(
                    evidence
                    if isinstance(
                        evidence,
                        list,
                    )
                    else []
                ),
                metadata={
                    "lead_id": lead_id,
                    **(
                        metadata
                        if isinstance(
                            metadata,
                            dict,
                        )
                        else {}
                    ),
                },
                project=project,
                skills=(
                    skills
                    if isinstance(
                        skills,
                        list,
                    )
                    else []
                ),
                customer_id=customer_id,
            )
        )

        if result is False:
            return False

        lead["opportunity_id"] = (
            opportunity_id
        )

        now = datetime.now().isoformat()

        lead.setdefault(
            "history",
            [],
        ).append(
            {
                "event": "opportunity_created",
                "timestamp": now,
                "details": {
                    "opportunity_id": (
                        opportunity_id
                    ),
                },
            }
        )

        lead["updated_at"] = now

        self.save()

        return result

    # -------------------------------------------------
    # LIST LEADS
    # -------------------------------------------------

    def list_leads(
        self,
        status=None,
    ):

        if status is None:
            return list(
                self.leads
            )

        status = self._text(
            status
        ).lower()

        return [
            lead
            for lead in self.leads
            if lead.get(
                "status"
            ) == status
        ]

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):

        totals = {
            status: 0
            for status in self.VALID_STATUSES
        }

        for lead in self.leads:

            status = lead.get(
                "status",
                "new",
            )

            if status in totals:
                totals[status] += 1

        print(
            "\n===== LEAD GENERATION ====="
        )

        print(
            "Total leads:",
            len(self.leads),
        )

        for status in sorted(
            totals
        ):

            print(
                f"{status}:",
                totals[status],
            )

        return totals
