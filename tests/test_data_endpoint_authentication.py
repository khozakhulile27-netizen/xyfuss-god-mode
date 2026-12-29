import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection


class TestDataEndpointAuthentication(unittest.TestCase):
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
        cls.authentication.session_expires_at = None
        cls.authentication.username = None
        cls.authentication._sessions.clear()

        cls.authentication.setup(
            "data-endpoint-test-user",
            "data-endpoint-test-password-123",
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

    def test_data_endpoints_require_authentication(self):
        requests = [
            (
                "/data/job",
                {
                    "filename": "input.csv",
                    "content": "name,value\nAlice,1\n",
                },
            ),
            (
                "/data/profile",
                {
                    "filename": "input.csv",
                    "content": "name,value\nAlice,1\n",
                },
            ),
            (
                "/data/clean",
                {
                    "filename": "input.csv",
                    "content": "name,value\nAlice,1\n",
                },
            ),
            (
                "/data/validate",
                {
                    "filename": "input.csv",
                },
            ),
        ]

        for path, payload in requests:
            with self.subTest(path=path):
                status, body = self._request(
                    "POST",
                    path,
                    payload,
                )

                self.assertEqual(status, 401)
                self.assertEqual(
                    body["error"],
                    "Authentication required",
                )

    def test_http_logout_revokes_only_the_presented_session(self):
        first = self.authentication.login_session(
            "data-endpoint-test-user",
            "data-endpoint-test-password-123",
        )
        second = self.authentication.login_session(
            "data-endpoint-test-user",
            "data-endpoint-test-password-123",
        )
        self.assertTrue(self.authentication.authenticate_session(first))
        self.assertTrue(self.authentication.authenticate_session(second))

        status, body = self._request(
            "POST",
            "/auth/logout",
            {},
            headers={"X-Xyfuss-Session": first},
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["authenticated"], False)
        self.assertFalse(self.authentication.authenticate_session(first))
        self.assertTrue(self.authentication.authenticate_session(second))

    def test_authenticated_data_profile_is_allowed(self):
        authenticated = self.authentication.login(
            "data-endpoint-test-user",
            "data-endpoint-test-password-123",
        )
        self.assertTrue(authenticated)

        session_id = self.authentication.session_id
        self.assertIsInstance(session_id, str)
        self.assertTrue(session_id)

        status, body = self._request(
            "POST",
            "/data/profile",
            {
                "filename": "authenticated-profile.csv",
                "content": "name,value\nAlice,1\nBob,2\n",
            },
            headers={
                "X-Xyfuss-Session": session_id,
            },
        )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["operation"], "data_profile")

        self.authentication.logout()


if __name__ == "__main__":
    unittest.main()
