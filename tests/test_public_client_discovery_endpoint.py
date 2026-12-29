import json
import threading
import unittest
from http.client import HTTPConnection


class FakePublicDiscovery:
    def search(self, query, category=None, limit=12):
        return {
            "query": query,
            "category": category,
            "result_count": 1,
            "results": [{
                "id": "service:data_cleaning",
                "name": "Data Cleaning",
                "category": "data",
                "description": "Clean and validate supplied datasets.",
                "match_score": 1.0,
                "availability": "listed_as_available",
                "next_step": "Submit a help request so Xyfuss can confirm requirements and availability.",
            }],
            "catalogue_categories": ["data"],
            "limitations": ["Catalogue presence is not a guarantee of availability."],
        }


class DenyPublicDiscovery:
    def require(self, mode, operation):
        raise PermissionError("public discovery disabled")


class TestPublicClientDiscoveryEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.web_server import ThreadingHTTPServer, XyfussOnlineHandler, WEB_KERNEL

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), XyfussOnlineHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.host, cls.port = cls.server.server_address
        cls.registry = WEB_KERNEL.registry
        cls.original_discovery = cls.registry.get("client_discovery_service")
        cls.original_mode = cls.registry.get("central_agent_mode")
        cls.registry.register("client_discovery_service", FakePublicDiscovery())

    @classmethod
    def tearDownClass(cls):
        cls.registry.register("client_discovery_service", cls.original_discovery)
        cls.registry.register("central_agent_mode", cls.original_mode)
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _request(self, payload):
        connection = HTTPConnection(self.host, self.port, timeout=10)
        body = json.dumps(payload).encode("utf-8")
        connection.request(
            "POST",
            "/customer/discover",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        response = connection.getresponse()
        raw = response.read().decode("utf-8")
        connection.close()
        return response.status, json.loads(raw)

    def test_public_catalogue_discovery_needs_no_owner_session(self):
        status, body = self._request({"query": "data cleaning"})
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["result_count"], 1)
        self.assertEqual(body["results"][0]["name"], "Data Cleaning")
        self.assertEqual(body["catalogue_categories"], ["data"])
        self.assertIn("limitations", body)

    def test_invalid_or_oversized_discovery_queries_are_rejected(self):
        status, body = self._request({"query": " "})
        self.assertEqual(status, 400)
        self.assertIn("search phrase", body["error"].lower())

        status, body = self._request({"query": "x" * 241})
        self.assertEqual(status, 400)

    def test_invalid_category_is_rejected_before_catalogue_search(self):
        status, body = self._request({"query": "data cleaning", "category": 123})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "Invalid category")

    def test_non_object_payload_is_rejected(self):
        status, body = self._request(["not", "an", "object"])
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "Request body must be a JSON object")

    def test_server_side_policy_can_disable_public_discovery(self):
        self.registry.register("central_agent_mode", DenyPublicDiscovery())
        try:
            status, body = self._request({"query": "data cleaning"})
        finally:
            self.registry.register("central_agent_mode", self.original_mode)

        self.assertEqual(status, 403)
        self.assertIn("not available", body["error"].lower())


if __name__ == "__main__":
    unittest.main()
