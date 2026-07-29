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
                with open(self.file_path, "r") as file:
                    self.logs = json.load(file)

            except:
                self.logs = []


    def save(self):

        folder = os.path.dirname(self.file_path)

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        with open(self.file_path, "w") as file:
            json.dump(self.logs, file, indent=4)


    def record(self, event, category="system"):

        entry = {
            "time": str(datetime.now()),
            "category": category,
            "event": event
        }

        self.logs.append(entry)

        self.save()

        print("Audit recorded:", event)


    def show_logs(self):

        print("\n===== XYFUSS AUDIT LOG =====")

        if not self.logs:
            print("No events recorded.")
            return

        for log in self.logs:

            print(
                f"{log['time']} | "
                f"{log['category']} | "
                f"{log['event']}"
            )
