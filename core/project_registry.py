import json
import os
from datetime import datetime


class ProjectRegistry:

    VALID_STATUSES = {
        "planned",
        "active",
        "paused",
        "completed",
        "cancelled",
    }

    def __init__(
        self,
        file_path="data/projects.json",
        audit_log=None,
    ):
        self.file_path = file_path
        self.audit_log = audit_log
        self.projects = []

        self.load()

    # =================================================
    # STORAGE
    # =================================================

    def load(self):
        if not os.path.exists(self.file_path):
            self.projects = []
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            if not isinstance(data, list):
                raise ValueError(
                    "projects.json must contain a list."
                )

            self.projects = data

        except (
            OSError,
            json.JSONDecodeError,
            ValueError,
            TypeError,
        ) as error:

            print(
                f"⚠ Project loading failed: {error}"
            )

            self.projects = []

    def save(self):
        folder = os.path.dirname(
            self.file_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True,
            )

        temporary_path = (
            self.file_path + ".tmp"
        )

        with open(
            temporary_path,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                self.projects,
                file,
                indent=4,
                ensure_ascii=False,
            )

        os.replace(
            temporary_path,
            self.file_path,
        )

    # =================================================
    # HELPERS
    # =================================================

    @staticmethod
    def _text(
        value,
        default="",
    ):
        if value is None:
            return default

        return str(value).strip()

    def exists(
        self,
        project_id,
    ):
        project_id = self._text(
            project_id
        )

        return any(
            project.get("project_id")
            == project_id
            for project in self.projects
        )

    def get_project(
        self,
        project_id,
    ):
        project_id = self._text(
            project_id
        )

        for project in self.projects:
            if project.get(
                "project_id"
            ) == project_id:
                return project

        return None

    def list_projects(
        self,
    ):
        return list(
            self.projects
        )

    # =================================================
    # REGISTER PROJECT
    # =================================================

    def register_project(
        self,
        project_id,
        customer_id,
        name,
        description="",
        status="planned",
    ):
        project_id = self._text(
            project_id
        )

        customer_id = self._text(
            customer_id
        )

        name = self._text(
            name
        )

        description = self._text(
            description
        )

        status = self._text(
            status,
            "planned",
        ).lower()

        if not project_id:
            raise ValueError(
                "Project ID is required."
            )

        if not customer_id:
            raise ValueError(
                "Customer ID is required."
            )

        if not name:
            raise ValueError(
                "Project name is required."
            )

        if status not in self.VALID_STATUSES:
            raise ValueError(
                "Invalid project status."
            )

        if self.exists(project_id):
            return False

        now = datetime.now().isoformat()

        record = {
            "project_id": project_id,
            "customer_id": customer_id,
            "name": name,
            "description": description,
            "status": status,
            "tasks": [],
            "task_links": [],
            "history": [
                {
                    "event": "project_created",
                    "timestamp": now,
                }
            ],
            "created_at": now,
            "updated_at": now,
        }

        self.projects.append(
            record
        )

        self.save()

        # -------------------------------------------------
        # CUSTOMER → PROJECT CONNECTION
        # -------------------------------------------------

        customer_intelligence = getattr(
            self,
            "customer_intelligence",
            None,
        )

        if customer_intelligence is not None:
            customer = customer_intelligence.get_customer(
                customer_id
            )

            if customer is not None:
                customer_intelligence.link_project(
                    customer_id,
                    project_id,
                )

        if self.audit_log is not None:
            self.audit_log.record(
                "Project registered",
                category="project",
                data={
                    "project_id": project_id,
                    "customer_id": customer_id,
                    "name": name,
                },
            )

        return record

    # =================================================
    # ADD PROJECT TASK
    # =================================================

    def add_task(
        self,
        project_id,
        task_reference,
        task_id=None,
    ):
        project = self.get_project(
            project_id
        )

        if project is None:
            return None

        task_reference = self._text(
            task_reference
        )

        if not task_reference:
            return project

        if task_reference not in project["tasks"]:
            project["tasks"].append(
                task_reference
            )

        # -------------------------------------------------
        # STABLE TASK LINK
        # -------------------------------------------------

        if "task_links" not in project:
            project["task_links"] = []

        task_id = self._text(task_id)

        if task_id:
            existing_link = next(
                (
                    link
                    for link in project["task_links"]
                    if link.get("task_id") == task_id
                ),
                None,
            )

            if existing_link is None:
                project["task_links"].append(
                    {
                        "task_id": task_id,
                        "task": task_reference,
                    }
                )

        now = datetime.now().isoformat()

        project["history"].append(
            {
                "event": "task_added",
                "task": task_reference,
                "timestamp": now,
            }
        )

        project["updated_at"] = now

        self.save()

        return project

    # =================================================
    # ADD PROJECT OPPORTUNITY
    # =================================================

    def add_opportunity(
        self,
        project_id,
        opportunity_id,
    ):
        project = self.get_project(
            project_id
        )

        if project is None:
            return None

        opportunity_id = self._text(
            opportunity_id
        )

        if not opportunity_id:
            return project

        if "opportunity_links" not in project:
            project["opportunity_links"] = []

        existing_link = next(
            (
                link
                for link in project["opportunity_links"]
                if link.get("opportunity_id") == opportunity_id
            ),
            None,
        )

        if existing_link is None:
            project["opportunity_links"].append(
                {
                    "opportunity_id": opportunity_id,
                }
            )

        now = datetime.now().isoformat()

        project["history"].append(
            {
                "event": "opportunity_added",
                "opportunity_id": opportunity_id,
                "timestamp": now,
            }
        )

        project["updated_at"] = now

        self.save()

        if self.audit_log is not None:
            self.audit_log.record(
                "Opportunity linked to project",
                category="project",
                data={
                    "project_id": project_id,
                    "opportunity_id": opportunity_id,
                },
            )

        return project

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        counts = {
            status: 0
            for status in self.VALID_STATUSES
        }

        for project in self.projects:
            status = project.get(
                "status",
                "planned",
            )

            if status in counts:
                counts[status] += 1

        return {
            "total": len(
                self.projects
            ),
            "statuses": counts,
            "file_path": self.file_path,
        }
