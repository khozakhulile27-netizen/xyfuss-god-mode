from datetime import datetime


class NotificationService:

    def __init__(self):
        self.notifications = []

    def notify(self, title, message):

        item = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "title": title,
            "message": message
        }

        self.notifications.append(item)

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
        print("Notifications cleared.")
