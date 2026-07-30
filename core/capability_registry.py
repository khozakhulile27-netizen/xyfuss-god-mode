import json
import os
from datetime import datetime


class CapabilityRegistry:

    def __init__(
        self,
        file_path="data/capabilities.json"
    ):
        self.file_path = file_path
        self.capabilities = {}

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(
            self.file_path
        ):
            self.capabilities = {}
            return

        try:

            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if isinstance(data, dict):
                self.capabilities = data
            else:
                self.capabilities = {}

        except (
            OSError,
            json.JSONDecodeError
        ):

            self.capabilities = {}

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
                self.capabilities,
                file,
                indent=4
            )

    # -------------------------------------------------
    # REGISTER
    # -------------------------------------------------

    def register(
        self,
        name,
        category="general",
        description="",
        commands=None,
        services=None,
        capabilities=None,
        status="available",
        metadata=None
    ):

        name = str(
            name
        ).strip().lower()

        if not name:
            raise ValueError(
                "Capability name is required."
            )

        commands = (
            commands
            if isinstance(commands, list)
            else []
        )

        services = (
            services
            if isinstance(services, list)
            else []
        )

        capabilities = (
            capabilities
            if isinstance(capabilities, list)
            else []
        )

        metadata = (
            metadata
            if isinstance(metadata, dict)
            else {}
        )

        existing = self.capabilities.get(
            name
        )

        created = (
            existing.get(
                "created"
            )
            if existing
            else datetime.now().isoformat()
        )

        self.capabilities[name] = {
            "name": name,
            "category": category,
            "description": description,
            "commands": commands,
            "services": services,
            "capabilities": capabilities,
            "status": status,
            "created": created,
            "updated": datetime.now().isoformat(),
            "metadata": metadata,
        }

        self.save()

        return self.capabilities[name]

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

        if name not in self.capabilities:
            return False

        del self.capabilities[name]

        self.save()

        return True

    # -------------------------------------------------
    # GET
    # -------------------------------------------------

    def get(
        self,
        name
    ):

        return self.capabilities.get(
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
            in self.capabilities
        )

    # -------------------------------------------------
    # LIST
    # -------------------------------------------------

    def list(
        self,
        category=None
    ):

        values = list(
            self.capabilities.values()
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
                ).lower()
                == category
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

    def find(
        self,
        capability
    ):

        capability = str(
            capability
        ).strip().lower()

        results = []

        for item in self.capabilities.values():

            values = [
                str(value).lower()
                for value in item.get(
                    "capabilities",
                    []
                )
            ]

            if capability in values:
                results.append(item)

        return results

    # -------------------------------------------------
    # SHOW
    # -------------------------------------------------

    def show(
        self
    ):

        print(
            "\n===== XYFUSS CAPABILITIES ====="
        )

        if not self.capabilities:

            print(
                "No capabilities registered."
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
                "  Status:",
                item.get(
                    "status",
                    "unknown"
                )
            )

            print(
                "  Description:",
                item.get(
                    "description",
                    ""
                )
            )

            abilities = item.get(
                "capabilities",
                []
            )

            if abilities:

                print(
                    "  Abilities:",
                    ", ".join(abilities)
                )
