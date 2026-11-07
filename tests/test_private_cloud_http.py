import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from core.private_cloud import XyfussPrivateCloud
from core.private_cloud_http import create_private_cloud_http_server
from core.private_cloud_node import PrivateCloudNodeManager


class TestPrivateCloudHTTP(unittest.TestCase):
    TOKEN = "test-token-that-is-long-enough-for-unit-tests-123456"

    def setUp(self):
        self.cloud = XyfussPrivateCloud(root_path=".")
        self.nodes = PrivateCloudNodeManager(self.cloud.inspect_host)
        self.nodes.register_local_node(name="test-phone")
        self.server = create_private_cloud_http_server(
            self.cloud, self.nodes, port=0, api_token=self.TOKEN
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

    def _get(self, path, token=None):
        headers = {}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(self.base_url + path, headers=headers)
        return urlopen(request, timeout=3)

    def test_health_endpoint_returns_local_health(self):
        with self._get("/health", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertIn(payload["overall"], {"healthy", "warning"})
        self.assertEqual(payload["mode"], "local_only")

    def test_status_endpoint_is_authenticated_and_reports_phone_node(self):
        with self._get("/status", self.TOKEN) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["api_scope"], "authenticated_read_only_loopback")
        self.assertEqual(payload["nodes"]["registered_nodes"], 1)
        self.assertEqual(payload["nodes"]["nodes"][0]["name"], "test-phone")
        self.assertEqual(payload["nodes"]["workload_execution"], "disabled")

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

    def test_post_job_or_command_is_not_available(self):
        request = Request(
            self.base_url + "/jobs",
            data=b"{}",
            headers={"Authorization": f"Bearer {self.TOKEN}"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=3)
        self.assertEqual(caught.exception.code, 405)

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
