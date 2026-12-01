"""Test-mode Paystack gateway for Xyfuss.

Signed webhooks are independently verified with Paystack's transaction API.
Successful test transactions update test orders for lifecycle testing only:
they never record real revenue or authorize work.
"""
import json
from core.payment_gateway import _PROVIDER_VERIFICATION_TOKEN


class PaystackPaymentGateway:
    VERSION = 2

    def __init__(self, provider, order_store, payment_gateway):
        if provider is None or order_store is None or payment_gateway is None:
            raise ValueError("Paystack provider, OrderStore and PaymentGateway are required.")
        self.provider = provider
        self.order_store = order_store
        self.payment_gateway = payment_gateway

    def status(self):
        configured = self.provider.status()["configured"]
        return {
            "version": self.VERSION,
            "provider": "paystack",
            "mode": "test",
            "configured": configured,
            "webhook_configured": configured,
            "live_mode_enabled": False,
            "authorizes_work": False,
            "records_real_revenue": False,
        }

    def process_webhook(self, payload, signature):
        """Verify a signed Paystack event and confirm a test order only."""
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
                "handled": False, "event_type": event_type,
                "payment_verified": False, "work_authorized": False,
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
        if metadata.get("xyfuss_mode") != "test":
            raise ValueError("Paystack event is not marked as a test transaction.")
        order_id = str(metadata.get("xyfuss_order_id") or "").strip()
        if not order_id:
            raise ValueError("Paystack event is missing the Xyfuss order ID.")

        order = self.order_store.get(order_id)
        if order is None:
            raise ValueError("Xyfuss order was not found.")
        if order.get("provider") != "paystack" or order.get("payment_mode") != "test":
            raise ValueError("Paystack test payment cannot confirm this order.")
        if order.get("payment_requirement") != "full_payment":
            raise ValueError("Xyfuss requires full payment before confirmation.")
        if order.get("status") == "paid":
            return {
                "handled": False,
                "duplicate": order.get("transaction_id") == reference,
                "reason": "Xyfuss order is already paid.",
                "reference": reference, "order_id": order_id,
                "payment_verified": False, "work_authorized": False,
            }
        if order.get("status") not in {"created", "pending"}:
            raise ValueError("Xyfuss order is not in a payable state.")

        existing = self.order_store.find_by_transaction_id(reference)
        if existing is not None:
            return {
                "handled": False, "duplicate": True,
                "reference": reference, "order_id": existing.get("order_id"),
                "payment_verified": False, "work_authorized": False,
            }

        evidence = self.provider.verify_transaction(reference, order)
        if (
            not isinstance(evidence, dict)
            or evidence.get("verified") is not True
            or evidence.get("provider") != "paystack"
            or evidence.get("reference") != reference
            or evidence.get("order_id") != order_id
            or not isinstance(evidence.get("checks"), dict)
            or not evidence["checks"]
            or any(value is not True for value in evidence["checks"].values())
        ):
            return {
                "handled": False, "reference": reference, "order_id": order_id,
                "verification": evidence, "payment_verified": False,
                "work_authorized": False,
            }

        verified_order = self.payment_gateway._confirm_verified_payment(
            order=order,
            transaction_id=reference,
            evidence=[
                "paystack_webhook_signature_verified",
                "paystack_transaction_api_verified",
                "xyfuss_order_loaded_from_store",
                "xyfuss_test_mode_enforced",
            ],
            _verification_token=_PROVIDER_VERIFICATION_TOKEN,
            provider="paystack",
            record_revenue=False,
            payment_mode="test",
        )
        return {
            "handled": True, "reference": reference, "order_id": order_id,
            "order": verified_order, "payment_verified": True,
            "revenue_recorded": False, "work_authorized": False,
            "next_step": "test_payment_confirmed_no_revenue_or_work",
        }
