"""Loopback-only, read-only HTTP status API for a phone-hosted Xyfuss node.

The server deliberately exposes inventory and health information only. It does
not accept commands, credentials, jobs, uploads, or remote workload requests.
"""
from __future__ import annotations

import ipaddress
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable


class _XyfussHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_private_cloud_http_server(
    cloud: Any,
    nodes: Any,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    """Create a loopback-only status server; callers own its lifecycle."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError as exc:
        raise ValueError("Host must be a literal loopback IP address") from exc
    if not address.is_loopback:
        raise ValueError("Xyfuss status server may bind only to a loopback address")
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("Port must be an integer between 0 and 65535")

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
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            if self.path == "/health":
                self._send_json(cloud.health_check())
            elif self.path == "/status":
                self._send_json({
                    "cloud": cloud.status(),
                    "nodes": nodes.status(),
                    "api_scope": "read_only_loopback",
                })
            else:
                self._send_json({"error": "not_found"}, status=404)

        def log_message(self, _format: str, *_args: Any) -> None:
            # Avoid writing request data to terminal logs.
            return

    return _XyfussHTTPServer((str(address), port), StatusHandler)
