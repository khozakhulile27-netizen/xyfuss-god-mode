import json
import os
import uuid
from datetime import datetime


class ImpactEngine:

    VALID_STATUSES = {
        "planned",
        "in_progress",
        "completed",
        "failed",
        "cancelled",
    }

    VALID_RISK_LEVELS = {
        "low",
        "medium",
        "high",
        "critical",
        "unknown",
    }

    VALID_RECORD_TYPES = {
        "real",
        "test",
        "simulation",
    }

    def __init__(
        self,
        file_path="data/impact.json"
    ):
        self.file_path = file_path
        self.records = []

        self.load()

    def load(self):

        if not os.path.exists(self.file_path):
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

    def _number(
        self,
        value,
        default=0.0
    ):

        try:
            number = float(value)

            if number != number:
                return default

            return number

        except (
            TypeError,
            ValueError
        ):
            return default

    def _integer(
        self,
        value,
        default=0
    ):

        try:
            return int(value)

        except (
            TypeError,
            ValueError
        ):
            return default

    def _text(
        self,
        value,
        default=""
    ):

        if value is None:
            return default

        return str(value).strip()

    def record(
        self,
        problem,
        solution,
        result,
        status="completed",
        record_type="real",
        category="general",
        project=None,
        action=None,
        services=None,
        evidence=None,
        verification=None,
        confidence=None,
        hours_spent=0,
        hours_saved=0,
        money_saved=0,
        revenue=0,
        cost=0,
        currency="ZAR",
        people_helped=0,
        users_affected=0,
        tests_passed=0,
        tests_failed=0,
        health_before=None,
        health_after=None,
        risk_level="unknown",
        open_issues=None,
        side_effects=None,
        lessons=None,
        next_action=None,
        owner=None,
        due_date=None,
        metadata=None
    ):

        status = self._text(
            status,
            "completed"
        ).lower()

        if status not in self.VALID_STATUSES:
            status = "completed"

        record_type = self._text(
            record_type,
            "real"
        ).lower()

        if record_type not in self.VALID_RECORD_TYPES:
            record_type = "real"

        risk_level = self._text(
            risk_level,
            "unknown"
        ).lower()

        if risk_level not in self.VALID_RISK_LEVELS:
            risk_level = "unknown"

        services = (
            services
            if isinstance(services, list)
            else []
        )

        evidence = (
            evidence
            if isinstance(evidence, list)
            else (
                [evidence]
                if evidence
                else []
            )
        )

        open_issues = (
            open_issues
            if isinstance(open_issues, list)
            else (
                [open_issues]
                if open_issues
                else []
            )
        )

        side_effects = (
            side_effects
            if isinstance(side_effects, list)
            else (
                [side_effects]
                if side_effects
                else []
            )
        )

        metadata = (
            metadata
            if isinstance(metadata, dict)
            else {}
        )

        entry = {
            "id": (
                "IMP-"
                + uuid.uuid4().hex[:8].upper()
            ),
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat(),

            "record_type": record_type,

            "problem": self._text(problem),
            "category": self._text(
                category,
                "general"
            ),
            "project": self._text(
                project
            ) or None,

            "solution": self._text(solution),
            "action": self._text(
                action
            ) or None,

            "services": services,

            "result": self._text(result),
            "status": status,

            "evidence": evidence,
            "verification": self._text(
                verification
            ) or None,

            "confidence": (
                self._number(confidence)
                if confidence is not None
                else None
            ),

            "hours_spent": self._number(
                hours_spent
            ),
            "hours_saved": self._number(
                hours_saved
            ),

            "money_saved": self._number(
                money_saved
            ),
            "revenue": self._number(
                revenue
            ),
            "cost": self._number(
                cost
            ),
            "currency": self._text(
                currency,
                "ZAR"
            ).upper(),

            "people_helped": self._integer(
                people_helped
            ),
            "users_affected": self._integer(
                users_affected
            ),

            "tests_passed": self._integer(
                tests_passed
            ),
            "tests_failed": self._integer(
                tests_failed
            ),

            "health_before": (
                self._number(health_before)
                if health_before is not None
                else None
            ),

            "health_after": (
                self._number(health_after)
                if health_after is not None
                else None
            ),

            "risk_level": risk_level,

            "open_issues": open_issues,
            "side_effects": side_effects,

            "lessons": self._text(
                lessons
            ) or None,

            "next_action": self._text(
                next_action
            ) or None,

            "owner": self._text(
                owner
            ) or None,

            "due_date": self._text(
                due_date
            ) or None,

            "metadata": metadata,
        }

        entry["net_value"] = (
            entry["money_saved"]
            + entry["revenue"]
            - entry["cost"]
        )

        self.records.append(
            entry
        )

        self.save()

        print(
            "\n===== IMPACT RECORDED ====="
        )

        print(
            "ID:",
            entry["id"]
        )

        print(
            "Type:",
            entry["record_type"]
        )

        print(
            "Status:",
            entry["status"]
        )

        print(
            "Net value:",
            entry["net_value"],
            entry["currency"]
        )

        return entry

    def update(
        self,
        record_id,
        **changes
    ):

        record = self.get(
            record_id
        )

        if record is None:
            print(
                "Impact record not found:",
                record_id
            )
            return False

        allowed = {
            "problem",
            "category",
            "project",
            "solution",
            "action",
            "services",
            "result",
            "status",
            "record_type",
            "evidence",
            "verification",
            "confidence",
            "hours_spent",
            "hours_saved",
            "money_saved",
            "revenue",
            "cost",
            "currency",
            "people_helped",
            "users_affected",
            "tests_passed",
            "tests_failed",
            "health_before",
            "health_after",
            "risk_level",
            "open_issues",
            "side_effects",
            "lessons",
            "next_action",
            "owner",
            "due_date",
            "metadata",
        }

        for key, value in changes.items():

            if key not in allowed:
                continue

            record[key] = value

        record["updated"] = (
            datetime.now().isoformat()
        )

        record["net_value"] = (
            self._number(
                record.get(
                    "money_saved",
                    0
                )
            )
            + self._number(
                record.get(
                    "revenue",
                    0
                )
            )
            - self._number(
                record.get(
                    "cost",
                    0
                )
            )
        )

        self.save()

        print(
            "Impact record updated:",
            record_id
        )

        return True

    def summary(
        self,
        include_non_real=False
    ):

        if include_non_real:
            source = self.records
        else:
            source = [
                item
                for item in self.records
                if item.get(
                    "record_type",
                    "real"
                ) == "real"
            ]

        total = len(source)

        completed = sum(
            1
            for item in source
            if item.get("status")
            == "completed"
        )

        failed = sum(
            1
            for item in source
            if item.get("status")
            == "failed"
        )

        hours_spent = sum(
            self._number(
                item.get(
                    "hours_spent",
                    0
                )
            )
            for item in source
        )

        hours_saved = sum(
            self._number(
                item.get(
                    "hours_saved",
                    0
                )
            )
            for item in source
        )

        money_saved = sum(
            self._number(
                item.get(
                    "money_saved",
                    0
                )
            )
            for item in source
        )

        revenue = sum(
            self._number(
                item.get(
                    "revenue",
                    0
                )
            )
            for item in source
        )

        cost = sum(
            self._number(
                item.get(
                    "cost",
                    0
                )
            )
            for item in source
        )

        people_helped = sum(
            self._integer(
                item.get(
                    "people_helped",
                    0
                )
            )
            for item in source
        )

        users_affected = sum(
            self._integer(
                item.get(
                    "users_affected",
                    0
                )
            )
            for item in source
        )

        tests_passed = sum(
            self._integer(
                item.get(
                    "tests_passed",
                    0
                )
            )
            for item in source
        )

        tests_failed = sum(
            self._integer(
                item.get(
                    "tests_failed",
                    0
                )
            )
            for item in source
        )

        return {
            "total": total,
            "completed": completed,
            "failed": failed,
            "hours_spent": hours_spent,
            "hours_saved": hours_saved,
            "money_saved": money_saved,
            "revenue": revenue,
            "cost": cost,
            "people_helped": people_helped,
            "users_affected": users_affected,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "net_value": (
                money_saved
                + revenue
                - cost
            ),
        }

    def show_summary(
        self,
        include_non_real=False
    ):

        summary = self.summary(
            include_non_real
        )

        print(
            "\n===== XYFUSS IMPACT ====="
        )

        print(
            "Production records:",
            summary["total"]
        )

        print(
            "Completed:",
            summary["completed"]
        )

        print(
            "Failed:",
            summary["failed"]
        )

        print(
            "Hours spent:",
            summary["hours_spent"]
        )

        print(
            "Hours saved:",
            summary["hours_saved"]
        )

        print(
            "Money saved:",
            summary["money_saved"]
        )

        print(
            "Revenue:",
            summary["revenue"]
        )

        print(
            "Cost:",
            summary["cost"]
        )

        print(
            "People helped:",
            summary["people_helped"]
        )

        print(
            "Users affected:",
            summary["users_affected"]
        )

        print(
            "Tests passed:",
            summary["tests_passed"]
        )

        print(
            "Tests failed:",
            summary["tests_failed"]
        )

        print(
            "Net value:",
            summary["net_value"]
        )

    def list_records(
        self,
        include_non_real=True
    ):

        print(
            "\n===== IMPACT RECORDS ====="
        )

        records = (
            self.records
            if include_non_real
            else [
                item
                for item in self.records
                if item.get(
                    "record_type",
                    "real"
                ) == "real"
            ]
        )

        if not records:

            print(
                "No impact records found."
            )

            return

        for item in records:

            print(
                f"\n[{item.get('id', 'UNKNOWN')}]"
            )

            print(
                "Type:",
                item.get(
                    "record_type",
                    "real"
                )
            )

            print(
                "Problem:",
                item.get(
                    "problem",
                    ""
                )
            )

            print(
                "Category:",
                item.get(
                    "category",
                    ""
                )
            )

            print(
                "Project:",
                item.get(
                    "project",
                    ""
                )
            )

            print(
                "Solution:",
                item.get(
                    "solution",
                    ""
                )
            )

            print(
                "Result:",
                item.get(
                    "result",
                    ""
                )
            )

            print(
                "Status:",
                item.get(
                    "status",
                    ""
                )
            )

            print(
                "Verification:",
                item.get(
                    "verification",
                    ""
                )
            )

            print(
                "Risk:",
                item.get(
                    "risk_level",
                    "unknown"
                )
            )

            print(
                "Hours saved:",
                item.get(
                    "hours_saved",
                    0
                )
            )

            print(
                "Revenue:",
                item.get(
                    "revenue",
                    0
                )
            )

            print(
                "Cost:",
                item.get(
                    "cost",
                    0
                )
            )

            print(
                "People helped:",
                item.get(
                    "people_helped",
                    0
                )
            )

            print(
                "Tests:",
                item.get(
                    "tests_passed",
                    0
                ),
                "passed /",
                item.get(
                    "tests_failed",
                    0
                ),
                "failed"
            )

    def get(
        self,
        record_id
    ):

        for item in self.records:

            if item.get("id") == record_id:
                return item

        return None
