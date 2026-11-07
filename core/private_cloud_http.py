"""Authenticated, loopback-only HTTP status API for a phone-hosted Xyfuss node.

The API exposes health and inventory only. It has no command or job-execution
route. A separate TLS tunnel/reverse proxy is required for internet access.
"""
from __future__ import annotations

import hmac
import ipaddress
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class _XyfussHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_private_cloud_http_server(
    cloud: Any,
    nodes: Any,
    host: str = "127.0.0.1",
    port: int = 8765,
    api_token: str | None = None,
) -> ThreadingHTTPServer:
    """Create a loopback-only status server protected by a bearer token."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError as exc:
        raise ValueError("Host must be a literal loopback IP address") from exc
    if not address.is_loopback:
        raise ValueError("Xyfuss status server may bind only to a loopback address")
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("Port must be an integer between 0 and 65535")
    token = str(api_token or "").strip()
    if len(token) < 32:
        raise ValueError("A random API bearer token of at least 32 characters is required")

    class StatusHandler(BaseHTTPRequestHandler):
        server_version = "XyfussLocalStatus"
        sys_version = ""

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            body = json.dumps(payload, sort_keys=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self) -> bool:
            supplied = self.headers.get("Authorization", "")
            expected = "Bearer " + token
            if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
                self._send_json({"error": "unauthorized"}, status=401)
                return False
            return True

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            if not self._authorized():
                return
            if self.path == "/health":
                self._send_json(cloud.health_check())
            elif self.path == "/status":
                self._send_json({
                    "cloud": cloud.status(),
                    "nodes": nodes.status(),
                    "api_scope": "authenticated_read_only_loopback",
                })
            else:
                self._send_json({"error": "not_found"}, status=404)

        def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            self._send_json({"error": "method_not_allowed"}, status=405)

        def log_message(self, _format: str, *_args: Any) -> None:
            return

    return _XyfussHTTPServer((str(address), port), StatusHandler)
