import json
import os
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage


class NotificationService:

    def __init__(
        self,
        file_path="data/notifications.json",
    ):
        self.file_path = file_path
        self.notifications = []
        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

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

    # -------------------------------------------------
    # EMAIL CONFIGURATION
    # -------------------------------------------------

    def email_configured(self):

        return bool(
            os.environ.get("XYFUSS_EMAIL_TO")
            and os.environ.get("XYFUSS_SMTP_HOST")
            and os.environ.get("XYFUSS_SMTP_PORT")
            and os.environ.get("XYFUSS_SMTP_USERNAME")
            and os.environ.get("XYFUSS_SMTP_PASSWORD")
        )

    def send_email(self, title, message):

        if not self.email_configured():
            print(
                "[EMAIL] Email notifications are not configured."
            )
            return False

        recipient = os.environ["XYFUSS_EMAIL_TO"]
        host = os.environ["XYFUSS_SMTP_HOST"]
        port = int(os.environ["XYFUSS_SMTP_PORT"])
        username = os.environ["XYFUSS_SMTP_USERNAME"]
        password = os.environ["XYFUSS_SMTP_PASSWORD"]

        sender = os.environ.get(
            "XYFUSS_EMAIL_FROM",
            username,
        )

        email = EmailMessage()

        email["Subject"] = f"[Xyfuss] {title}"
        email["From"] = sender
        email["To"] = recipient

        email.set_content(
            f"""Xyfuss God Mode Notification

Time:
{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Event:
{title}

Message:
{message}

--
Xyfuss God Mode
"""
        )

        context = ssl.create_default_context()

        try:

            if port == 465:

                with smtplib.SMTP_SSL(
                    host,
                    port,
                    context=context,
                    timeout=20,
                ) as smtp:

                    smtp.login(
                        username,
                        password,
                    )

                    smtp.send_message(email)

            else:

                with smtplib.SMTP(
                    host,
                    port,
                    timeout=20,
                ) as smtp:

                    smtp.starttls(
                        context=context
                    )

                    smtp.login(
                        username,
                        password,
                    )

                    smtp.send_message(email)

            print(
                f"[EMAIL] Notification sent to {recipient}"
            )

            return True

        except Exception as error:

            print(
                f"[EMAIL ERROR] {error}"
            )

            return False

    # -------------------------------------------------
    # NOTIFICATION
    # -------------------------------------------------

    def notify(self, title, message):

        item = {
            "time": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "title": title,
            "message": message,
        }

        self.notifications.append(item)
        self.save()

        print(
            f"\n[NOTIFICATION] {title}"
        )

        print(message)

        # Email failure must NOT break Xyfuss.
        self.send_email(
            title,
            message,
        )

    # -------------------------------------------------
    # DISPLAY
    # -------------------------------------------------

    def show_notifications(self):

        print(
            "\n===== XYFUSS NOTIFICATIONS ====="
        )

        if not self.notifications:
            print("No notifications.")
            return

        for note in self.notifications:

            print(
                f"[{note['time']}] "
                f"{note['title']}"
            )

            print(
                f"  {note['message']}"
            )

            print()

    # -------------------------------------------------
    # CLEAR
    # -------------------------------------------------

    def clear(self):

        self.notifications.clear()
        self.save()

        print(
            "Notifications cleared."
        )
