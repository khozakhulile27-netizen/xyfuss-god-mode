import os
import uuid
from datetime import datetime

import stripe


_PROVIDER_VERIFICATION_TOKEN = object()


class PaymentGateway:

    VERSION = 1
    DEFAULT_CURRENCY = "ZAR"

    def __init__(
        self,
        payment_profile=None,
        revenue_tracker=None,
        notifications=None,
        audit_log=None,
        event_bus=None,
        order_store=None,
    ):
        self.payment_profile = payment_profile
        self.revenue_tracker = revenue_tracker
        self.notifications = notifications
        self.audit_log = audit_log
        self.event_bus = event_bus
        self.order_store = order_store

        self.provider = "stripe"
        self.currency = self.DEFAULT_CURRENCY

        self.secret_key = os.environ.get(
            "XYFUSS_STRIPE_SECRET_KEY"
        )

        self.webhook_secret = os.environ.get(
            "XYFUSS_STRIPE_WEBHOOK_SECRET"
        )

        if self.secret_key:
            stripe.api_key = self.secret_key

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):
        return {
            "version": self.VERSION,
            "provider": self.provider,
            "currency": self.currency,
            "configured": bool(self.secret_key),
            "webhook_configured": bool(self.webhook_secret),
        }

    # -------------------------------------------------
    # ORDER
    # -------------------------------------------------

    def create_order(
        self,
        title,
        amount,
        customer_reference=None,
        metadata=None,
        provider="stripe",
    ):
        provider = str(provider or "").strip().lower()
        if provider not in {"stripe", "paystack"}:
            raise ValueError("Unsupported payment provider.")

        title = str(title).strip()

        if not title:
            raise ValueError(
                "Order title is required."
            )

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            raise ValueError(
                "Order amount must be numeric."
            )

        if amount <= 0:
            raise ValueError(
                "Order amount must be greater than zero."
            )

        order_id = (
            "XYFUSS-"
            + uuid.uuid4().hex[:12].upper()
        )

        order = {
            "order_id": order_id,
            "title": title,
            "amount": amount,
            "currency": self.currency,
            "payment_requirement": "full_payment",
            "status": "created",
            "customer_reference": (
                str(customer_reference).strip()
                if customer_reference
                else None
            ),
            "metadata": (
                metadata
                if isinstance(metadata, dict)
                else {}
            ),
            "provider": provider,
            "created_at": datetime.now().isoformat(),
        }
        if provider == "paystack" or (
            provider == "stripe"
            and self.secret_key
            and self.secret_key.startswith("sk_test_")
        ):
            order["payment_mode"] = "test"

        if self.audit_log is not None:
            self.audit_log.record(
                "Payment order created",
                category="finance",
                data=order,
            )

        # -------------------------------------------------
        # PERSIST ORDER
        # -------------------------------------------------

        if self.order_store is not None:
            self.order_store.create(order)

        if self.event_bus is not None:
            self.event_bus.publish(
                "payment_order_created",
                order,
            )

        return order

    # -------------------------------------------------
    # STRIPE CHECKOUT
    # -------------------------------------------------

    def create_checkout_session(
        self,
        order,
        success_url,
        cancel_url,
    ):
        if order.get("provider", self.provider) != "stripe":
            raise ValueError("Stripe checkout requires a Stripe order.")

        if not self.secret_key:
            raise RuntimeError(
                "Stripe secret key is not configured."
            )

        if order.get("payment_requirement") != "full_payment":
            raise ValueError(
                "Xyfuss requires full payment before work."
            )

        amount_minor = int(
            round(
                float(order["amount"]) * 100
            )
        )

        session = stripe.checkout.Session.create(
            mode="payment",
            line_items=[
                {
                    "price_data": {
                        "currency": (
                            order["currency"].lower()
                        ),
                        "product_data": {
                            "name": order["title"],
                        },
                        "unit_amount": amount_minor,
                    },
                    "quantity": 1,
                }
            ],
            metadata={
                "xyfuss_order_id": order["order_id"],
            },
            success_url=success_url,
            cancel_url=cancel_url,
        )

        order["status"] = "pending"
        order["checkout_session_id"] = session.id
        order["checkout_url"] = session.url
        order["updated_at"] = datetime.now().isoformat()

        # -------------------------------------------------
        # PERSIST CHECKOUT STATE
        # -------------------------------------------------

        if self.order_store is not None:
            self.order_store.update(
                order["order_id"],
                {
                    "status": order["status"],
                    "checkout_session_id": order["checkout_session_id"],
                    "checkout_url": order["checkout_url"],
                    "updated_at": order["updated_at"],
                },
            )

        return order

    # -------------------------------------------------
    # WEBHOOK VERIFICATION
    # -------------------------------------------------

    def verify_webhook(
        self,
        payload,
        signature,
    ):
        if not self.webhook_secret:
            raise RuntimeError(
                "Stripe webhook secret is not configured."
            )

        return stripe.Webhook.construct_event(
            payload,
            signature,
            self.webhook_secret,
        )

    # -------------------------------------------------
    # WEBHOOK PROCESSING
    # -------------------------------------------------

    def process_webhook(
        self,
        payload,
        signature,
    ):
        """
        Process a Stripe-signed webhook.

        Xyfuss only treats a payment as real revenue when:
        1. Stripe signature verification succeeds.
        2. The checkout session reports payment_status=paid.
        3. The checkout session belongs to a Xyfuss order.
        """

        event = self.verify_webhook(
            payload,
            signature,
        )

        if event["type"] != "checkout.session.completed":
            return {
                "handled": False,
                "event_type": event["type"],
            }

        session = event["data"]["object"]

        payment_status = session.get(
            "payment_status"
        )

        if payment_status != "paid":
            return {
                "handled": False,
                "reason": "Stripe payment is not marked paid.",
                "payment_status": payment_status,
            }

        metadata = session.get(
            "metadata",
            {}
        )

        order_id = metadata.get(
            "xyfuss_order_id"
        )

        if not order_id:
            raise ValueError(
                "Stripe session is missing xyfuss_order_id."
            )

        transaction_id = (
            session.get("payment_intent")
            or session.get("id")
        )

        # -------------------------------------------------
        # DUPLICATE PAYMENT PROTECTION
        # -------------------------------------------------

        if self.order_store is None:
            raise RuntimeError(
                "OrderStore is not configured."
            )

        existing_order = (
            self.order_store.find_by_transaction_id(
                transaction_id
            )
        )

        if existing_order is not None:
            return {
                "handled": False,
                "duplicate": True,
                "reason": "Payment transaction already processed.",
                "transaction_id": transaction_id,
                "order_id": existing_order.get(
                    "order_id"
                ),
                "order_status": existing_order.get(
                    "status"
                ),
            }

        amount_total = session.get(
            "amount_total"
        )

        if amount_total is None:
            raise ValueError(
                "Stripe session is missing amount_total."
            )

        amount = float(amount_total) / 100.0

        currency = (
            session.get(
                "currency",
                self.currency,
            ).upper()
        )

        # -------------------------------------------------
        # LOAD STORED XYFUSS ORDER
        # -------------------------------------------------

        if self.order_store is None:
            raise RuntimeError(
                "OrderStore is not configured."
            )

        order = self.order_store.get(order_id)

        if order is None:
            raise ValueError(
                f"Xyfuss order not found: {order_id}"
            )
        if order.get("provider", self.provider) != "stripe":
            raise ValueError("Stripe payment cannot confirm a non-Stripe order.")

        # -------------------------------------------------
        # VERIFY PAYMENT AGAINST ORIGINAL ORDER
        # -------------------------------------------------

        expected_amount = float(
            order.get("amount", 0)
        )

        expected_currency = str(
            order.get(
                "currency",
                self.currency,
            )
        ).upper()

        if abs(amount - expected_amount) > 0.01:
            raise ValueError(
                "Stripe payment amount does not match "
                "the Xyfuss order amount."
            )

        if currency != expected_currency:
            raise ValueError(
                "Stripe payment currency does not match "
                "the Xyfuss order currency."
            )

        if order.get("payment_requirement") != "full_payment":
            raise ValueError(
                "Xyfuss order is not configured for full payment."
            )

        # -------------------------------------------------
        # CONFIRM THE STORED ORDER
        # -------------------------------------------------

        verified_order = self._confirm_verified_payment(
            order=order,
            transaction_id=transaction_id,
            _verification_token=_PROVIDER_VERIFICATION_TOKEN,
            evidence=[
                "stripe_webhook_signature_verified",
                "stripe_payment_status_paid",
                "xyfuss_order_loaded_from_store",
                "xyfuss_amount_verified",
                "xyfuss_currency_verified",
                f"stripe_event:{event['id']}",
                f"stripe_session:{session.get('id')}",
            ],
        )

        return {
            "handled": True,
            "event_type": event["type"],
            "event_id": event["id"],
            "order": verified_order,
            "revenue_recorded": (
                verified_order.get("revenue_recorded") is True
            ),
            "work_authorized": self.can_start_work(
                verified_order
            ),
        }

    # -------------------------------------------------
    # PAYMENT CONFIRMATION
    # -------------------------------------------------

    def confirm_payment(
        self,
        order,
        transaction_id,
        evidence=None,
    ):
        transaction_id = str(transaction_id or "").strip()
        if not transaction_id:
            raise ValueError("Transaction ID is required.")

        raise RuntimeError(
            "Direct payment confirmation is not allowed. "
            "Use the verified payment-provider webhook."
        )

    def _confirm_verified_payment(
        self,
        order,
        transaction_id,
        evidence=None,
        _verification_token=None,
        provider=None,
        record_revenue=True,
        payment_mode=None,
    ):
        if _verification_token is not _PROVIDER_VERIFICATION_TOKEN:
            raise RuntimeError(
                "Verified payment-provider evidence is required."
            )

        transaction_id = str(
            transaction_id
        ).strip()

        if not transaction_id:
            raise ValueError(
                "Verified transaction ID is required."
            )

        provider = str(provider or self.provider).strip().lower()
        if provider not in {"stripe", "paystack"}:
            raise ValueError("Unsupported verified payment provider.")
        if order.get("provider", self.provider) != provider:
            raise ValueError("Verified payment provider does not match the order.")

        order["status"] = "paid"
        order["transaction_id"] = transaction_id
        order["payment_provider_verified"] = True
        order["payment_verification_source"] = f"{provider}_webhook"
        if payment_mode is not None:
            order["payment_mode"] = str(payment_mode)
        order["paid_at"] = datetime.now().isoformat()
        order["evidence"] = (
            evidence
            if isinstance(evidence, list)
            else []
        )

        order["updated_at"] = datetime.now().isoformat()

        if self.order_store is not None:
            self.order_store.update(
                order["order_id"],
                order,
            )

        # -------------------------------------------------
        # RECORD VERIFIED REVENUE
        # -------------------------------------------------

        order["revenue_recorded"] = False

        if (
            record_revenue
            and order.get("payment_mode") != "test"
            and self.revenue_tracker is not None
        ):
            try:
                revenue_result = self.revenue_tracker.record_payment(
                    transaction_id=transaction_id,
                    source=(
                        "order:"
                        f"{order.get('order_id')}"
                    ),
                    amount=order.get("amount", 0),
                    currency=order.get(
                        "currency",
                        self.currency,
                    ),
                    received_at=order.get(
                        "paid_at"
                    ),
                    verification=True,
                    description=(
                        "Full payment for "
                        f"{order.get('title', '')}"
                    ),
                    category="customer_payment",
                    customer_reference=order.get(
                        "customer_reference"
                    ),
                    evidence=order.get(
                        "evidence",
                        [],
                    ),
                    metadata={
                        "xyfuss_order_id": order.get(
                            "order_id"
                        ),
                        "payment_provider": provider,
                        "payment_confirmation": True,
                    },
                    record_type="real",
                )
                order["revenue_recorded"] = (
                    revenue_result is True
                )
            except Exception:
                order["revenue_recorded"] = False

        if self.order_store is not None:
            self.order_store.update(
                order["order_id"],
                order,
            )

        if self.audit_log is not None:
            audit_message = (
                "Test payment verified"
                if order.get("payment_mode") == "test"
                else "Full payment verified"
            )
            self.audit_log.record(
                audit_message,
                category="finance",
                data=order,
            )

        if self.event_bus is not None:
            event_name = (
                "payment_test_verified"
                if order.get("payment_mode") == "test"
                else "payment_verified"
            )
            self.event_bus.publish(event_name, order)

        if self.notifications is not None:
            if order.get("payment_mode") == "test":
                self.notifications.notify(
                    "Test payment verified",
                    (
                        f"Test payment verified for {order.get('title', '')}. "
                        "No revenue was recorded and no work was authorized."
                    ),
                )
            else:
                self.notifications.notify(
                    "Full payment verified",
                    (
                        f"Payment verified for "
                        f"{order.get('title', '')}. "
                        "Xyfuss may now begin the work."
                    ),
                )

        return order

    # -------------------------------------------------
    # WORK AUTHORIZATION
    # -------------------------------------------------

    def can_start_work(self, order):
        provider = str(order.get("provider", self.provider)).lower()
        return (
            provider in {"stripe", "paystack"}
            and order.get("payment_mode") != "test"
            and order.get("payment_requirement") == "full_payment"
            and order.get("status") == "paid"
            and order.get("payment_provider_verified") is True
            and order.get("payment_verification_source") == f"{provider}_webhook"
        )
