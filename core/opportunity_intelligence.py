import json
import os
from datetime import datetime


class OpportunityIntelligence:

    VALID_STATUSES = {
        "discovered",
        "qualified",
        "accepted",
        "working",
        "delivered",
        "paid",
        "rejected",
    }

    def __init__(
        self,
        file_path="data/opportunities.json",
        task_manager=None,
        revenue_tracker=None,
        notifications=None,
        audit_log=None,
    ):
        self.file_path = file_path
        self.opportunities = []

        self.task_manager = task_manager
        self.revenue_tracker = revenue_tracker
        self.notifications = notifications
        self.audit_log = audit_log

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
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

        self.opportunities.append(record)
        self.save()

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

            opportunity["status"] = "accepted"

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
                )

                if task_record is not None:

                    task_index = (
                        self.task_manager.tasks.index(
                            task_record
                        )
                        + 1
                    )

                    opportunity["task_link"] = {
                        "task_number": task_index,
                        "task_title": task_record.get(
                            "task",
                            task_title,
                        ),
                    }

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
    # STATUS
    # -------------------------------------------------

    def update_status(
        self,
        opportunity_id,
        status,
    ):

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
