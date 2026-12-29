import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from core.private_cloud import XyfussPrivateCloud
from core.private_cloud_http import create_private_cloud_http_server
from core.private_cloud_node import PrivateCloudNodeManager


class FakeServiceRegistry:
    def list(self):
        return [
            {
                "name": "data_quality",
                "category": "data",
                "description": "Clean and validate data",
                "capability": "data_quality",
                "executor": "data_job_orchestrator",
                "risk_level": "low",
                "autonomy": "approval_required",
                "status": "available",
            }
        ]


class FakeApprovalService:
    approvals = [{"status": "awaiting_approval"}]


class FakeExecutionCoordinator:
    last_execution = {
        "status": "completed",
        "opportunity_id": "opp-1",
        "service": "data_quality",
        "executor": "data_job_orchestrator",
        "inputs": {"private": "must_not_be_returned"},
        "result": {"private": "must_not_be_returned"},
    }


class FakeDiscovery:
    search_providers = {"himalayas": object(), "arbeitnow": object()}

    def __init__(self):
        self.calls = []

    def discover(self, query, **kwargs):
        self.calls.append((query, kwargs))
        return {
            "status": "completed",
            "provider": kwargs.get("provider", "default"),
            "searched_count": 4,
            "accepted_count": 2,
            "rejected_count": 2,
            "investigated_count": 2,
            "failure_count": 0,
            "failures": [],
        }


class FakeKaggleAdapter:
    def __init__(self):
        self.status_calls = []
        self.output_calls = []

    def kernel_status(self, kernel_ref):
        self.status_calls.append(kernel_ref)
        return {"success": True, "output": "KernelWorkerStatus.COMPLETE"}

    def credential_status(self):
        return {"configured": True, "secret_value_exposed": False}

    def kernel_output(self, kernel_ref, output_dir):
        self.output_calls.append((kernel_ref, str(output_dir)))
        return {
            "kernel": kernel_ref,
            "directory": str(output_dir),
            "files": ["metrics.json", "submission.csv"],
        }


class FakeGlobalGrid:
    def status(self):
        return {
            "component": "xyfuss_global_grid_control_plane",
            "dispatch_enabled": False,
            "nodes": {"online": 1},
            "tasks": {"awaiting_approval": 2},
            "execution": "not_performed_by_control_plane",
            "audit_outbox_pending": 0,
        }

class FakeKernel:
    def __init__(self):
        self.work_service_registry = FakeServiceRegistry()
        self.approval_service = FakeApprovalService()
        self.work_execution_coordinator = FakeExecutionCoordinator()
        self.work_lifecycle_coordinator = object()
        self.work_opportunity_discovery_coordinator = FakeDiscovery()
        self.kaggle_adapter = FakeKaggleAdapter()
        self.global_grid = FakeGlobalGrid()


class TestPrivateCloudHTTP(unittest.TestCase):
    TOKEN = "test-token-that-is-long-enough-for-unit-tests-123456"

    def setUp(self):
        self.cloud = XyfussPrivateCloud(root_path=".")
        self.nodes = PrivateCloudNodeManager(self.cloud.inspect_host)
        self.nodes.register_local_node(name="test-phone")
        self.kernel = FakeKernel()
        self.server = create_private_cloud_http_server(
            self.cloud, self.nodes, port=0, api_token=self.TOKEN,
            kernel=self.kernel,
        )
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True
        )
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def _request(self, path, token=None, data=None, method=None):
        headers = {}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(
            self.base_url + path,
            data=data,
            headers=headers,
            method=method,
        )
        return urlopen(request, timeout=3)

    def _get(self, path, token=None):
        return self._request(path, token=token)

    def test_health_endpoint_returns_local_health(self):
        with self._get("/health", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertIn(payload["overall"], {"healthy", "warning"})
        self.assertEqual(payload["mode"], "local_only")

    def test_status_endpoint_is_authenticated_and_reports_phone_node(self):
        with self._get("/status", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(
            payload["api_scope"], "authenticated_kernel_connected_loopback"
        )
        self.assertEqual(payload["nodes"]["registered_nodes"], 1)
        self.assertEqual(payload["nodes"]["nodes"][0]["name"], "test-phone")
        self.assertEqual(payload["work"]["execution_mode"], "local_approval_gated")

    def test_global_grid_status_endpoint_is_authenticated_and_read_only(self):
        with self._get("/grid/status", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["status"], "connected")
        self.assertFalse(payload["grid"]["dispatch_enabled"])
        self.assertEqual(payload["grid"]["tasks"]["awaiting_approval"], 2)
        self.assertIn("does not dispatch", payload["note"])
    def test_work_status_is_connected_and_does_not_leak_execution_inputs(self):
        with self._get("/work/status", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["kernel"], "connected")
        self.assertEqual(payload["discovery"], "connected")
        self.assertEqual(payload["execution_engine"], "connected")
        self.assertEqual(payload["remote_execution"], "disabled_sandbox_required")
        self.assertEqual(payload["pending_approvals"], 1)
        self.assertNotIn("private", json.dumps(payload))

    def test_work_services_returns_only_public_service_fields(self):
        with self._get("/work/services", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["services"][0]["name"], "data_quality")
        self.assertNotIn("metadata", payload["services"][0])

    def test_authenticated_discovery_calls_existing_kernel_coordinator(self):
        body = json.dumps({"query": "remote Python data cleaning", "provider": "himalayas"}).encode()
        with self._request(
            "/work/discover", token=self.TOKEN, data=body, method="POST"
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["accepted_count"], 2)
        self.assertEqual(
            self.kernel.work_opportunity_discovery_coordinator.calls,
            [("remote Python data cleaning", {"provider": "himalayas"})],
        )

    def test_discovery_rejects_unknown_provider(self):
        body = json.dumps({"query": "Python", "provider": "not-registered"}).encode()
        with self.assertRaises(HTTPError) as caught:
            self._request("/work/discover", self.TOKEN, body, "POST")
        self.assertEqual(caught.exception.code, 400)

    def test_discovery_rejects_invalid_or_oversized_query(self):
        for payload in ({"query": ""}, {"query": "x" * 161}, {"query": 12}):
            body = json.dumps(payload).encode()
            with self.subTest(payload=payload):
                with self.assertRaises(HTTPError) as caught:
                    self._request("/work/discover", self.TOKEN, body, "POST")
                self.assertEqual(caught.exception.code, 400)

    def test_discovery_is_rate_limited_to_five_requests_per_minute(self):
        body = json.dumps({"query": "Python data cleaning"}).encode()
        for _ in range(5):
            with self._request(
                "/work/discover", token=self.TOKEN, data=body, method="POST"
            ) as response:
                self.assertEqual(response.status, 200)
        with self.assertRaises(HTTPError) as caught:
            self._request("/work/discover", self.TOKEN, body, "POST")
        self.assertEqual(caught.exception.code, 429)
        self.assertEqual(
            len(self.kernel.work_opportunity_discovery_coordinator.calls), 5
        )

    def test_discovery_rejects_oversized_request_body(self):
        body = b"x" * 4097
        with self.assertRaises(HTTPError) as caught:
            self._request("/work/discover", self.TOKEN, body, "POST")
        self.assertEqual(caught.exception.code, 413)

    def test_kaggle_status_is_authenticated_and_redacts_credentials(self):
        with self._get("/kaggle/status", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["status"], "connected")
        self.assertEqual(payload["result"], "KernelWorkerStatus.COMPLETE")
        self.assertTrue(payload["credentials"]["configured"])
        self.assertFalse(payload["credentials"]["secret_value_exposed"])
        self.assertEqual(
            self.kernel.kaggle_adapter.status_calls,
            ["sidneykhulilekhoza/notebookf202ae9649"],
        )
        self.assertNotIn("token", json.dumps(payload).lower())

    def test_kaggle_output_download_uses_fixed_local_destination(self):
        body = json.dumps({}).encode()
        with self._request(
            "/kaggle/output", token=self.TOKEN, data=body, method="POST"
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["status"], "downloaded")
        self.assertEqual(payload["files"], ["metrics.json", "submission.csv"])
        call = self.kernel.kaggle_adapter.output_calls[0]
        self.assertEqual(call[0], "sidneykhulilekhoza/notebookf202ae9649")
        self.assertTrue(call[1].endswith("sidneykhulilekhoza__notebookf202ae9649"))

    def test_kaggle_endpoints_require_authentication(self):
        for path, method, body in (
            ("/kaggle/status", None, None),
            ("/kaggle/output", "POST", b"{}"),
        ):
            with self.subTest(path=path):
                with self.assertRaises(HTTPError) as caught:
                    self._request(path, token=None, data=body, method=method)
                self.assertEqual(caught.exception.code, 401)

    def test_remote_execution_is_explicitly_blocked(self):
        with self.assertRaises(HTTPError) as caught:
            self._request("/work/execute", self.TOKEN, b"{}", "POST")
        self.assertEqual(caught.exception.code, 423)
        payload = json.loads(caught.exception.read().decode("utf-8"))
        self.assertEqual(payload["status"], "blocked")

    def test_missing_or_wrong_token_is_rejected(self):
        for token in (None, "wrong-token"):
            with self.subTest(token=token):
                with self.assertRaises(HTTPError) as caught:
                    self._get("/status", token)
                self.assertEqual(caught.exception.code, 401)

    def test_unknown_path_returns_404_after_authentication(self):
        with self.assertRaises(HTTPError) as caught:
            self._get("/commands", self.TOKEN)
        self.assertEqual(caught.exception.code, 404)

    def test_post_to_unknown_path_is_not_available(self):
        with self.assertRaises(HTTPError) as caught:
            self._request("/jobs", self.TOKEN, b"{}", "POST")
        self.assertEqual(caught.exception.code, 404)

    def test_rejects_non_loopback_bind_addresses(self):
        for host in ("0.0.0.0", "192.0.2.10", "example.com"):
            with self.subTest(host=host):
                with self.assertRaises(ValueError):
                    create_private_cloud_http_server(
                        self.cloud, self.nodes, host=host, port=8765,
                        api_token=self.TOKEN,
                    )

    def test_rejects_missing_or_short_token(self):
        for token in (None, "", "too-short"):
            with self.subTest(token=token):
                with self.assertRaises(ValueError):
                    create_private_cloud_http_server(
                        self.cloud, self.nodes, port=0, api_token=token
                    )

    def test_rejects_invalid_ports(self):
        for port in (-1, 65536, True):
            with self.subTest(port=port):
                with self.assertRaises(ValueError):
                    create_private_cloud_http_server(
                        self.cloud, self.nodes, port=port,
                        api_token=self.TOKEN,
                    )


if __name__ == "__main__":
    unittest.main()
