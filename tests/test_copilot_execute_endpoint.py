import json
import tempfile
import unittest
from unittest.mock import patch
from http.client import HTTPConnection


class TestCopilotExecuteEndpoint(unittest.TestCase):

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

        import threading

        cls.thread = threading.Thread(
            target=cls.server.serve_forever,
            daemon=True,
        )
        cls.thread.start()

        cls.host, cls.port = cls.server.server_address
        cls.kernel = WEB_KERNEL
        cls.authentication = cls.kernel.get_service("authentication")

        cls.original_auth_file = cls.authentication.file_path
        cls.original_data = dict(cls.authentication.data)
        cls.original_failed_attempts = cls.authentication.failed_attempts

        cls.audit_log = cls.kernel.audit_log
        cls.original_audit_file = cls.audit_log.file_path
        cls.original_audit_logs = cls.audit_log.logs
        cls.original_audit_load_error = cls.audit_log.load_error

        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.audit_log.file_path = cls.temp_dir.name + "/audit_log.json"
        cls.audit_log.logs = []
        cls.audit_log.load_error = None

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
            "endpoint-test-user",
            "endpoint-test-password-123",
        )

    @classmethod
    def tearDownClass(cls):
        cls.authentication.logout()

        cls.authentication.file_path = cls.original_auth_file
        cls.authentication.data = cls.original_data
        cls.authentication.failed_attempts = cls.original_failed_attempts

        cls.audit_log.file_path = cls.original_audit_file
        cls.audit_log.logs = cls.original_audit_logs
        cls.audit_log.load_error = cls.original_audit_load_error

        cls.temp_dir.cleanup()

        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        from backend.web_server import _RATE_LIMIT_EVENTS
        _RATE_LIMIT_EVENTS.clear()

    def _request(self, method, path, payload=None, headers=None):
        connection = HTTPConnection(
            self.host,
            self.port,
            timeout=10,
        )

        request_headers = {
            "Content-Type": "application/json",
        }

        if headers:
            request_headers.update(headers)

        body = None

        if payload is not None:
            body = json.dumps(payload)

        connection.request(
            method,
            path,
            body=body,
            headers=request_headers,
        )

        response = connection.getresponse()

        raw_body = response.read().decode("utf-8")

        connection.close()

        return response.status, json.loads(raw_body)

    def test_auth_logout_requires_the_active_owner_session(self):
        self.authentication.logout()
        self.assertTrue(
            self.authentication.login(
                "endpoint-test-user",
                "endpoint-test-password-123",
            )
        )
        session_id = self.authentication.session_id

        status, _ = self._request("POST", "/auth/logout")
        self.assertEqual(status, 401)
        self.assertTrue(self.authentication.authenticate_session(session_id))

        status, body = self._request(
            "POST",
            "/auth/logout",
            headers={"X-Xyfuss-Session": session_id},
        )
        self.assertEqual(status, 200)
        self.assertFalse(self.authentication.authenticate_session(session_id))
        self.assertFalse(body["authenticated"])

    def test_owner_repository_inspection_rejects_unauthenticated_request(self):
        analyzer = self.kernel.get_service("remote_repository_analyzer")
        with patch.object(analyzer, "analyze") as mocked_analyze:
            status, body = self._request(
                "POST",
                "/api/owner/repository/understand",
                {
                    "repository": "khozakhulile27-netizen/xyfuss-god-mode",
                    "branch": "main",
                    "owner_authenticated": True,
                    "username": "forged-owner",
                },
            )
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "Authentication required")
        mocked_analyze.assert_not_called()

    def test_owner_repository_inspection_is_read_only_and_session_gated(self):
        self.assertTrue(self.authentication.login(
            "endpoint-test-user", "endpoint-test-password-123"
        ))
        session_id = self.authentication.session_id
        analyzer = self.kernel.get_service("remote_repository_analyzer")
        report = {
            "repository": "example/project",
            "branch": "main",
            "commit_sha": "remote-commit",
            "analysis": {
                "project": {"name": "Example"},
                "scan": {"files": 1},
                "architecture": {"core": ["kernel.py"]},
                "dependencies": {},
                "entry_points": ["app.py"],
                "investigation_priorities": ["Review entry point"],
            },
            "coverage": {
                "downloaded_files": 1,
                "downloaded_bytes": 128,
                "skipped_files": [],
                "read_failures": [],
            },
            "read_only": True,
            "code_executed": False,
            "snapshot_lifecycle": "closed",
        }
        with patch.object(analyzer, "analyze", return_value=report) as mocked:
            status, body = self._request(
                "POST",
                "/api/owner/repository/understand",
                {"repository": "example/project", "branch": "main"},
                headers={"X-Xyfuss-Session": session_id},
            )
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "analysis_completed")
        self.assertTrue(body["read_only"])
        self.assertFalse(body["code_executed"])
        self.assertEqual(body["commit_sha"], "remote-commit")
        self.assertEqual(
            body["local_repository_commit"],
            self.kernel.get_service("change_proposal_manager").current_commit_reader(),
        )
        mocked.assert_called_once_with("example/project", branch="main")
        self.authentication.logout()

    def test_owner_change_proposal_prepare_rejects_unauthenticated_request(self):
        status, body = self._request(
            "POST",
            "/api/owner/change-proposals/prepare",
            {
                "base_commit": "forged",
                "reason": "Test",
                "changes": [],
                "owner_authenticated": True,
                "username": "forged-owner",
            },
        )
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "Authentication required")

    def test_owner_change_proposal_requires_the_current_local_commit(self):
        self.assertTrue(self.authentication.login(
            "endpoint-test-user", "endpoint-test-password-123"
        ))
        session_id = self.authentication.session_id
        status, body = self._request(
            "POST",
            "/api/owner/change-proposals/prepare",
            {
                "base_commit": "not-the-current-commit",
                "reason": "Test stale base rejection",
                "changes": [],
            },
            headers={"X-Xyfuss-Session": session_id},
        )
        self.assertEqual(status, 409)
        self.assertIn("base commit", body["error"])
        self.authentication.logout()

    def test_public_assistant_chat_uses_client_mode_without_owner_login(self):
        gateway = self.kernel.get_service("conversation_gateway")
        expected = {
            "status": "ok",
            "response": "Public client assistance is available.",
            "conversation_id": "public-test-conversation",
        }
        handler_class = self.server.RequestHandlerClass
        with patch.object(handler_class, "_check_rate_limit", return_value=(True, None)):
            with patch.object(gateway, "respond", return_value=expected) as mocked:
                status, body = self._request(
                    "POST",
                    "/api/assistant/chat",
                    {"message": "Can you help me understand XYFUSS?"},
                )
        self.assertEqual(status, 200)
        self.assertEqual(body, expected)
        mocked.assert_called_once_with(
            "Can you help me understand XYFUSS?",
            conversation_id=None,
        )

    def test_private_dashboard_and_capabilities_require_owner_session(self):
        status, body = self._request("GET", "/api/dashboard")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "Authentication required")

        status, body = self._request("GET", "/capabilities")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "Authentication required")

    def test_copilot_execute_requires_authentication(self):
        status, body = self._request(
            "POST",
            "/copilot/execute",
            {
                "capability": "project_management",
                "action": "status",
            },
        )

        self.assertEqual(status, 401)

        self.assertEqual(
            body["error"],
            "Authentication required",
        )

    def test_copilot_status_requires_authenticated_owner_session(self):
        self.authentication.logout()
        status, body = self._request("GET", "/copilot/status")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "Authentication required")

        self.assertTrue(self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        ))
        session_id = self.authentication.session_id
        status, body = self._request(
            "GET",
            "/copilot/status",
            headers={"X-Xyfuss-Session": session_id},
        )
        self.assertEqual(status, 200)
        self.assertTrue(any(
            event.get("event") == "authorization_allowed"
            for event in self.audit_log.logs
        ))
        self.authentication.logout()

    def test_copilot_execute_work_discovery(self):
        authenticated = self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        )

        self.assertTrue(authenticated)

        session_id = self.authentication.session_id
        coordinator = self.kernel.get_service(
            "work_opportunity_discovery_coordinator"
        )

        expected = {
            "status": "completed",
            "query": "python data cleaning paid work",
            "provider": "searxng",
            "searched": 3,
            "accepted": 2,
            "investigations": 2,
            "failures": 0,
        }

        with patch.object(
            coordinator,
            "discover",
            return_value=expected,
        ) as mocked_discover:
            status, body = self._request(
                "POST",
                "/copilot/execute",
                {
                    "capability": "work_discovery",
                    "action": "discover",
                    "query": "python data cleaning paid work",
                    "provider": "searxng",
                },
                headers={
                    "X-Xyfuss-Session": session_id,
                },
            )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["operation"], "copilot_execute")
        self.assertEqual(body["result"]["status"], "COMPLETED")
        self.assertEqual(
            body["result"]["capability_name"],
            "work_discovery",
        )
        self.assertEqual(
            body["result"]["service"],
            "work_opportunity_discovery_coordinator",
        )
        self.assertEqual(body["result"]["query"], "python data cleaning paid work")
        self.assertEqual(body["result"]["result"], expected)

        mocked_discover.assert_called_once_with(
            "python data cleaning paid work",
            provider="searxng",
        )

        self.authentication.logout()

    def test_copilot_execute_work_discovery_reports_failed_status(self):
        authenticated = self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        )
        self.assertTrue(authenticated)

        session_id = self.authentication.session_id
        coordinator = self.kernel.get_service(
            "work_opportunity_discovery_coordinator"
        )
        expected = {
            "status": "failed",
            "query": "python data cleaning paid work",
            "accepted": 0,
            "failures": 1,
        }

        with patch.object(
            coordinator,
            "discover",
            return_value=expected,
        ):
            status, body = self._request(
                "POST",
                "/copilot/execute",
                {
                    "capability": "work_discovery",
                    "action": "discover",
                    "query": "python data cleaning paid work",
                },
                headers={
                    "X-Xyfuss-Session": session_id,
                },
            )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["result"]["status"], "FAILED")
        self.assertEqual(body["result"]["result"], expected)

        self.authentication.logout()


    def test_copilot_execute_coding_work_plan_is_non_mutating(self):
        authenticated = self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        )
        self.assertTrue(authenticated)

        session_id = self.authentication.session_id
        executor = self.kernel.get_service("coding_work_executor")
        expected = {
            "status": "APPROVAL_REQUIRED",
            "execution": False,
            "problem_solver": {"status": "SUCCESS"},
        }

        with patch.object(
            executor,
            "run",
            return_value=expected,
        ) as mocked_run:
            status, body = self._request(
                "POST",
                "/copilot/execute",
                {
                    "capability": "coding_work",
                    "action": "plan",
                    "problem": "Find why the example test fails.",
                    "project_path": "data/runtime_workspace/example",
                    "approval": {"approved": True},
                },
                headers={
                    "X-Xyfuss-Session": session_id,
                },
            )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["result"]["status"], "APPROVAL_REQUIRED")
        self.assertEqual(body["result"]["capability_name"], "coding_work")
        self.assertFalse(body["result"]["execution_allowed"])
        self.assertEqual(body["result"]["result"], expected)
        mocked_run.assert_called_once_with(
            problem="Find why the example test fails.",
            project_path="data/runtime_workspace/example",
        )

        self.authentication.logout()

    def test_copilot_execute_coding_work_reports_blocked_executor_status(self):
        authenticated = self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        )
        self.assertTrue(authenticated)

        session_id = self.authentication.session_id
        executor = self.kernel.get_service("coding_work_executor")
        expected = {
            "status": "BLOCKED",
            "execution": False,
            "reason": "No verified repair plan.",
        }

        with patch.object(
            executor,
            "run",
            return_value=expected,
        ):
            status, body = self._request(
                "POST",
                "/copilot/execute",
                {
                    "capability": "coding_work",
                    "action": "plan",
                    "problem": "Investigate a failing test.",
                    "project_path": "data/runtime_workspace/example",
                },
                headers={
                    "X-Xyfuss-Session": session_id,
                },
            )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["result"]["status"], "BLOCKED")
        self.assertFalse(body["result"]["execution_allowed"])
        self.assertEqual(body["result"]["result"], expected)

        self.authentication.logout()

    def test_copilot_checkout_creation_does_not_claim_payment_received(self):
        authenticated = self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        )
        self.assertTrue(authenticated)

        session_id = self.authentication.session_id
        gateway = self.kernel.get_service("payment_gateway")
        pending_order = {
            "order_id": "XYFUSS-TEST123",
            "title": "Test service",
            "amount": 100.0,
            "currency": "ZAR",
            "status": "pending",
        }

        with patch.object(
            gateway,
            "create_checkout_session",
            return_value=pending_order,
        ) as mocked_checkout:
            status, body = self._request(
                "POST",
                "/copilot/execute",
                {
                    "capability": "payment_management",
                    "action": "create_checkout",
                    "order": {
                        "order_id": "XYFUSS-TEST123",
                        "title": "Test service",
                        "amount": 100.0,
                        "currency": "ZAR",
                        "payment_requirement": "full_payment",
                    },
                    "success_url": "https://example.com/success",
                    "cancel_url": "https://example.com/cancel",
                },
                headers={
                    "X-Xyfuss-Session": session_id,
                },
            )

        self.assertEqual(status, 200)
        self.assertEqual(body["result"]["status"], "SUCCESS")
        self.assertEqual(
            body["result"]["operation_status"],
            "CHECKOUT_CREATED",
        )
        self.assertEqual(
            body["result"]["result"]["status"],
            "pending",
        )
        self.assertIn(
            "Payment remains unconfirmed",
            body["result"]["message"],
        )
        mocked_checkout.assert_called_once()

        self.authentication.logout()

    def test_copilot_execute_runtime_controller(self):
        authenticated = self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        )

        self.assertTrue(authenticated)

        session_id = self.authentication.session_id
        runtime = self.kernel.get_service(
            "runtime_controller"
        )

        expected = {
            "status": "completed",
            "query": "python data cleaning paid work",
            "discovery": {
                "status": "completed",
            },
            "approval_requests": [],
            "approved_work": {
                "missions": [],
            },
            "mission_progress": [],
            "safety": {
                "status": "passed",
            },
        }

        with patch.object(
            runtime,
            "run_cycle",
            return_value=expected,
        ) as mocked_run_cycle:
            status, body = self._request(
                "POST",
                "/copilot/execute",
                {
                    "capability": "runtime_controller",
                    "action": "run_cycle",
                    "query": "python data cleaning paid work",
                },
                headers={
                    "X-Xyfuss-Session": session_id,
                },
            )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(
            body["operation"],
            "copilot_execute",
        )
        self.assertEqual(
            body["result"]["status"],
            "SUCCESS",
        )
        self.assertEqual(
            body["result"]["capability_name"],
            "runtime_controller",
        )
        self.assertEqual(
            body["result"]["service"],
            "runtime_controller",
        )
        self.assertEqual(
            body["result"]["query"],
            "python data cleaning paid work",
        )
        self.assertEqual(
            body["result"]["result"],
            expected,
        )

        mocked_run_cycle.assert_called_once_with(
            query="python data cleaning paid work",
        )

        self.authentication.logout()

    def test_copilot_execute_endpoint(self):
        authenticated = self.authentication.login(
            "endpoint-test-user",
            "endpoint-test-password-123",
        )

        self.assertTrue(authenticated)

        session_id = self.authentication.session_id

        self.assertIsInstance(session_id, str)
        self.assertTrue(session_id)

        status, body = self._request(
            "POST",
            "/copilot/execute",
            {
                "capability": "project_management",
                "action": "status",
            },
            headers={
                "X-Xyfuss-Session": session_id,
            },
        )

        self.assertEqual(status, 200)

        self.assertEqual(
            body["status"],
            "ok",
        )

        self.assertEqual(
            body["operation"],
            "copilot_execute",
        )

        self.assertEqual(
            body["result"]["status"],
            "SUCCESS",
        )

        self.assertEqual(
            body["result"]["capability_name"],
            "project_management",
        )

        self.authentication.logout()


if __name__ == "__main__":
    unittest.main()
