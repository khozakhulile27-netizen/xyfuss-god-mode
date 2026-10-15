import json
import os
import tempfile
from datetime import datetime


class AuditLog:

    def __init__(self, file_path="data/audit_log.json"):

        self.file_path = file_path
        self.logs = []
        self.load_error = None

        self.load()

    def load(self):
        self.load_error = None

        if not os.path.exists(self.file_path):
            self.logs = []
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

            if not isinstance(data, list):
                raise ValueError(
                    "Audit history must contain a JSON list."
                )

            self.logs = data

        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self.logs = []
            self.load_error = exc

    def save(self):
        if self.load_error is not None:
            raise RuntimeError(
                "Audit history could not be loaded safely; "
                "refusing to overwrite the existing file."
            ) from self.load_error

        folder = os.path.dirname(self.file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)

        directory = folder or "."
        descriptor, temporary_path = tempfile.mkstemp(
            dir=directory,
            prefix=".xyfuss_audit_log_",
            suffix=".tmp",
        )

        try:
            with os.fdopen(
                descriptor,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    self.logs,
                    file,
                    indent=4
                )
                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_path, self.file_path)

        except Exception:
            try:
                os.close(descriptor)
            except OSError:
                pass

            try:
                os.remove(temporary_path)
            except OSError:
                pass

            raise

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

        try:
            self.save()
        except Exception:
            self.logs.pop()
            raise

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

        previous_logs = self.logs
        self.logs = []

        try:
            self.save()
        except Exception:
            self.logs = previous_logs
            raise

        print("Audit history cleared.")
