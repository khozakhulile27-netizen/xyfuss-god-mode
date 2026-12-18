import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import Mock


class TestPaystackTestCheckoutEndpoint(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from backend.web_server import (
            ThreadingHTTPServer,
            XyfussOnlineHandler,
            WEB_KERNEL,
        )

        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            XyfussOnlineHandler,
        )
        cls.thread = threading.Thread(
            target=cls.server.serve_forever,
            daemon=True,
        )
        cls.thread.start()
        cls.host, cls.port = cls.server.server_address

        cls.kernel = WEB_KERNEL
        cls.registry = cls.kernel.registry
        cls.original_services = {
            name: cls.registry.get(name)
            for name in (
                "payment_gateway",
                "paystack_payment_provider",
                "order_store",
            )
        }

        cls.authentication = cls.kernel.get_service("authentication")
        cls.original_auth_file = cls.authentication.file_path
        cls.original_auth_data = dict(cls.authentication.data)
        cls.original_failed_attempts = cls.authentication.failed_attempts
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.authentication.file_path = (
            cls.temp_dir.name + "/authentication.json"
        )
        cls.authentication.data = {
            "version": 1,
            "username": None,
            "salt": None,
            "password_hash": None,
            "created": None,
            "updated": None,
            "failed_attempts": 0,
        }
        cls.authentication.failed_attempts = 0
        cls.authentication.authenticated = False
        cls.authentication.session_id = None
        cls.authentication.username = None
        cls.authentication.setup(
            "paystack-endpoint-user",
            "paystack-endpoint-password-123",
        )

        cls.payment_gateway = Mock()
        cls.payment_gateway.create_order.return_value = {
            "order_id": "XYFUSS-TEST-CHECKOUT-001",
            "title": "Test digital product",
            "amount": 100.0,
            "currency": "ZAR",
            "payment_requirement": "full_payment",
            "provider": "paystack",
            "payment_mode": "test",
        }
        cls.provider = Mock()
        cls.provider.status.return_value = {
            "provider": "paystack",
            "mode": "test",
            "configured": True,
            "live_mode_enabled": False,
        }
        cls.provider.initialize_transaction.return_value = {
            "provider": "paystack",
            "mode": "test",
            "order_id": "XYFUSS-TEST-CHECKOUT-001",
            "reference": "XYFUSS-TEST-REFERENCE",
            "authorization_url": "https://checkout.paystack.com/test-reference",
            "initialized": True,
            "payment_verified": False,
            "work_authorized": False,
        }
        cls.order_store = Mock()

        cls.registry.register("payment_gateway", cls.payment_gateway)
        cls.registry.register("paystack_payment_provider", cls.provider)
        cls.registry.register("order_store", cls.order_store)

    @classmethod
    def tearDownClass(cls):
        for name, service in cls.original_services.items():
            cls.registry.register(name, service)

        cls.authentication.logout()
        cls.authentication.file_path = cls.original_auth_file
        cls.authentication.data = cls.original_auth_data
        cls.authentication.failed_attempts = cls.original_failed_attempts

        cls.temp_dir.cleanup()
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        self.payment_gateway.create_order.reset_mock()
        self.provider.status.reset_mock()
        self.provider.initialize_transaction.reset_mock()
        self.order_store.update.reset_mock()
        self.provider.status.return_value = {
            "provider": "paystack",
            "mode": "test",
            "configured": True,
            "live_mode_enabled": False,
        }

    def tearDown(self):
        self.authentication.logout()

    def _request(self, payload=None, session_id=None):
        connection = HTTPConnection(self.host, self.port, timeout=10)
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"}
        if body is not None:
            headers["Content-Length"] = str(len(body))
        if session_id:
            headers["X-Xyfuss-Session"] = session_id

        connection.request(
            "POST",
            "/paystack/test-checkout",
            body=body,
            headers=headers,
        )
        response = connection.getresponse()
        raw_body = response.read().decode("utf-8")
        connection.close()
        return response.status, json.loads(raw_body)

    def _login(self):
        self.assertTrue(self.authentication.login(
            "paystack-endpoint-user",
            "paystack-endpoint-password-123",
        ))
        return self.authentication.session_id

    def test_checkout_requires_operator_authentication(self):
        status, body = self._request({
            "title": "Test product",
            "amount": 100,
            "email": "customer@example.com",
        })
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "Authentication required")
        self.payment_gateway.create_order.assert_not_called()

    def test_checkout_rejects_invalid_amount(self):
        session_id = self._login()
        status, body = self._request({
            "title": "Test product",
            "amount": 0,
            "email": "customer@example.com",
        }, session_id)
        self.assertEqual(status, 400)
        self.assertIn("positive finite", body["error"])
        self.payment_gateway.create_order.assert_not_called()

    def test_checkout_refuses_when_test_credentials_are_not_configured(self):
        session_id = self._login()
        self.provider.status.return_value = {
            "provider": "paystack",
            "mode": "test",
            "configured": False,
            "live_mode_enabled": False,
        }
        status, body = self._request({
            "title": "Test product",
            "amount": 100,
            "email": "customer@example.com",
        }, session_id)
        self.assertEqual(status, 503)
        self.assertEqual(body["mode"], "test")
        self.payment_gateway.create_order.assert_not_called()

    def test_checkout_refuses_live_mode_even_if_provider_is_configured(self):
        session_id = self._login()
        self.provider.status.return_value = {
            "provider": "paystack",
            "mode": "live",
            "configured": True,
            "live_mode_enabled": True,
        }
        status, body = self._request({
            "title": "Test product",
            "amount": 100,
            "email": "customer@example.com",
        }, session_id)
        self.assertEqual(status, 503)
        self.assertEqual(body["mode"], "test")
        self.assertFalse(body["live_mode_enabled"])
        self.payment_gateway.create_order.assert_not_called()

    def test_checkout_creates_only_a_test_order_and_returns_checkout_url(self):
        session_id = self._login()
        status, body = self._request({
            "title": "Test digital product",
            "amount": 100,
            "email": "customer@example.com",
        }, session_id)

        self.assertEqual(status, 201)
        self.assertEqual(body["operation"], "paystack_test_checkout")
        self.assertEqual(body["mode"], "test")
        self.assertEqual(body["order_id"], "XYFUSS-TEST-CHECKOUT-001")
        self.assertEqual(
            body["authorization_url"],
            "https://checkout.paystack.com/test-reference",
        )
        self.assertFalse(body["payment_verified"])
        self.assertFalse(body["work_authorized"])
        self.payment_gateway.create_order.assert_called_once_with(
            title="Test digital product",
            amount=100.0,
            metadata={"checkout_channel": "authenticated_test_endpoint"},
            provider="paystack",
        )
        self.provider.initialize_transaction.assert_called_once()
        self.order_store.update.assert_called_once_with(
            "XYFUSS-TEST-CHECKOUT-001",
            {
                "status": "pending",
                "checkout_reference": "XYFUSS-TEST-REFERENCE",
            },
        )


if __name__ == "__main__":
    unittest.main()
