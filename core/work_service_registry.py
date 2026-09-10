import json
import os
from datetime import datetime


class WorkServiceRegistry:

    """
    Registry of real customer/work services that Xyfuss can execute.

    This describes commercial work without duplicating the underlying
    capability or execution engine.
    """

    def __init__(
        self,
        file_path="data/work_services.json"
    ):
        self.file_path = file_path
        self.services = {}

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(self.file_path):
            self.services = {}
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

            if isinstance(data, dict):
                self.services = data
            else:
                self.services = {}

        except (
            OSError,
            json.JSONDecodeError
        ):
            self.services = {}

    def save(self):

        folder = os.path.dirname(self.file_path)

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
                self.services,
                file,
                indent=4,
                ensure_ascii=False
            )

    # -------------------------------------------------
    # REGISTER
    # -------------------------------------------------

    def register(
        self,
        name,
        category="general",
        description="",
        capability="",
        executor="",
        inputs=None,
        deliverables=None,
        verification=None,
        risk_level="unknown",
        autonomy="approval_required",
        matching_skills=None,
        metadata=None
    ):

        name = str(
            name
        ).strip().lower()

        if not name:
            raise ValueError(
                "Work service name is required."
            )

        inputs = (
            inputs
            if isinstance(inputs, list)
            else []
        )

        deliverables = (
            deliverables
            if isinstance(deliverables, list)
            else []
        )

        verification = (
            verification
            if isinstance(verification, list)
            else []
        )

        matching_skills = (
            matching_skills
            if isinstance(matching_skills, list)
            else []
        )

        metadata = (
            metadata
            if isinstance(metadata, dict)
            else {}
        )

        existing = self.services.get(name)

        created = (
            existing.get("created")
            if existing
            else datetime.now().isoformat()
        )

        self.services[name] = {
            "name": name,
            "category": category,
            "description": description,
            "capability": capability,
            "executor": executor,
            "inputs": inputs,
            "deliverables": deliverables,
            "verification": verification,
            "risk_level": risk_level,
            "autonomy": autonomy,
            "matching_skills": matching_skills,
            "status": "available",
            "created": created,
            "updated": datetime.now().isoformat(),
            "metadata": metadata,
        }

        self.save()

        return self.services[name]

    # -------------------------------------------------
    # UNREGISTER
    # -------------------------------------------------

    def unregister(
        self,
        name
    ):

        name = str(
            name
        ).strip().lower()

        if name not in self.services:
            return False

        del self.services[name]

        self.save()

        return True

    # -------------------------------------------------
    # GET
    # -------------------------------------------------

    def get(
        self,
        name
    ):

        return self.services.get(
            str(name).strip().lower()
        )

    # -------------------------------------------------
    # EXISTS
    # -------------------------------------------------

    def exists(
        self,
        name
    ):

        return (
            str(name).strip().lower()
            in self.services
        )

    # -------------------------------------------------
    # LIST
    # -------------------------------------------------

    def list(
        self,
        category=None
    ):

        values = list(
            self.services.values()
        )

        if category is not None:

            category = str(
                category
            ).strip().lower()

            values = [
                item
                for item in values
                if str(
                    item.get(
                        "category",
                        ""
                    )
                ).lower() == category
            ]

        return sorted(
            values,
            key=lambda item: item.get(
                "name",
                ""
            )
        )

    # -------------------------------------------------
    # FIND BY CAPABILITY
    # -------------------------------------------------

    def find_by_capability(
        self,
        capability
    ):

        capability = str(
            capability
        ).strip().lower()

        return [
            item
            for item in self.services.values()
            if str(
                item.get(
                    "capability",
                    ""
                )
            ).lower() == capability
        ]

    # -------------------------------------------------
    # FIND BY SKILL
    # -------------------------------------------------

    def find_by_skill(
        self,
        skill
    ):

        skill = str(
            skill
        ).strip().lower()

        results = []

        for item in self.services.values():

            skills = [
                str(value).lower()
                for value in item.get(
                    "matching_skills",
                    []
                )
            ]

            if skill in skills:
                results.append(item)

        return results

    # -------------------------------------------------
    # SHOW
    # -------------------------------------------------

    def show(self):

        print(
            "\n===== XYFUSS WORK SERVICES ====="
        )

        if not self.services:

            print(
                "No work services registered."
            )

            return

        for item in self.list():

            print(
                f"\n✓ {item['name']}"
            )

            print(
                "  Category:",
                item.get(
                    "category",
                    "general"
                )
            )

            print(
                "  Capability:",
                item.get(
                    "capability",
                    ""
                )
            )

            print(
                "  Executor:",
                item.get(
                    "executor",
                    ""
                )
            )

            print(
                "  Risk:",
                item.get(
                    "risk_level",
                    "unknown"
                )
            )

            print(
                "  Autonomy:",
                item.get(
                    "autonomy",
                    "approval_required"
                )
            )

            print(
                "  Description:",
                item.get(
                    "description",
                    ""
                )
            )
