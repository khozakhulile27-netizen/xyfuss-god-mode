"""Test-only Paystack adapter for Xyfuss payment verification.

This adapter validates payment evidence without changing order status,
recording revenue, or authorizing work.
"""

import json


class PaystackPaymentGateway:
    VERSION = 1

    def __init__(self, provider, order_store):
        if provider is None or order_store is None:
            raise ValueError("Paystack provider and OrderStore are required.")

        self.provider = provider
        self.order_store = order_store

    def status(self):
        return {
            "version": self.VERSION,
            "provider": "paystack",
            "mode": "test",
            "configured": self.provider.status()["configured"],
            "live_mode_enabled": False,
            "authorizes_work": False,
        }

    def process_webhook(self, payload, signature):
        """Validate a Paystack event and return evidence only."""
        if not isinstance(payload, bytes):
            raise TypeError("Webhook payload must be raw bytes.")

        if not self.provider.verify_webhook_signature(payload, signature):
            raise ValueError("Paystack webhook signature is invalid.")

        try:
            event = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("Paystack webhook payload is invalid.") from None

        if not isinstance(event, dict):
            raise ValueError("Paystack webhook event must be an object.")

        event_type = event.get("event")
        if event_type != "charge.success":
            return {
                "handled": False,
                "event_type": event_type,
                "payment_verified": False,
                "work_authorized": False,
            }

        data = event.get("data")
        if not isinstance(data, dict):
            raise ValueError("Paystack event is missing transaction data.")

        reference = str(data.get("reference") or "").strip()
        if not reference:
            raise ValueError("Paystack transaction reference is missing.")

        metadata = data.get("metadata")
        if not isinstance(metadata, dict):
            raise ValueError("Paystack event metadata is missing.")

        order_id = str(metadata.get("xyfuss_order_id") or "").strip()
        if not order_id:
            raise ValueError("Paystack event is missing the Xyfuss order ID.")

        order = self.order_store.get(order_id)
        if order is None:
            raise ValueError("Xyfuss order was not found.")

        existing = self.order_store.find_by_transaction_id(reference)
        if existing is not None:
            return {
                "handled": False,
                "duplicate": True,
                "reference": reference,
                "order_id": existing.get("order_id"),
                "payment_verified": False,
                "work_authorized": False,
            }

        evidence = self.provider.verify_transaction(reference, order)

        if not isinstance(evidence, dict) or evidence.get("verified") is not True:
            return {
                "handled": False,
                "reference": reference,
                "order_id": order_id,
                "verification": evidence,
                "payment_verified": False,
                "work_authorized": False,
            }

        return {
            "handled": True,
            "reference": reference,
            "order_id": order_id,
            "verification": evidence,
            "payment_verified": False,
            "revenue_recorded": False,
            "work_authorized": False,
            "next_step": "test_evidence_only",
        }
