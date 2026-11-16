import json
import os
from datetime import datetime


class OpportunityIntelligence:

    VALID_STATUSES = {
        "discovered",
        "qualified",
        "accepted",
        "working",
        "verified_ready_for_delivery",
        "delivered",
        "paid",
        "rejected",
    }

    VALID_TRANSITIONS = {
        "discovered": {"qualified", "accepted", "rejected"},
        "qualified": {"accepted", "rejected"},
        "accepted": {"working", "delivered", "rejected"},
        "working": {"verified_ready_for_delivery", "delivered", "rejected"},
        "verified_ready_for_delivery": {"delivered", "paid", "rejected"},
        "delivered": {"paid"},
        "paid": set(),
        "rejected": set(),
    }

    def __init__(
        self,
        file_path="data/opportunities.json",
        task_manager=None,
        revenue_tracker=None,
        notifications=None,
        audit_log=None,
        customer_intelligence=None,
        project_registry=None,
    ):
        self.file_path = file_path
        self.opportunities = []

        self.task_manager = task_manager
        self.revenue_tracker = revenue_tracker
        self.notifications = notifications
        self.audit_log = audit_log
        self.customer_intelligence = customer_intelligence
        self.project_registry = project_registry

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(self.file_path):
            self.opportunities = []
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            self.opportunities = (
                data
                if isinstance(data, list)
                else []
            )

        except (
            OSError,
            json.JSONDecodeError,
        ):
            self.opportunities = []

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
                self.opportunities,
                file,
                indent=4,
                ensure_ascii=False,
            )

    # -------------------------------------------------
    # HELPERS
    # -------------------------------------------------

    def _text(self, value, default=""):

        if value is None:
            return default

        return str(value).strip()

    def exists(self, opportunity_id):

        opportunity_id = self._text(
            opportunity_id
        )

        return any(
            item.get("opportunity_id")
            == opportunity_id
            for item in self.opportunities
        )

    # -------------------------------------------------
    # REGISTER OPPORTUNITY
    # -------------------------------------------------

    def register(
        self,
        opportunity_id,
        title,
        source,
        description="",
        url="",
        estimated_amount=0,
        currency="ZAR",
        category="general",
        evidence=None,
        metadata=None,
        deadline=None,
        project="",
        skills=None,
        customer_id=None,
    ):

        opportunity_id = self._text(
            opportunity_id
        )

        title = self._text(title)
        source = self._text(source)

        if not opportunity_id:
            raise ValueError(
                "Opportunity ID is required."
            )

        if not title:
            raise ValueError(
                "Opportunity title is required."
            )

        if not source:
            raise ValueError(
                "Opportunity source is required."
            )

        if self.exists(opportunity_id):
            return False

        try:
            estimated_amount = float(
                estimated_amount
            )
        except (
            TypeError,
            ValueError,
        ):
            estimated_amount = 0.0

        record = {
            "opportunity_id": opportunity_id,
            "title": title,
            "source": source,
            "description": self._text(
                description
            ),
            "url": self._text(url),
            "estimated_amount": max(
                0.0,
                estimated_amount,
            ),
            "currency": self._text(
                currency,
                "ZAR",
            ).upper(),
            "category": self._text(
                category,
                "general",
            ),
            "status": "discovered",
            "evidence": (
                evidence
                if isinstance(evidence, list)
                else []
            ),
            "metadata": (
                metadata
                if isinstance(metadata, dict)
                else {}
            ),
            "deadline": self._text(deadline),
            "project": self._text(project),
            "skills": (
                skills
                if isinstance(skills, list)
                else []
            ),
            "customer_id": self._text(customer_id),
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

        self.opportunities.append(record)
        self.save()

        # -------------------------------------------------
        # OPTIONAL CUSTOMER CONNECTION
        # -------------------------------------------------

        if (
            record.get("customer_id")
            and self.customer_intelligence is not None
        ):
            customer = self.customer_intelligence.get_customer(
                record["customer_id"]
            )

            if customer is not None:
                self.customer_intelligence.link_opportunity(
                    record["customer_id"],
                    opportunity_id,
                )

        if self.audit_log is not None:
            self.audit_log.record(
                "Opportunity discovered",
                category="opportunity",
                data={
                    "opportunity_id": opportunity_id,
                    "title": title,
                    "source": source,
                },
            )

        return record

    # -------------------------------------------------
    # ACCEPT OPPORTUNITY
    # -------------------------------------------------

    def accept_opportunity(
        self,
        opportunity_id,
        priority="medium",
    ):
        """
        Accept an opportunity and connect it to the
        existing TaskManager.

        Existing opportunity data is preserved.
        Revenue is NOT recorded here.
        """

        opportunity_id = self._text(
            opportunity_id
        )

        for opportunity in self.opportunities:

            if opportunity.get(
                "opportunity_id"
            ) != opportunity_id:
                continue

            current_status = opportunity.get(
                "status",
                "discovered",
            )

            if current_status not in {
                "discovered",
                "qualified",
            }:
                return False

            updated = self.update_status(
                opportunity_id,
                "accepted",
            )
            if updated is None:
                return False

            opportunity = updated

            task_record = None

            if self.task_manager is not None:

                task_title = (
                    "Opportunity "
                    f"{opportunity_id}: "
                    f"{opportunity.get('title', '')}"
                )

                task_record = self.task_manager.add_task(
                    task=task_title,
                    priority=priority,
                    save=True,
                    customer_id=opportunity.get(
                        "customer_id",
                        "",
                    ),
                )

                if task_record is not None:

                    task_index = (
                        self.task_manager.tasks.index(
                            task_record
                        )
                        + 1
                    )

                    opportunity["task_link"] = {
                        "task_id": task_record.get(
                            "task_id"
                        ),
                        "task_number": task_index,
                        "task_title": task_record.get(
                            "task",
                            task_title,
                        ),
                    }

                    # -------------------------------------------------
                    # PROJECT → TASK CONNECTION
                    # -------------------------------------------------

                    project_id = self._text(
                        opportunity.get(
                            "project_id"
                        )
                    )

                    task_id = self._text(
                        task_record.get(
                            "task_id"
                        )
                    )

                    if (
                        project_id
                        and task_id
                        and self.project_registry is not None
                    ):
                        self.project_registry.add_task(
                            project_id,
                            task_record.get(
                                "task",
                                task_title,
                            ),
                            task_id=task_id,
                        )

                    # -------------------------------------------------
                    # CUSTOMER → TASK CONNECTION
                    # -------------------------------------------------

                    customer_id = opportunity.get(
                        "customer_id",
                        "",
                    )

                    if (
                        customer_id
                        and self.customer_intelligence is not None
                    ):
                        customer = (
                            self.customer_intelligence.get_customer(
                                customer_id
                            )
                        )

                        if customer is not None:
                            self.customer_intelligence.link_task(
                                customer_id,
                                task_record.get(
                                    "task",
                                    task_title,
                                ),
                            )

            opportunity["updated_at"] = (
                datetime.now().isoformat()
            )

            self.save()

            if self.audit_log is not None:
                self.audit_log.record(
                    "Opportunity accepted",
                    category="opportunity",
                    data={
                        "opportunity_id": opportunity_id,
                        "task_link": opportunity.get(
                            "task_link"
                        ),
                    },
                )

            if self.notifications is not None:
                self.notifications.notify(
                    "Opportunity accepted",
                    (
                        f"{opportunity.get('title', '')} "
                        "has been accepted and connected "
                        "to the task system."
                    ),
                )

            return opportunity

        return None

    # -------------------------------------------------
    # LINK PROJECT
    # -------------------------------------------------

    def link_project(
        self,
        opportunity_id,
        project_id,
    ):
        """
        Link an existing opportunity to an existing project.

        Existing opportunity data is preserved.
        The Project Registry receives the corresponding
        stable opportunity link.
        """

        opportunity_id = self._text(
            opportunity_id
        )

        project_id = self._text(
            project_id
        )

        if not opportunity_id:
            raise ValueError(
                "Opportunity ID is required."
            )

        if not project_id:
            raise ValueError(
                "Project ID is required."
            )

        opportunity = None

        for item in self.opportunities:
            if item.get(
                "opportunity_id"
            ) == opportunity_id:
                opportunity = item
                break

        if opportunity is None:
            return None

        if self.project_registry is None:
            raise RuntimeError(
                "ProjectRegistry is not connected."
            )

        project = self.project_registry.get_project(
            project_id
        )

        if project is None:
            return None

        opportunity["project_id"] = project_id

        # Preserve the existing human-readable project field.
        if not opportunity.get("project"):
            opportunity["project"] = self._text(
                project.get("name")
            )

        opportunity["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        self.project_registry.add_opportunity(
            project_id,
            opportunity_id,
        )

        if self.audit_log is not None:
            self.audit_log.record(
                "Opportunity linked to project",
                category="opportunity",
                data={
                    "opportunity_id": opportunity_id,
                    "project_id": project_id,
                },
            )

        return opportunity

    # -------------------------------------------------
    # LINK CUSTOMER
    # -------------------------------------------------

    def link_customer(
        self,
        opportunity_id,
        customer_id,
    ):
        """
        Link an existing customer to an existing opportunity.

        Existing opportunity and customer data are preserved.
        No customer is created automatically.
        """

        opportunity_id = self._text(
            opportunity_id
        )

        customer_id = self._text(
            customer_id
        )

        if not opportunity_id:
            raise ValueError(
                "Opportunity ID is required."
            )

        if not customer_id:
            raise ValueError(
                "Customer ID is required."
            )

        opportunity = None

        for item in self.opportunities:
            if item.get("opportunity_id") == opportunity_id:
                opportunity = item
                break

        if opportunity is None:
            return None

        if self.customer_intelligence is None:
            raise RuntimeError(
                "CustomerIntelligence is not connected."
            )

        customer = (
            self.customer_intelligence.get_customer(
                customer_id
            )
        )

        if customer is None:
            return None

        opportunity["customer_id"] = customer_id
        opportunity["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        self.customer_intelligence.link_opportunity(
            customer_id,
            opportunity_id,
        )

        if self.audit_log is not None:
            self.audit_log.record(
                "Opportunity linked to customer",
                category="opportunity",
                data={
                    "opportunity_id": opportunity_id,
                    "customer_id": customer_id,
                },
            )

        return opportunity

    # -------------------------------------------------
    # RECORD PAYMENT
    # -------------------------------------------------

    def record_payment(
        self,
        opportunity_id,
        transaction_id,
        amount,
        verification=False,
        currency=None,
        received_at=None,
        description="",
        evidence=None,
        metadata=None,
        record_type="test",
    ):
        """
        Record an actual or test payment for an opportunity.

        Existing RevenueTracker remains the authoritative
        financial persistence layer. The opportunity is marked
        paid only after RevenueTracker accepts the payment.
        """

        opportunity = None

        for item in self.opportunities:
            if (
                item.get("opportunity_id")
                == opportunity_id
            ):
                opportunity = item
                break

        if opportunity is None:
            return False

        transaction_id = self._text(
            transaction_id
        )

        if not transaction_id:
            return False

        if currency is None:
            currency = opportunity.get(
                "currency",
                "ZAR",
            )

        if self.revenue_tracker is None:
            return False

        customer_id = self._text(
            opportunity.get(
                "customer_id",
                "",
            )
        )

        success = self.revenue_tracker.record_payment(
            transaction_id=transaction_id,
            source=(
                "opportunity:"
                f"{opportunity_id}"
            ),
            amount=amount,
            currency=currency,
            received_at=received_at,
            verification=verification,
            description=(
                description
                or (
                    "Payment for opportunity "
                    f"{opportunity_id}"
                )
            ),
            category="opportunity",
            customer_reference=customer_id or None,
            evidence=evidence,
            metadata={
                **(
                    metadata
                    if isinstance(metadata, dict)
                    else {}
                ),
                "opportunity_id": opportunity_id,
            },
            record_type=record_type,
        )

        if not success:
            return False

        revenue_record = None

        for record in self.revenue_tracker.records:
            if (
                record.get("transaction_id")
                == transaction_id
            ):
                revenue_record = record
                break

        if revenue_record is None:
            return False

        # -------------------------------------------------
        # CUSTOMER → PAYMENT CONNECTION
        # -------------------------------------------------

        if (
            customer_id
            and self.customer_intelligence is not None
        ):
            customer = (
                self.customer_intelligence.get_customer(
                    customer_id
                )
            )

            if customer is not None:
                self.customer_intelligence.link_payment(
                    customer_id,
                    transaction_id,
                )

        opportunity["revenue_link"] = {
            "transaction_id": transaction_id,
            "amount": revenue_record.get(
                "amount"
            ),
            "currency": revenue_record.get(
                "currency"
            ),
            "record_type": revenue_record.get(
                "record_type"
            ),
        }

        opportunity["status"] = "paid"
        opportunity["updated_at"] = (
            datetime.now().isoformat()
        )

        self.save()

        if self.audit_log is not None:
            self.audit_log.record(
                "Opportunity payment recorded",
                category="opportunity",
                data={
                    "opportunity_id": opportunity_id,
                    "transaction_id": transaction_id,
                    "amount": revenue_record.get(
                        "amount"
                    ),
                    "currency": revenue_record.get(
                        "currency"
                    ),
                    "record_type": revenue_record.get(
                        "record_type"
                    ),
                },
            )

        return opportunity

    # -------------------------------------------------
    # PAYMENT VERIFIED CONNECTION
    # -------------------------------------------------

    def handle_payment_verified(
        self,
        order,
    ):
        """
        Connect a verified paid order to its opportunity.

        The PaymentGateway remains authoritative for payment
        verification and RevenueTracker remains authoritative
        for financial persistence.

        This method only connects the already-verified payment
        to the existing opportunity lifecycle.
        """

        if not isinstance(order, dict):
            return False

        if order.get("status") != "paid":
            return False

        transaction_id = self._text(
            order.get("transaction_id")
        )

        if not transaction_id:
            return False

        metadata = order.get(
            "metadata",
            {},
        )

        if not isinstance(metadata, dict):
            return False

        opportunity_id = self._text(
            metadata.get("opportunity_id")
        )

        if not opportunity_id:
            return False

        opportunity = None

        for item in self.opportunities:
            if (
                item.get("opportunity_id")
                == opportunity_id
            ):
                opportunity = item
                break

        if opportunity is None:
            return False

        # -------------------------------------------------
        # PAYMENT CONNECTION
        # -------------------------------------------------

        opportunity["payment_link"] = {
            "order_id": self._text(
                order.get("order_id")
            ),
            "transaction_id": transaction_id,
            "amount": order.get("amount"),
            "currency": order.get(
                "currency",
                opportunity.get(
                    "currency",
                    "ZAR",
                ),
            ),
            "paid_at": order.get(
                "paid_at"
            ),
            "payment_provider": order.get(
                "provider",
                "stripe",
            ),
        }

        # -------------------------------------------------
        # UPDATE EXISTING OPPORTUNITY STATUS
        # -------------------------------------------------

        updated = self.update_status(
            opportunity_id,
            "paid",
        )

        if updated is None:
            return False

        # -------------------------------------------------
        # CUSTOMER → PAYMENT CONNECTION
        # -------------------------------------------------

        customer_id = self._text(
            opportunity.get("customer_id")
        )

        if (
            customer_id
            and self.customer_intelligence is not None
        ):
            customer = self.customer_intelligence.get_customer(
                customer_id
            )

            if customer is not None:
                self.customer_intelligence.link_payment(
                    customer_id,
                    transaction_id,
                )

        # -------------------------------------------------
        # AUDIT
        # -------------------------------------------------

        if self.audit_log is not None:
            self.audit_log.record(
                "Opportunity payment connected",
                category="opportunity",
                data={
                    "opportunity_id": opportunity_id,
                    "order_id": order.get(
                        "order_id"
                    ),
                    "transaction_id": transaction_id,
                    "amount": order.get(
                        "amount"
                    ),
                    "currency": order.get(
                        "currency",
                        "ZAR",
                    ),
                },
            )

        return updated

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def update_status(
        self,
        opportunity_id,
        status,
    ):

        opportunity_id = self._text(
            opportunity_id
        )
        status = self._text(
            status
        ).lower()

        if status not in self.VALID_STATUSES:
            raise ValueError(
                "Invalid opportunity status."
            )

        for opportunity in self.opportunities:

            if (
                opportunity.get(
                    "opportunity_id"
                )
                == opportunity_id
            ):

                current_status = self._text(
                    opportunity.get(
                        "status",
                        "discovered",
                    )
                ).lower()

                if status == current_status:
                    return opportunity

                allowed_statuses = self.VALID_TRANSITIONS.get(
                    current_status,
                    set(),
                )

                if status not in allowed_statuses:
                    raise ValueError(
                        "Invalid opportunity status transition: "
                        f"{current_status} -> {status}."
                    )

                opportunity["status"] = status
                opportunity["updated_at"] = (
                    datetime.now().isoformat()
                )

                self.save()

                return opportunity

        return None

    # -------------------------------------------------
    # LIST
    # -------------------------------------------------

    def list_opportunities(
        self,
        status=None,
    ):

        if status is None:
            return list(self.opportunities)

        status = self._text(
            status
        ).lower()

        return [
            item
            for item in self.opportunities
            if item.get("status") == status
        ]

    # -------------------------------------------------
    # FIND / ORGANIZE OPPORTUNITIES
    # -------------------------------------------------

    def find_opportunities(
        self,
        status=None,
        category=None,
        source=None,
        skill=None,
        project=None,
    ):
        """
        Find opportunities using optional filters.

        Existing opportunity records are preserved.
        This method only reads and organizes data.
        """

        results = list(self.opportunities)

        if status is not None:
            status = self._text(status).lower()
            results = [
                item
                for item in results
                if self._text(
                    item.get("status")
                ).lower() == status
            ]

        if category is not None:
            category = self._text(category).lower()
            results = [
                item
                for item in results
                if self._text(
                    item.get("category")
                ).lower() == category
            ]

        if source is not None:
            source = self._text(source).lower()
            results = [
                item
                for item in results
                if self._text(
                    item.get("source")
                ).lower() == source
            ]

        if skill is not None:
            skill = self._text(skill).lower()
            results = [
                item
                for item in results
                if any(
                    self._text(item_skill).lower() == skill
                    for item_skill in item.get("skills", [])
                )
            ]

        if project is not None:
            project = self._text(project).lower()
            results = [
                item
                for item in results
                if self._text(
                    item.get("project")
                ).lower() == project
            ]

        return results

    # -------------------------------------------------
    # DEADLINE QUERIES
    # -------------------------------------------------

    def deadline_opportunities(
        self,
        include_without_deadline=False,
    ):
        """
        Return opportunities that contain a deadline.

        Results are ordered by deadline when possible.
        Existing opportunity records are not modified.
        """

        results = []

        for opportunity in self.opportunities:

            deadline = self._text(
                opportunity.get("deadline")
            )

            if not deadline and not include_without_deadline:
                continue

            results.append(opportunity)

        def deadline_key(item):
            value = self._text(
                item.get("deadline")
            )

            if not value:
                return (
                    1,
                    "",
                )

            return (
                0,
                value,
            )

        return sorted(
            results,
            key=deadline_key,
        )

    # -------------------------------------------------
    # STATUS REPORT
    # -------------------------------------------------

    def status(self):

        counts = {}

        for opportunity in self.opportunities:

            state = opportunity.get(
                "status",
                "unknown",
            )

            counts[state] = (
                counts.get(state, 0) + 1
            )

        return {
            "available": True,
            "total": len(self.opportunities),
            "by_status": counts,
        }
