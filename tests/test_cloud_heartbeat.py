import json
import unittest
from unittest.mock import MagicMock, patch

from core.cloud_heartbeat import CloudHeartbeat


class TestCloudHeartbeat(unittest.TestCase):
    TOKEN = "test-token-that-is-long-enough-for-unit-tests-123456"

    def test_sends_only_agent_presence_metadata(self):
        heartbeat = CloudHeartbeat(
            "http://127.0.0.1:8080",
            self.TOKEN,
            "xyfuss-god-mode",
            "local_only",
        )
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps({
            "accepted": True,
            "agent": {"agent_id": "xyfuss-god-mode"},
        }).encode()
        response.__enter__.return_value = response

        with patch("core.cloud_heartbeat.urlopen", return_value=response) as opener:
            self.assertTrue(heartbeat.send_once())

        request = opener.call_args.args[0]
        sent = json.loads(request.data.decode())
        self.assertEqual(sent, {
            "agent_id": "xyfuss-god-mode",
            "version": "dev",
            "mode": "local_only",
        })
        self.assertEqual(heartbeat.status, "online")

    def test_rejects_plain_http_for_non_loopback_cloud(self):
        with self.assertRaises(ValueError):
            CloudHeartbeat(
                "http://example.com:8080",
                self.TOKEN,
                "xyfuss-god-mode",
                "local_only",
            )

    def test_rejects_short_token(self):
        with self.assertRaises(ValueError):
            CloudHeartbeat(
                "http://127.0.0.1:8080",
                "short",
                "xyfuss-god-mode",
                "local_only",
            )

    def test_rejects_other_agent_identity(self):
        with self.assertRaises(ValueError):
            CloudHeartbeat(
                "http://127.0.0.1:8080",
                self.TOKEN,
                "another-agent",
                "local_only",
            )

    def test_cloud_heartbeat_is_optional_when_not_configured(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(CloudHeartbeat.from_environment())


if __name__ == "__main__":
    unittest.main()
