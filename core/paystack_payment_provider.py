"""Isolated Paystack test-mode provider for Xyfuss.

This module initializes and verifies test transactions only.
It does not confirm Xyfuss orders, record revenue, or authorize work.
"""

import hashlib
import hmac
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid


class PaystackPaymentProvider:
    VERSION = 1
    API_BASE = "https://api.paystack.co"
    CURRENCY = "ZAR"
    TIMEOUT_SECONDS = 15

    def __init__(self, secret_key=None):
        self.secret_key = (
            secret_key
            if secret_key is not None
            else os.environ.get("XYFUSS_PAYSTACK_TEST_SECRET_KEY", "")
        )
        self.secret_key = str(self.secret_key).strip()

    def status(self):
        configured = self.secret_key.startswith("sk_test_")
        return {
            "version": self.VERSION,
            "provider": "paystack",
            "mode": "test",
            "currency": self.CURRENCY,
            "configured": configured,
            "webhook_configured": configured,
            "live_mode_enabled": False,
        }

    def _require_test_key(self):
        if not self.secret_key.startswith("sk_test_"):
            raise RuntimeError(
                "Paystack test secret key is not configured. "
                "Live keys are not accepted by this provider."
            )

    def _request(self, method, path, payload=None):
        self._require_test_key()

        url = self.API_BASE + path
        body = None
        headers = {
            "Authorization": "Bearer " + self.secret_key,
            "Accept": "application/json",
        }

        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(
            url,
            data=body,
            headers=headers,
            method=method,
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.TIMEOUT_SECONDS,
            ) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            raise RuntimeError(
                "Paystack API request failed with HTTP "
                + str(exc.code)
            ) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise RuntimeError(
                "Paystack API request failed or timed out."
            ) from None

        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise RuntimeError(
                "Paystack returned an invalid response."
            ) from None

        if not isinstance(result, dict) or result.get("status") is not True:
            raise RuntimeError("Paystack did not accept the request.")

        return result

    def initialize_transaction(
        self,
        order,
        email,
        callback_url=None,
    ):
        """Initialize a test checkout without changing Xyfuss order state."""
        self._require_test_key()

        if not isinstance(order, dict) or not order.get("order_id"):
            raise ValueError("A stored Xyfuss order is required.")
        if order.get("provider") != "paystack" or order.get("payment_mode") != "test":
            raise ValueError("Paystack test checkout requires a Paystack test order.")

        if order.get("payment_requirement") != "full_payment":
            raise ValueError("Xyfuss requires full payment before work.")

        try:
            amount = float(order["amount"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("Order amount must be numeric.") from None

        if amount <= 0:
            raise ValueError("Order amount must be greater than zero.")

        currency = str(order.get("currency", self.CURRENCY)).upper()
        if currency != self.CURRENCY:
            raise ValueError("This Paystack provider supports ZAR only.")

        email = str(email or "").strip()
        if not email or "@" not in email:
            raise ValueError("A valid customer email is required.")

        reference = (
            "XYFUSS-"
            + uuid.uuid4().hex
        )

        payload = {
            "email": email,
            "amount": int(round(amount * 100)),
            "currency": currency,
            "reference": reference,
            "metadata": {
                "xyfuss_order_id": str(order["order_id"]),
                "xyfuss_mode": "test",
            },
        }

        if callback_url:
            callback_url = str(callback_url).strip()
            parsed = urllib.parse.urlparse(callback_url)
            if parsed.scheme != "https" or not parsed.netloc:
                raise ValueError("Callback URL must use HTTPS.")
            payload["callback_url"] = callback_url

        result = self._request(
            "POST",
            "/transaction/initialize",
            payload,
        )
        data = result.get("data")

        if not isinstance(data, dict):
            raise RuntimeError("Paystack response is missing transaction data.")

        authorization_url = data.get("authorization_url")
        returned_reference = data.get("reference")

        if not authorization_url or returned_reference != reference:
            raise RuntimeError(
                "Paystack returned incomplete or mismatched checkout data."
            )

        parsed_url = urllib.parse.urlparse(authorization_url)
        if parsed_url.scheme != "https" or parsed_url.hostname != "checkout.paystack.com":
            raise RuntimeError(
                "Paystack returned an unexpected checkout URL."
            )

        return {
            "provider": "paystack",
            "mode": "test",
            "order_id": str(order["order_id"]),
            "reference": reference,
            "authorization_url": authorization_url,
            "initialized": True,
            "payment_verified": False,
            "work_authorized": False,
        }

    def verify_webhook_signature(self, payload, signature):
        """Validate the HMAC-SHA512 signature of the exact raw body."""
        self._require_test_key()

        if not isinstance(payload, bytes):
            raise TypeError("Webhook payload must be raw bytes.")

        signature = str(signature or "").strip()
        if not signature:
            return False

        expected = hmac.new(
            self.secret_key.encode("utf-8"),
            payload,
            hashlib.sha512,
        ).hexdigest()

        return hmac.compare_digest(expected, signature)

    def verify_transaction(self, reference, order):
        """Verify a successful transaction against an expected Xyfuss order.

        This returns verification evidence only. It never marks an order paid,
        records revenue, or authorizes work.
        """
        self._require_test_key()

        reference = str(reference or "").strip()
        if not reference:
            raise ValueError("Paystack transaction reference is required.")

        if not isinstance(order, dict) or not order.get("order_id"):
            raise ValueError("A stored Xyfuss order is required.")
        if order.get("provider") != "paystack" or order.get("payment_mode") != "test":
            raise ValueError("Paystack verification requires a Paystack test order.")

        if order.get("payment_requirement") != "full_payment":
            raise ValueError("Xyfuss requires full payment before work.")

        try:
            expected_amount = int(round(float(order["amount"]) * 100))
        except (KeyError, TypeError, ValueError):
            raise ValueError("Order amount must be numeric.") from None

        expected_currency = str(
            order.get("currency", self.CURRENCY)
        ).upper()

        if expected_amount <= 0 or expected_currency != self.CURRENCY:
            raise ValueError("Order amount or currency is not supported.")

        encoded_reference = urllib.parse.quote(reference, safe="")
        result = self._request(
            "GET",
            "/transaction/verify/" + encoded_reference,
        )
        data = result.get("data")

        if not isinstance(data, dict):
            raise RuntimeError("Paystack response is missing transaction data.")

        checks = {
            "status_success": data.get("status") == "success",
            "reference_matches": data.get("reference") == reference,
            "amount_matches": data.get("amount") == expected_amount,
            "currency_matches": (
                str(data.get("currency", "")).upper()
                == expected_currency
            ),
            "order_reference_matches": (
                isinstance(data.get("metadata"), dict)
                and str(
                    data["metadata"].get("xyfuss_order_id", "")
                ) == str(order["order_id"])
            ),
            "test_mode_matches": (
                isinstance(data.get("metadata"), dict)
                and data["metadata"].get("xyfuss_mode") == "test"
            ),
        }

        verified = all(checks.values())

        return {
            "provider": "paystack",
            "mode": "test",
            "reference": reference,
            "order_id": str(order["order_id"]),
            "verified": verified,
            "checks": checks,
            "payment_verified": False,
            "work_authorized": False,
            "revenue_recorded": False,
        }
