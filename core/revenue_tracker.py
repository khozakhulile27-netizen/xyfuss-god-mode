import json
import os
from datetime import datetime


class RevenueTracker:

    VALID_RECORD_TYPES = {
        "real",
        "test",
        "simulation",
    }

    def __init__(
        self,
        file_path="data/revenue.json",
        impact_engine=None,
        event_bus=None,
        audit_log=None,
    ):
        self.file_path = file_path
        self.records = []

        self.impact_engine = impact_engine
        self.event_bus = event_bus
        self.audit_log = audit_log

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(
            self.file_path
        ):
            self.records = []
            return

        try:

            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if isinstance(data, list):
                self.records = data
            else:
                self.records = []

        except (
            OSError,
            json.JSONDecodeError
        ):

            self.records = []

    def save(self):

        folder = os.path.dirname(
            self.file_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True
            )

        with open(
            self.file_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.records,
                file,
                indent=4
            )

    # -------------------------------------------------
    # HELPERS
    # -------------------------------------------------

    def _text(
        self,
        value,
        default=""
    ):

        if value is None:
            return default

        return str(value).strip()

    def _amount(
        self,
        value
    ):

        try:

            amount = float(value)

        except (
            TypeError,
            ValueError
        ):

            return None

        if amount <= 0:
            return None

        return amount

    def _verified(
        self,
        verification
    ):

        if isinstance(
            verification,
            bool
        ):
            return verification

        return str(
            verification
        ).strip().lower() in {
            "true",
            "verified",
            "yes",
            "approved",
        }

    # -------------------------------------------------
    # DUPLICATE CHECK
    # -------------------------------------------------

    def exists(
        self,
        transaction_id
    ):

        transaction_id = self._text(
            transaction_id
        )

        return any(
            record.get(
                "transaction_id"
            ) == transaction_id
            for record in self.records
        )

    # -------------------------------------------------
    # RECORD PAYMENT
    # -------------------------------------------------

    def record_payment(
        self,
        transaction_id,
        source,
        amount,
        currency="ZAR",
        received_at=None,
        verification=False,
        description="",
        category="general",
        customer_reference=None,
        evidence=None,
        metadata=None,
        record_type="real",
    ):

        transaction_id = self._text(
            transaction_id
        )

        source = self._text(
            source
        )

        currency = self._text(
            currency,
            "ZAR"
        ).upper()

        description = self._text(
            description
        )

        category = self._text(
            category,
            "general"
        )

        record_type = self._text(
            record_type,
            "real"
        ).lower()

        amount = self._amount(
            amount
        )

        if record_type not in self.VALID_RECORD_TYPES:

            print(
                "Invalid revenue record type."
            )

            print(
                "Use: real, test, or simulation."
            )

            return False

        if not transaction_id:

            print(
                "Transaction ID is required."
            )

            return False

        if not source:

            print(
                "Revenue source is required."
            )

            return False

        if amount is None:

            print(
                "Revenue amount must be "
                "greater than zero."
            )

            return False

        if not currency:

            print(
                "Currency is required."
            )

            return False

        if not self._verified(
            verification
        ):

            print(
                "Revenue rejected: "
                "transaction is not verified."
            )

            return False

        if self.exists(
            transaction_id
        ):

            print(
                "Revenue rejected: "
                "duplicate transaction."
            )

            return False

        if received_at is None:

            received_at = (
                datetime.now().isoformat()
            )

        evidence = (
            evidence
            if isinstance(
                evidence,
                list
            )
            else (
                [evidence]
                if evidence
                else []
            )
        )

        metadata = (
            metadata
            if isinstance(
                metadata,
                dict
            )
            else {}
        )

        record = {
            "transaction_id": transaction_id,
            "source": source,
            "amount": amount,
            "currency": currency,
            "received_at": received_at,
            "recorded_at": datetime.now().isoformat(),
            "verified": True,
            "record_type": record_type,
            "description": description,
            "category": category,
            "customer_reference": (
                self._text(
                    customer_reference
                )
                or None
            ),
            "evidence": evidence,
            "metadata": metadata,
        }

        self.records.append(
            record
        )

        self.save()

        # -------------------------------------------------
        # IMPACT ENGINE
        # -------------------------------------------------

        if self.impact_engine is not None:

            self.impact_engine.record(
                problem="Revenue received",
                solution=(
                    f"Payment from {source}"
                ),
                result=(
                    description
                    or (
                        "Revenue transaction "
                        "recorded."
                    )
                ),
                status="completed",
                record_type=record_type,
                category="revenue",
                revenue=amount,
                currency=currency,
                evidence=evidence,
                verification=(
                    "Revenue Tracker "
                    "verification passed"
                ),
                metadata={
                    "transaction_id": (
                        transaction_id
                    ),
                    "source": source,
                    "revenue_record": True,
                    "record_type": record_type,
                },
            )

        # -------------------------------------------------
        # EVENT BUS
        # -------------------------------------------------

        if self.event_bus is not None:

            event_name = (
                "revenue_received"
                if record_type == "real"
                else "revenue_test_recorded"
            )

            self.event_bus.publish(
                event_name,
                record
            )

        # -------------------------------------------------
        # AUDIT
        # -------------------------------------------------

        if self.audit_log is not None:

            self.audit_log.record(
                "Revenue recorded",
                "finance",
                record
            )

        print(
            "\n===== REVENUE RECORDED ====="
        )

        print(
            "Transaction:",
            transaction_id
        )

        print(
            "Source:",
            source
        )

        print(
            "Amount:",
            amount,
            currency
        )

        print(
            "Type:",
            record_type
        )

        print(
            "Verified: True"
        )

        return True

    # -------------------------------------------------
    # SUMMARY
    # -------------------------------------------------

    def summary(
        self,
        include_non_real=False
    ):

        if include_non_real:

            records = self.records

        else:

            records = [
                record
                for record in self.records
                if record.get(
                    "record_type",
                    "real"
                ) == "real"
            ]

        totals = {}

        for record in records:

            currency = record.get(
                "currency",
                "ZAR"
            )

            totals.setdefault(
                currency,
                0.0
            )

            totals[currency] += float(
                record.get(
                    "amount",
                    0
                )
            )

        return totals

    def show_summary(
        self,
        include_non_real=False
    ):

        print(
            "\n===== XYFUSS REVENUE ====="
        )

        totals = self.summary(
            include_non_real
        )

        if not totals:

            print(
                "No verified real revenue recorded."
            )

            return

        for currency, amount in sorted(
            totals.items()
        ):

            print(
                f"{currency}: {amount:.2f}"
            )

        print(
            "Transactions:",
            len([
                record
                for record in self.records
                if include_non_real
                or record.get(
                    "record_type",
                    "real"
                ) == "real"
            ])
        )

    # -------------------------------------------------
    # LIST TRANSACTIONS
    # -------------------------------------------------

    def list_transactions(
        self,
        include_non_real=False
    ):

        print(
            "\n===== REVENUE TRANSACTIONS ====="
        )

        records = (
            self.records
            if include_non_real
            else [
                record
                for record in self.records
                if record.get(
                    "record_type",
                    "real"
                ) == "real"
            ]
        )

        if not records:

            print(
                "No revenue transactions."
            )

            return

        for record in records:

            print(
                f"\n{record.get('transaction_id')}"
            )

            print(
                "Source:",
                record.get(
                    "source",
                    ""
                )
            )

            print(
                "Amount:",
                record.get(
                    "amount",
                    0
                ),
                record.get(
                    "currency",
                    ""
                )
            )

            print(
                "Type:",
                record.get(
                    "record_type",
                    "real"
                )
            )

            print(
                "Received:",
                record.get(
                    "received_at",
                    ""
                )
            )

            print(
                "Verified:",
                record.get(
                    "verified",
                    False
                )
            )
        return True
