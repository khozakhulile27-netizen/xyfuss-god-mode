from datetime import datetime


class NotificationService:

    def __init__(
        self,
        file_path="data/notifications.json",
    ):
        self.file_path = file_path
        self.notifications = []
        self.load()

    def load(self):

        import json
        import os

        if not os.path.exists(self.file_path):
            self.notifications = []
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            self.notifications = (
                data
                if isinstance(data, list)
                else []
            )

        except (
            OSError,
            json.JSONDecodeError,
        ):
            self.notifications = []

    def save(self):

        import json
        import os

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
                self.notifications,
                file,
                indent=4,
                ensure_ascii=False,
            )

    def notify(self, title, message):

        item = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "title": title,
            "message": message
        }

        self.notifications.append(item)
        self.save()

        print(f"\n[NOTIFICATION] {title}")
        print(message)

    def show_notifications(self):

        print("\n===== XYFUSS NOTIFICATIONS =====")

        if not self.notifications:
            print("No notifications.")
            return

        for note in self.notifications:
            print(f"[{note['time']}] {note['title']}")
            print(f"  {note['message']}")
            print()

    def clear(self):

        self.notifications.clear()
        self.save()

        print("Notifications cleared.")
