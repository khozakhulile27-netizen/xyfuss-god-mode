import json
import os
from datetime import datetime


class CustomerIntelligence:

    VALID_TYPES = {
        "one_time",
        "recurring",
        "long_term",
    }

    VALID_STATUSES = {
        "active",
        "inactive",
        "prospect",
    }

    def __init__(
        self,
        file_path="data/customers.json",
        audit_log=None,
    ):
        self.file_path = file_path
        self.customers = []
        self.audit_log = audit_log

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):
        if not os.path.exists(self.file_path):
            self.customers = []
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            self.customers = (
                data
                if isinstance(data, list)
                else []
            )

        except (
            OSError,
            json.JSONDecodeError,
        ):
            self.customers = []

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
                self.customers,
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

    def exists(self, customer_id):
        customer_id = self._text(customer_id)

        return any(
            customer.get("customer_id")
            == customer_id
            for customer in self.customers
        )

    # -------------------------------------------------
    # REGISTER CUSTOMER
    # -------------------------------------------------

    def register_customer(
        self,
        customer_id,
        name,
        company="",
        email="",
        phone="",
        customer_type="one_time",
        status="prospect",
        notes="",
    ):
        customer_id = self._text(customer_id)
        name = self._text(name)
        company = self._text(company)
        email = self._text(email)
        phone = self._text(phone)

        customer_type = self._text(
            customer_type,
            "one_time",
        ).lower()

        status = self._text(
            status,
            "prospect",
        ).lower()

        notes = self._text(notes)

        if not customer_id:
            raise ValueError(
                "Customer ID is required."
            )

        if not name:
            raise ValueError(
                "Customer name is required."
            )

        if customer_type not in self.VALID_TYPES:
            raise ValueError(
                "Customer type must be "
                "one_time, recurring, or long_term."
            )

        if status not in self.VALID_STATUSES:
            raise ValueError(
                "Customer status must be "
                "active, inactive, or prospect."
            )

        if self.exists(customer_id):
            return False

        now = datetime.now().isoformat()

        record = {
            "customer_id": customer_id,
            "name": name,
            "company": company,
            "contact": {
                "email": email,
                "phone": phone,
            },
            "relationship": {
                "type": customer_type,
                "status": status,
            },
            "opportunities": [],
            "tasks": [],
            "projects": [],
            "payments": [],
            "history": [
                {
                    "event": "customer_created",
                    "timestamp": now,
                }
            ],
            "notes": notes,
            "created_at": now,
            "updated_at": now,
        }

        self.customers.append(record)
        self.save()

        if self.audit_log is not None:
            self.audit_log.record(
                "Customer registered",
                category="customer",
                data={
                    "customer_id": customer_id,
                    "name": name,
                    "company": company,
                },
            )

        return record

    # -------------------------------------------------
    # FIND CUSTOMER
    # -------------------------------------------------

    def get_customer(self, customer_id):
        customer_id = self._text(customer_id)

        for customer in self.customers:
            if customer.get("customer_id") == customer_id:
                return customer

        return None

    # -------------------------------------------------
    # LIST CUSTOMERS
    # -------------------------------------------------

    def list_customers(self):
        return list(self.customers)

    # -------------------------------------------------
    # CUSTOMER HISTORY
    # -------------------------------------------------

    def add_history(
        self,
        customer_id,
        event,
        details=None,
    ):
        customer = self.get_customer(customer_id)

        if customer is None:
            return None

        now = datetime.now().isoformat()

        history_record = {
            "event": self._text(event),
            "timestamp": now,
            "details": (
                details
                if isinstance(details, dict)
                else {}
            ),
        }

        customer.setdefault(
            "history",
            [],
        ).append(history_record)

        customer["updated_at"] = now

        self.save()

        return history_record

    # -------------------------------------------------
    # LINK OPPORTUNITY
    # -------------------------------------------------

    def link_opportunity(
        self,
        customer_id,
        opportunity_id,
    ):
        customer = self.get_customer(customer_id)

        if customer is None:
            return None

        opportunity_id = self._text(
            opportunity_id
        )

        if opportunity_id and opportunity_id not in customer["opportunities"]:
            customer["opportunities"].append(
                opportunity_id
            )

        self.add_history(
            customer_id,
            "opportunity_linked",
            {
                "opportunity_id": opportunity_id,
            },
        )

        return customer

    # -------------------------------------------------
    # LINK TASK
    # -------------------------------------------------

    def link_task(
        self,
        customer_id,
        task_reference,
    ):
        customer = self.get_customer(customer_id)

        if customer is None:
            return None

        task_reference = self._text(
            task_reference
        )

        if task_reference and task_reference not in customer["tasks"]:
            customer["tasks"].append(
                task_reference
            )

        self.add_history(
            customer_id,
            "task_linked",
            {
                "task": task_reference,
            },
        )

        return customer

    # -------------------------------------------------
    # LINK PROJECT
    # -------------------------------------------------

    def link_project(
        self,
        customer_id,
        project_reference,
    ):
        customer = self.get_customer(customer_id)

        if customer is None:
            return None

        project_reference = self._text(
            project_reference
        )

        if project_reference and project_reference not in customer["projects"]:
            customer["projects"].append(
                project_reference
            )

        self.add_history(
            customer_id,
            "project_linked",
            {
                "project": project_reference,
            },
        )

        return customer

    # -------------------------------------------------
    # LINK PAYMENT
    # -------------------------------------------------

    def link_payment(
        self,
        customer_id,
        transaction_id,
    ):
        customer = self.get_customer(customer_id)

        if customer is None:
            return None

        transaction_id = self._text(
            transaction_id
        )

        if transaction_id and transaction_id not in customer["payments"]:
            customer["payments"].append(
                transaction_id
            )

        self.add_history(
            customer_id,
            "payment_linked",
            {
                "transaction_id": transaction_id,
            },
        )

        return customer

    # -------------------------------------------------
    # CUSTOMER STATUS
    # -------------------------------------------------

    def status(self):
        total_customers = len(self.customers)

        active_customers = 0
        inactive_customers = 0
        prospect_customers = 0

        linked_opportunities = 0
        linked_tasks = 0
        linked_projects = 0
        linked_payments = 0

        for customer in self.customers:
            relationship = customer.get(
                "relationship",
                {},
            )

            status = relationship.get(
                "status",
                "",
            )

            if status == "active":
                active_customers += 1
            elif status == "inactive":
                inactive_customers += 1
            elif status == "prospect":
                prospect_customers += 1

            linked_opportunities += len(
                customer.get(
                    "opportunities",
                    [],
                )
            )

            linked_tasks += len(
                customer.get(
                    "tasks",
                    [],
                )
            )

            linked_projects += len(
                customer.get(
                    "projects",
                    [],
                )
            )

            linked_payments += len(
                customer.get(
                    "payments",
                    [],
                )
            )

        print(
            "Customers:",
            total_customers,
        )

        print(
            "Active:",
            active_customers,
        )

        print(
            "Inactive:",
            inactive_customers,
        )

        print(
            "Prospects:",
            prospect_customers,
        )

        print(
            "Opportunities linked:",
            linked_opportunities,
        )

        print(
            "Tasks linked:",
            linked_tasks,
        )

        print(
            "Projects linked:",
            linked_projects,
        )

        print(
            "Payments linked:",
            linked_payments,
        )

        print(
            "\n===== CUSTOMER DETAILS ====="
        )

        if not self.customers:
            print("No customers registered.")
            return []

        for customer in self.customers:
            relationship = customer.get(
                "relationship",
                {},
            )

            print(
                f"\n{customer.get('customer_id', '')}"
            )

            print(
                "Name:",
                customer.get("name", ""),
            )

            print(
                "Company:",
                customer.get("company", ""),
            )

            print(
                "Email:",
                customer.get(
                    "contact",
                    {},
                ).get(
                    "email",
                    "",
                ),
            )

            print(
                "Type:",
                relationship.get(
                    "type",
                    "",
                ),
            )

            print(
                "Status:",
                relationship.get(
                    "status",
                    "",
                ),
            )

            print(
                "Opportunities:",
                len(
                    customer.get(
                        "opportunities",
                        [],
                    )
                ),
            )

            print(
                "Tasks:",
                len(
                    customer.get(
                        "tasks",
                        [],
                    )
                ),
            )

            print(
                "Projects:",
                len(
                    customer.get(
                        "projects",
                        [],
                    )
                ),
            )

            print(
                "Payments:",
                len(
                    customer.get(
                        "payments",
                        [],
                    )
                ),
            )

        return list(self.customers)
