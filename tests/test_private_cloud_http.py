import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from core.private_cloud import XyfussPrivateCloud
from core.private_cloud_http import create_private_cloud_http_server
from core.private_cloud_node import PrivateCloudNodeManager


class TestPrivateCloudHTTP(unittest.TestCase):
    def setUp(self):
        self.cloud = XyfussPrivateCloud(root_path=".")
        self.nodes = PrivateCloudNodeManager(self.cloud.inspect_host)
        self.nodes.register_local_node(name="test-phone")
        self.server = create_private_cloud_http_server(
            self.cloud, self.nodes, port=0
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

    def test_health_endpoint_returns_local_health(self):
        with urlopen(self.base_url + "/health", timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertIn(payload["overall"], {"healthy", "warning"})
        self.assertEqual(payload["mode"], "local_only")

    def test_status_endpoint_is_read_only_and_reports_phone_node(self):
        with urlopen(self.base_url + "/status", timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["api_scope"], "read_only_loopback")
        self.assertEqual(payload["nodes"]["registered_nodes"], 1)
        self.assertEqual(payload["nodes"]["nodes"][0]["name"], "test-phone")
        self.assertEqual(payload["nodes"]["workload_execution"], "disabled")

    def test_unknown_path_returns_404(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base_url + "/commands", timeout=3)
        self.assertEqual(caught.exception.code, 404)

    def test_rejects_non_loopback_bind_addresses(self):
        for host in ("0.0.0.0", "192.0.2.10", "example.com"):
            with self.subTest(host=host):
                with self.assertRaises(ValueError):
                    create_private_cloud_http_server(
                        self.cloud, self.nodes, host=host, port=8765
                    )

    def test_rejects_invalid_ports(self):
        for port in (-1, 65536, True):
            with self.subTest(port=port):
                with self.assertRaises(ValueError):
                    create_private_cloud_http_server(
                        self.cloud, self.nodes, port=port
                    )


if __name__ == "__main__":
    unittest.main()
