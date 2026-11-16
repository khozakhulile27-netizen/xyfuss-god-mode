"""Consent-gated email delivery for verified customer work.

This module deliberately does not accept work, approve payments, or infer
customer consent.  A caller must supply a verified opportunity and an
explicit, order-scoped customer delivery authorisation.
"""
import mimetypes
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path


class ClientDeliveryService:
    """Send verified deliverable files to the customer who authorised delivery."""

    MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024
    MAX_TOTAL_ATTACHMENT_BYTES = 25 * 1024 * 1024
    EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

    def __init__(self, allowed_output_roots=None, environ=None, smtp_factory=None,
                 smtp_ssl_factory=None):
        self.environ = os.environ if environ is None else environ
        configured_roots = allowed_output_roots
        if configured_roots is None:
            configured_roots = [
                item for item in self.environ.get(
                    "XYFUSS_DELIVERY_OUTPUT_DIRS", ""
                ).split(os.pathsep) if item
            ]
        self.allowed_output_roots = tuple(
            Path(root).expanduser().resolve() for root in configured_roots
        )
        self.smtp_factory = smtp_factory or smtplib.SMTP
        self.smtp_ssl_factory = smtp_ssl_factory or smtplib.SMTP_SSL

    def _blocked(self, reason, opportunity_id=None):
        return {
            "status": "delivery_blocked",
            "reason": reason,
            "opportunity_id": opportunity_id,
        }

    def _authorised_recipient(self, opportunity):
        metadata = opportunity.get("metadata")
        if not isinstance(metadata, dict):
            return None, "Customer delivery metadata is missing."

        consent = metadata.get("customer_delivery_authorization")
        if not isinstance(consent, dict) or consent.get("authorized") is not True:
            return None, "Explicit customer delivery authorisation is required."

        opportunity_id = str(opportunity.get("opportunity_id") or "")
        if not opportunity_id or str(consent.get("opportunity_id") or "") != opportunity_id:
            return None, "Customer delivery authorisation does not match this order."

        if not str(consent.get("authorized_at") or "").strip():
            return None, "Customer delivery authorisation timestamp is missing."

        recipient = str(consent.get("recipient_email") or "").strip()
        recorded_email = str(metadata.get("customer_email") or "").strip()
        if not recipient or recipient != recorded_email:
            return None, "Authorised recipient does not match the customer's recorded email."

        if not self.EMAIL_PATTERN.fullmatch(recipient):
            return None, "Customer email address is invalid."

        return recipient, None

    def _attachment_paths(self, verification, opportunity_id):
        if not self.allowed_output_roots:
            return None, "No approved delivery output directory is configured."

        deliverables = verification.get("deliverables")
        if not isinstance(deliverables, dict) or not deliverables:
            return None, "Verified deliverable files are missing."

        paths = []
        total_size = 0
        for label, raw_path in deliverables.items():
            if not isinstance(raw_path, (str, Path)) or not str(raw_path).strip():
                return None, "Deliverable is not a file path: " + str(label)

            path = Path(raw_path).expanduser()
            try:
                resolved = path.resolve(strict=True)
            except (OSError, RuntimeError):
                return None, "Deliverable file does not exist: " + str(label)

            if not resolved.is_file():
                return None, "Deliverable is not a regular file: " + str(label)

            if not any(resolved.is_relative_to(root) for root in self.allowed_output_roots):
                return None, "Deliverable is outside the approved output directories: " + str(label)

            size = resolved.stat().st_size
            if size > self.MAX_ATTACHMENT_BYTES:
                return None, "Deliverable exceeds the per-file attachment limit: " + str(label)
            total_size += size
            if total_size > self.MAX_TOTAL_ATTACHMENT_BYTES:
                return None, "Deliverables exceed the total attachment limit."

            paths.append((str(label), resolved))

        return paths, None

    def _smtp_configuration(self):
        required = (
            "XYFUSS_SMTP_HOST",
            "XYFUSS_SMTP_PORT",
            "XYFUSS_SMTP_USERNAME",
            "XYFUSS_SMTP_PASSWORD",
        )
        if any(not str(self.environ.get(key) or "").strip() for key in required):
            return None, "Customer delivery email is not configured."

        try:
            port = int(self.environ["XYFUSS_SMTP_PORT"])
        except (TypeError, ValueError):
            return None, "SMTP port configuration is invalid."

        if not 1 <= port <= 65535:
            return None, "SMTP port configuration is invalid."

        username = str(self.environ["XYFUSS_SMTP_USERNAME"]).strip()
        sender = str(self.environ.get("XYFUSS_EMAIL_FROM") or username).strip()
        if not self.EMAIL_PATTERN.fullmatch(sender):
            return None, "Configured sender email address is invalid."

        return {
            "host": str(self.environ["XYFUSS_SMTP_HOST"]).strip(),
            "port": port,
            "username": username,
            "password": str(self.environ["XYFUSS_SMTP_PASSWORD"]),
            "sender": sender,
        }, None

    def send_verified_deliverables(self, opportunity, verification):
        """Send files only after order-scoped consent and successful verification."""
        if not isinstance(opportunity, dict):
            return self._blocked("Opportunity record is invalid.")
        opportunity_id = opportunity.get("opportunity_id")
        if not opportunity_id:
            return self._blocked("Opportunity ID is missing.")

        if not isinstance(verification, dict) or verification.get("verified") is not True:
            return self._blocked("Work delivery verification has not passed.", opportunity_id)
        if verification.get("opportunity_id") != opportunity_id:
            return self._blocked("Verification does not match this order.", opportunity_id)

        recipient, error = self._authorised_recipient(opportunity)
        if error:
            return self._blocked(error, opportunity_id)

        paths, error = self._attachment_paths(verification, opportunity_id)
        if error:
            return self._blocked(error, opportunity_id)

        config, error = self._smtp_configuration()
        if error:
            return self._blocked(error, opportunity_id)

        message = EmailMessage()
        message["Subject"] = "Your completed work from Xyfuss"
        message["From"] = config["sender"]
        message["To"] = recipient
        message.set_content(
            "Hello,\n\nYour requested work has been completed and verified. "
            "The deliverables are attached.\n\n"
            "Order reference: " + str(opportunity_id) + "\n\n"
            "Regards,\nXyfuss God Mode"
        )

        for label, path in paths:
            content_type, encoding = mimetypes.guess_type(path.name)
            if content_type is None or encoding is not None:
                content_type = "application/octet-stream"
            maintype, subtype = content_type.split("/", 1)
            message.add_attachment(
                path.read_bytes(),
                maintype=maintype,
                subtype=subtype,
                filename=path.name,
            )

        try:
            context = ssl.create_default_context()
            if config["port"] == 465:
                with self.smtp_ssl_factory(
                    config["host"], config["port"], context=context, timeout=20
                ) as smtp:
                    smtp.login(config["username"], config["password"])
                    smtp.send_message(message)
            else:
                with self.smtp_factory(
                    config["host"], config["port"], timeout=20
                ) as smtp:
                    smtp.starttls(context=context)
                    smtp.login(config["username"], config["password"])
                    smtp.send_message(message)
        except Exception as error:
            return {
                "status": "delivery_failed",
                "reason": "Email provider did not confirm delivery: " + str(error),
                "opportunity_id": opportunity_id,
                "recipient": recipient,
            }

        return {
            "status": "sent",
            "opportunity_id": opportunity_id,
            "recipient": recipient,
            "delivery_confirmation": "smtp_server_accepted_message_not_mailbox_receipt",
            "attachment_count": len(paths),
            "attachments": [path.name for _, path in paths],
        }
