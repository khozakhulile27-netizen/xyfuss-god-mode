import json
import os
from datetime import datetime


class OwnerReport:

    VERSION = 1

    def __init__(
        self,
        revenue_tracker=None,
        opportunity_intelligence=None,
        payment_profile=None,
        notifications=None,
        event_history=None,
        file_path="data/reports/owner_report.json",
    ):
        self.revenue_tracker = revenue_tracker
        self.opportunity_intelligence = (
            opportunity_intelligence
        )
        self.payment_profile = payment_profile
        self.notifications = notifications
        self.event_history = event_history
        self.file_path = file_path

    def _opportunity_summary(self):

        if self.opportunity_intelligence is None:
            return {}

        opportunities = (
            self.opportunity_intelligence
            .list_opportunities()
        )

        summary = {
            "total": len(opportunities),
            "by_status": {},
            "estimated_value": {},
        }

        for opportunity in opportunities:

            status = opportunity.get(
                "status",
                "unknown",
            )

            summary["by_status"][status] = (
                summary["by_status"].get(status, 0)
                + 1
            )

            currency = opportunity.get(
                "currency",
                "ZAR",
            )

            try:
                amount = float(
                    opportunity.get(
                        "estimated_amount",
                        0,
                    )
                )
            except (
                TypeError,
                ValueError,
            ):
                amount = 0.0

            summary["estimated_value"].setdefault(
                currency,
                0.0,
            )

            summary["estimated_value"][currency] += max(
                0.0,
                amount,
            )

        return summary

    def _revenue_summary(self):

        if self.revenue_tracker is None:
            return {
                "real": {},
                "all_records": {},
                "transaction_count": 0,
            }

        real = self.revenue_tracker.summary(
            include_non_real=False
        )

        all_records = self.revenue_tracker.summary(
            include_non_real=True
        )

        real_count = len([
            record
            for record in self.revenue_tracker.records
            if record.get(
                "record_type",
                "real",
            ) == "real"
        ])

        return {
            "real": real,
            "all_records": all_records,
            "transaction_count": real_count,
        }

    def _payment_status(self):

        if self.payment_profile is None:
            return {
                "available": False,
                "configured": False,
            }

        return self.payment_profile.status()

    def _notification_count(self):

        if self.notifications is None:
            return 0

        return len(
            self.notifications.notifications
        )

    def _event_count(self):

        if self.event_history is None:
            return 0

        try:
            with open(
                self.event_history.file,
                "r",
                encoding="utf-8",
            ) as file:
                events = json.load(file)

            return (
                len(events)
                if isinstance(events, list)
                else 0
            )

        except (
            OSError,
            json.JSONDecodeError,
        ):
            return 0

    def generate(self):

        report = {
            "version": self.VERSION,
            "generated_at": datetime.now().isoformat(),
            "project": "Xyfuss God Mode",
            "revenue": self._revenue_summary(),
            "opportunities": (
                self._opportunity_summary()
            ),
            "payment_profile": (
                self._payment_status()
            ),
            "notifications": {
                "count": self._notification_count(),
            },
            "events": {
                "count": self._event_count(),
            },
        }

        return report

    def save(self, report=None):

        if report is None:
            report = self.generate()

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
                report,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return report

    def show(self):

        report = self.generate()

        print(
            "\n===== XYFUSS OWNER REPORT ====="
        )

        print(
            "\nGenerated:",
            report["generated_at"],
        )

        print(
            "\n--- VERIFIED REAL REVENUE ---"
        )

        revenue = report["revenue"]["real"]

        if revenue:
            for currency, amount in sorted(
                revenue.items()
            ):
                print(
                    f"{currency}: {amount:.2f}"
                )
        else:
            print(
                "No verified real revenue recorded."
            )

        print(
            "Transactions:",
            report["revenue"][
                "transaction_count"
            ],
        )

        print(
            "\n--- OPPORTUNITIES ---"
        )

        opportunities = report[
            "opportunities"
        ]

        print(
            "Total:",
            opportunities["total"],
        )

        if opportunities["by_status"]:
            for status, count in sorted(
                opportunities["by_status"].items()
            ):
                print(
                    f"{status}: {count}"
                )

        print(
            "\n--- ESTIMATED OPPORTUNITY VALUE ---"
        )

        if opportunities["estimated_value"]:
            for currency, amount in sorted(
                opportunities[
                    "estimated_value"
                ].items()
            ):
                print(
                    f"{currency}: {amount:.2f}"
                )
        else:
            print("No estimated opportunity value.")

        print(
            "\n--- PAYMENT PROFILE ---"
        )

        payment = report[
            "payment_profile"
        ]

        print(
            "Configured:",
            payment.get(
                "configured",
                False,
            ),
        )

        print(
            "Currency:",
            payment.get(
                "currency",
                "N/A",
            ),
        )

        print(
            "Methods:",
            payment.get(
                "payment_methods",
                [],
            ),
        )

        print(
            "\n--- SYSTEM ACTIVITY ---"
        )

        print(
            "Notifications:",
            report["notifications"]["count"],
        )

        print(
            "Events:",
            report["events"]["count"],
        )

        print(
            "\nOwner report generated successfully."
        )

        return report

    def generate_and_save(self):

        report = self.generate()

        self.save(report)

        return report
