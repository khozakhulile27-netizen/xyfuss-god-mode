import hashlib
import hmac
import unittest
from unittest.mock import patch

from core.paystack_payment_provider import PaystackPaymentProvider


class TestPaystackPaymentProvider(unittest.TestCase):

    def setUp(self):
        self.provider = PaystackPaymentProvider(
            secret_key="sk_test_unit_test_secret"
        )
        self.order = {
            "order_id": "XYFUSS-ORDER-001",
            "title": "Test Order",
            "amount": 100.00,
            "currency": "ZAR",
            "payment_requirement": "full_payment",
            "status": "created",
            "provider": "paystack",
            "payment_mode": "test",
        }

    def test_status_reports_test_mode_only(self):
        status = self.provider.status()

        self.assertEqual(status["provider"], "paystack")
        self.assertEqual(status["mode"], "test")
        self.assertTrue(status["configured"])
        self.assertFalse(status["live_mode_enabled"])

    def test_live_key_is_rejected(self):
        provider = PaystackPaymentProvider(
            secret_key="sk_live_not_for_testing"
        )

        with self.assertRaises(RuntimeError):
            provider._require_test_key()

    def test_missing_key_is_rejected(self):
        provider = PaystackPaymentProvider(secret_key="")

        with self.assertRaises(RuntimeError):
            provider._request("GET", "/transaction/verify/example")

    def test_webhook_signature_is_verified(self):
        payload = b'{"event":"charge.success"}'
        signature = hmac.new(
            self.provider.secret_key.encode(),
            payload,
            hashlib.sha512,
        ).hexdigest()

        self.assertTrue(
            self.provider.verify_webhook_signature(payload, signature)
        )
        self.assertFalse(
            self.provider.verify_webhook_signature(payload, "invalid")
        )
        self.assertFalse(
            self.provider.verify_webhook_signature(payload, "")
        )

    def test_webhook_requires_raw_bytes(self):
        with self.assertRaises(TypeError):
            self.provider.verify_webhook_signature(
                '{"event":"charge.success"}',
                "signature",
            )

    @patch.object(PaystackPaymentProvider, "_request")
    def test_checkout_initialization_does_not_authorize_work(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": True,
            "data": {
                "authorization_url": (
                    "https://checkout.paystack.com/example"
                ),
                "reference": "XYFUSS-EXPECTEDREFERENCE1234567890",
            },
        }

        with patch(
            "core.paystack_payment_provider.uuid.uuid4"
        ) as mock_uuid:
            mock_uuid.return_value.hex = "EXPECTEDREFERENCE1234567890"
            result = self.provider.initialize_transaction(
                self.order,
                "customer@example.com",
            )

        self.assertTrue(result["initialized"])
        self.assertFalse(result["payment_verified"])
        self.assertFalse(result["work_authorized"])
        self.assertEqual(self.order["status"], "created")

        payload = mock_request.call_args.args[2]
        self.assertEqual(payload["amount"], 10000)
        self.assertEqual(payload["currency"], "ZAR")
        self.assertEqual(
            payload["metadata"]["xyfuss_order_id"],
            self.order["order_id"],
        )

    @patch.object(PaystackPaymentProvider, "_request")
    def test_checkout_rejects_unexpected_checkout_host(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": True,
            "data": {
                "authorization_url": "https://example.com/checkout",
                "reference": "XYFUSS-REFERENCE",
            },
        }

        with patch(
            "core.paystack_payment_provider.uuid.uuid4"
        ) as mock_uuid:
            mock_uuid.return_value.hex = "REFERENCE1234567890"
            with self.assertRaises(RuntimeError):
                self.provider.initialize_transaction(
                    self.order,
                    "customer@example.com",
                )

    @patch.object(PaystackPaymentProvider, "_request")
    def test_matching_transaction_returns_evidence_only(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": True,
            "data": {
                "status": "success",
                "reference": "XYFUSS-REFERENCE",
                "amount": 10000,
                "currency": "ZAR",
                "metadata": {
                    "xyfuss_order_id": self.order["order_id"],
                    "xyfuss_mode": "test",
                },
            },
        }

        result = self.provider.verify_transaction(
            "XYFUSS-REFERENCE",
            self.order,
        )

        self.assertTrue(result["verified"])
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["payment_verified"])
        self.assertFalse(result["work_authorized"])
        self.assertFalse(result["revenue_recorded"])
        self.assertEqual(self.order["status"], "created")

    @patch.object(PaystackPaymentProvider, "_request")
    def test_amount_mismatch_is_not_verified(self, mock_request):
        mock_request.return_value = {
            "status": True,
            "data": {
                "status": "success",
                "reference": "XYFUSS-REFERENCE",
                "amount": 5000,
                "currency": "ZAR",
                "metadata": {
                    "xyfuss_order_id": self.order["order_id"],
                    "xyfuss_mode": "test",
                },
            },
        }

        result = self.provider.verify_transaction(
            "XYFUSS-REFERENCE",
            self.order,
        )

        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["amount_matches"])
        self.assertFalse(result["work_authorized"])

    @patch.object(PaystackPaymentProvider, "_request")
    def test_reference_currency_and_order_must_match(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": True,
            "data": {
                "status": "success",
                "reference": "DIFFERENT-REFERENCE",
                "amount": 10000,
                "currency": "USD",
                "metadata": {
                    "xyfuss_order_id": "DIFFERENT-ORDER",
                    "xyfuss_mode": "live",
                },
            },
        }

        result = self.provider.verify_transaction(
            "XYFUSS-REFERENCE",
            self.order,
        )

        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["reference_matches"])
        self.assertFalse(result["checks"]["currency_matches"])
        self.assertFalse(result["checks"]["order_reference_matches"])

    @patch.object(PaystackPaymentProvider, "_request")
    def test_unsuccessful_transaction_is_not_verified(
        self,
        mock_request,
    ):
        mock_request.return_value = {
            "status": True,
            "data": {
                "status": "failed",
                "reference": "XYFUSS-REFERENCE",
                "amount": 10000,
                "currency": "ZAR",
                "metadata": {
                    "xyfuss_order_id": self.order["order_id"],
                    "xyfuss_mode": "test",
                },
            },
        }

        result = self.provider.verify_transaction(
            "XYFUSS-REFERENCE",
            self.order,
        )

        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["status_success"])

    def test_partial_payment_order_is_rejected(self):
        order = dict(self.order)
        order["payment_requirement"] = "deposit"

        with self.assertRaises(ValueError):
            self.provider.verify_transaction(
                "XYFUSS-REFERENCE",
                order,
            )


if __name__ == "__main__":
    unittest.main()
