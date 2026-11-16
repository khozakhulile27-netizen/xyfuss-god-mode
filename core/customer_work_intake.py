import uuid
from datetime import datetime


class CustomerWorkIntake:
    """
    Convert an incoming customer work request into a tracked opportunity.

    This component only performs intake and registration.
    It does not accept work, execute work, deliver work, or process
    payments.
    """

    VERSION = "1.2"

    def __init__(
        self,
        customer_intelligence,
        opportunity_intelligence,
        notifications=None,
        approval_service=None,
        requirement_investigator=None,
        audit_log=None,
    ):
        if customer_intelligence is None:
            raise ValueError(
                "Customer intelligence service is required."
            )

        if opportunity_intelligence is None:
            raise ValueError(
                "Opportunity intelligence service is required."
            )

        self.customer_intelligence = customer_intelligence
        self.opportunity_intelligence = opportunity_intelligence
        self.notifications = notifications
        self.approval_service = approval_service
        self.requirement_investigator = requirement_investigator
        self.audit_log = audit_log

    @staticmethod
    def _text(value, default=""):
        if value is None:
            return default

        return str(value).strip()

    def _customer_id(self):
        return (
            "CUS-"
            + uuid.uuid4().hex[:12].upper()
        )

    def _opportunity_id(self):
        return (
            "OPP-"
            + uuid.uuid4().hex[:12].upper()
        )

    def submit_request(
        self,
        request,
        customer_id="",
        customer_name="",
        company="",
        email="",
        phone="",
        estimated_amount=0,
        currency="ZAR",
        category="customer_work",
        skills=None,
        authorize_email_delivery=False,
    ):
        request = self._text(request)

        customer_id = self._text(customer_id)
        customer_name = self._text(customer_name)
        company = self._text(company)
        email = self._text(email)
        phone = self._text(phone)
        currency = self._text(
            currency,
            "ZAR",
        ).upper()
        category = self._text(
            category,
            "customer_work",
        )

        if not request:
            raise ValueError(
                "Customer work request is required."
            )

        if len(request) > 5000:
            raise ValueError(
                "Customer work request is too long."
            )

        if not customer_id and not customer_name:
            raise ValueError(
                "Customer name or customer ID is required."
            )

        if customer_id:
            customer = (
                self.customer_intelligence.get_customer(
                    customer_id
                )
            )

            if customer is None:
                raise ValueError(
                    "Customer ID was not found."
                )

        else:
            customer_id = self._customer_id()

            customer = (
                self.customer_intelligence.register_customer(
                    customer_id=customer_id,
                    name=customer_name,
                    company=company,
                    email=email,
                    phone=phone,
                    customer_type="one_time",
                    status="prospect",
                    notes="Created from customer work intake.",
                )
            )

            if customer is False:
                raise ValueError(
                    "Customer could not be registered."
                )

        try:
            amount = float(
                estimated_amount or 0
            )
        except (TypeError, ValueError) as error:
            raise ValueError(
                "Estimated amount must be numeric."
            ) from error

        if amount < 0:
            raise ValueError(
                "Estimated amount cannot be negative."
            )

        opportunity_id = self._opportunity_id()
        now = datetime.now().isoformat()

        metadata = {
            "source": "customer_work_intake",
            "customer_work_request": request,
            "intake_timestamp": now,
            "intake_status": "awaiting_owner_review",
        }

        investigation = None
        if self.requirement_investigator is not None:
            investigation = self.requirement_investigator.investigate(
                request=request,
                source="customer_work_intake",
                metadata={
                    "customer_id": customer_id,
                    "opportunity_id": opportunity_id,
                },
            )
            metadata["requirement_investigation"] = investigation

            if self.audit_log is not None:
                self.audit_log.record(
                    event="Customer work requirements investigated",
                    category="customer_work_intake",
                    data={
                        "customer_id": customer_id,
                        "opportunity_id": opportunity_id,
                        "investigation_status": investigation.get(
                            "investigation_status"
                        ),
                        "requirement_count": len(
                            investigation.get("requirement_evidence", [])
                        ),
                        "unknowns": investigation.get("unknowns", []),
                    },
                )

        if company:
            metadata["customer_company"] = company

        if email:
            metadata["customer_email"] = email

        # Consent is never inferred from providing an email address.
        metadata["customer_delivery_authorization"] = {
            "authorized": authorize_email_delivery is True and bool(email),
            "opportunity_id": opportunity_id,
            "authorized_at": now if authorize_email_delivery is True and email else "",
            "recipient_email": email if authorize_email_delivery is True and email else "",
        }

        if phone:
            metadata["customer_phone"] = phone

        opportunity = self.opportunity_intelligence.register(
            opportunity_id=opportunity_id,
            title=request[:120],
            source="customer_work_intake",
            description=request,
            estimated_amount=amount,
            currency=currency,
            category=category,
            skills=skills or [],
            customer_id=customer_id,
            metadata=metadata,
        )

        if opportunity is False:
            raise ValueError(
                "Customer work opportunity could not be registered."
            )

        approval = None
        approval_notified = False
        if self.approval_service is not None:
            approval = self.approval_service.create_request(
                action="accept_customer_work",
                scope=f"Accept customer work opportunity {opportunity_id}",
                reason="New customer work request requires owner approval.",
                risk="Customer work acceptance may create a work commitment.",
                opportunity_id=opportunity_id,
                metadata={
                    "customer_id": customer_id,
                    "source": "customer_work_intake",
                },
            )
            approval_notified = self.approval_service.notify_request(
                approval
            )

        if self.notifications is not None:
            self.notifications.notify(
                "New customer work request",
                (
                    f"Customer: {customer.get('name', customer_id)}\n"
                    f"Opportunity: {opportunity_id}\n"
                    f"Request: {request}\n"
                    "Status: awaiting owner review"
                ),
            )

        return {
            "status": "received",
            "customer_id": customer_id,
            "opportunity_id": opportunity_id,
            "opportunity_status": opportunity.get(
                "status",
                "discovered",
            ),
            "intake_status": "awaiting_owner_review",
            "requires_owner_approval": True,
            "approval_id": (
                approval.get("approval_id") if approval else None
            ),
            "approval_notified": approval_notified,
            "requirement_investigation_status": (
                investigation.get("investigation_status")
                if investigation
                else None
            ),
        }
