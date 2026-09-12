import tempfile
import threading
import unittest
from http.client import HTTPConnection
from urllib.parse import urlencode

from core.approval_service import ApprovalService


class TestApprovalEndpoint(unittest.TestCase):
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
        cls.original_approval_service = cls.registry.get(
            "approval_service"
        )

        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.approval_service = ApprovalService(
            notification_service=None,
            audit_log=None,
            file_path=(
                cls.temp_dir.name + "/approvals.json"
            ),
        )

        cls.registry.register(
            "approval_service",
            cls.approval_service,
        )

    @classmethod
    def tearDownClass(cls):
        cls.registry.register(
            "approval_service",
            cls.original_approval_service,
        )

        cls.temp_dir.cleanup()

        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _request(self, method, path, form=None):
        connection = HTTPConnection(
            self.host,
            self.port,
            timeout=10,
        )

        headers = {
            "Content-Type": (
                "application/x-www-form-urlencoded"
            ),
        }

        body = None

        if form is not None:
            body = urlencode(form)

        connection.request(
            method,
            path,
            body=body,
            headers=headers,
        )

        response = connection.getresponse()
        raw_body = response.read().decode("utf-8")
        connection.close()

        return response.status, raw_body

    def test_get_approval_page_does_not_approve(self):
        approval = self.approval_service.create_request(
            action="execute_work",
            scope="opportunity:test-opportunity",
            reason="Test approval request",
            risk="low",
            opportunity_id="test-opportunity",
        )

        status, body = self._request(
            "GET",
            "/approval?token=" + approval["token"],
        )

        self.assertEqual(status, 200)
        self.assertIn(
            "Xyfuss Human Approval",
            body,
        )
        self.assertIn(
            approval["approval_id"],
            body,
        )

        stored = self.approval_service.get(
            approval["approval_id"]
        )

        self.assertEqual(
            stored["status"],
            "awaiting_approval",
        )
        self.assertFalse(stored["approved"])

    def test_accept_approval_and_reject_reuse(self):
        approval = self.approval_service.create_request(
            action="execute_work",
            scope="opportunity:test-opportunity",
            reason="Test acceptance",
            risk="low",
            opportunity_id="test-opportunity",
        )

        status, body = self._request(
            "POST",
            "/approval/decision",
            {
                "token": approval["token"],
                "decision": "accept",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn(
            "approved",
            body.lower(),
        )

        stored = self.approval_service.get(
            approval["approval_id"]
        )

        self.assertEqual(
            stored["status"],
            "approved",
        )
        self.assertTrue(stored["approved"])

        status, body = self._request(
            "POST",
            "/approval/decision",
            {
                "token": approval["token"],
                "decision": "accept",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn(
            "already_resolved",
            body,
        )

    def test_decline_approval(self):
        approval = self.approval_service.create_request(
            action="execute_work",
            scope="opportunity:decline-test",
            reason="Test decline",
            risk="medium",
            opportunity_id="decline-test",
        )

        status, body = self._request(
            "POST",
            "/approval/decision",
            {
                "token": approval["token"],
                "decision": "decline",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn(
            "declined",
            body.lower(),
        )

        stored = self.approval_service.get(
            approval["approval_id"]
        )

        self.assertEqual(
            stored["status"],
            "declined",
        )
        self.assertFalse(stored["approved"])

    def test_invalid_token_does_not_change_approval(self):
        approval = self.approval_service.create_request(
            action="execute_work",
            scope="opportunity:invalid-test",
            reason="Invalid token test",
            risk="low",
            opportunity_id="invalid-test",
        )

        status, body = self._request(
            "POST",
            "/approval/decision",
            {
                "token": "invalid-token",
                "decision": "accept",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn(
            "invalid",
            body.lower(),
        )

        stored = self.approval_service.get(
            approval["approval_id"]
        )

        self.assertEqual(
            stored["status"],
            "awaiting_approval",
        )
        self.assertFalse(stored["approved"])


if __name__ == "__main__":
    unittest.main()
