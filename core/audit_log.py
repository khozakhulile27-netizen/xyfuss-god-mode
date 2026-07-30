import json
import os
from datetime import datetime


class AuditLog:

    def __init__(self, file_path="data/audit_log.json"):

        self.file_path = file_path
        self.logs = []

        self.load()

    def load(self):

        if os.path.exists(self.file_path):

            try:
                with open(
                    self.file_path,
                    "r",
                    encoding="utf-8"
                ) as file:
                    data = json.load(file)

                if isinstance(data, list):
                    self.logs = data
                else:
                    self.logs = []

            except (
                OSError,
                json.JSONDecodeError
            ):
                self.logs = []

    def save(self):

        folder = os.path.dirname(self.file_path)

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        with open(
            self.file_path,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                self.logs,
                file,
                indent=4
            )

    def record(
        self,
        event,
        category="system",
        data=None
    ):

        entry = {
            "time": datetime.now().isoformat(),
            "category": category,
            "event": event,
            "data": data
        }

        self.logs.append(entry)

        self.save()

        print("Audit recorded:", event)

    def show_logs(self):

        print("\n===== XYFUSS AUDIT LOG =====")

        if not self.logs:
            print("No audit events recorded.")
            return

        for log in self.logs:

            time = log.get(
                "time",
                "unknown"
            )

            category = log.get(
                "category",
                "unknown"
            )

            event = log.get(
                "event",
                "unknown"
            )

            print(
                f"{time} | "
                f"{category} | "
                f"{event}"
            )

            data = log.get("data")

            if data is not None:
                print(
                    f"  Data: {data}"
                )

    def clear(self):

        self.logs = []

        self.save()

        print("Audit history cleared.")
