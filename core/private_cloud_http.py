"""Authenticated loopback HTTP API connected to the Xyfuss kernel.

The API exposes system/work status and bounded work discovery. It does not
provide remote shell access or remote job execution.
"""
from __future__ import annotations

import hmac
import ipaddress
import json
import os
from pathlib import Path
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class _XyfussHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 16

    def __init__(self, *args, **kwargs):
        self.request_semaphore = threading.BoundedSemaphore(8)
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        if not self.request_semaphore.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.request_semaphore.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.request_semaphore.release()


def _work_status(kernel: Any) -> dict[str, Any]:
    services = kernel.work_service_registry.list()
    approvals = getattr(kernel.approval_service, "approvals", [])
    pending = sum(
        1 for item in approvals
        if isinstance(item, dict) and item.get("status") == "awaiting_approval"
    )
    last = getattr(kernel.work_execution_coordinator, "last_execution", None)
    last_summary = None
    if isinstance(last, dict):
        last_summary = {
            key: last.get(key)
            for key in ("status", "opportunity_id", "service", "executor")
            if last.get(key) is not None
        }
    discovery = getattr(kernel, "work_opportunity_discovery_coordinator", None)
    return {
        "kernel": "connected",
        "discovery": "connected" if discovery is not None else "unavailable",
        "discovery_providers": sorted(
            getattr(discovery, "search_providers", {}).keys()
        ) if discovery is not None else [],
        "execution_engine": (
            "connected" if getattr(kernel, "work_lifecycle_coordinator", None)
            is not None else "unavailable"
        ),
        "execution_mode": "local_approval_gated",
        "remote_execution": "disabled_sandbox_required",
        "human_approval_required": True,
        "registered_services": len(services),
        "available_services": sum(
            item.get("status") == "available" for item in services
        ),
        "pending_approvals": pending,
        "last_execution": last_summary,
    }


def create_private_cloud_http_server(
    cloud: Any,
    nodes: Any,
    host: str = "127.0.0.1",
    port: int = 8765,
    api_token: str | None = None,
    kernel: Any = None,
) -> ThreadingHTTPServer:
    """Create an authenticated, loopback-only Xyfuss control/status API."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError as exc:
        raise ValueError("Host must be a literal loopback IP address") from exc
    if not address.is_loopback:
        raise ValueError("Xyfuss API may bind only to a loopback address")
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("Port must be an integer between 0 and 65535")
    token = str(api_token or "").strip()
    if len(token) < 32:
        raise ValueError("A random API bearer token of at least 32 characters is required")

    class StatusHandler(BaseHTTPRequestHandler):
        server_version = "XyfussLocalAPI"
        sys_version = ""
        MAX_BODY_BYTES = 4096
        DISCOVERY_LIMIT = 5
        DISCOVERY_WINDOW_SECONDS = 60

        def setup(self) -> None:
            super().setup()
            self.connection.settimeout(5)

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            body = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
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

        def _read_json(self) -> dict[str, Any] | None:
            raw_length = self.headers.get("Content-Length", "")
            try:
                length = int(raw_length)
            except (TypeError, ValueError):
                self._send_json({"error": "content_length_required"}, status=411)
                return None
            if length <= 0 or length > self.MAX_BODY_BYTES:
                self._send_json({"error": "invalid_body_size"}, status=413)
                return None
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json({"error": "invalid_json"}, status=400)
                return None
            if not isinstance(payload, dict):
                self._send_json({"error": "json_object_required"}, status=400)
                return None
            return payload

        def _allow_discovery(self) -> bool:
            now = time.monotonic()
            with self.server.discovery_rate_lock:
                while (
                    self.server.discovery_request_times
                    and now - self.server.discovery_request_times[0]
                    >= self.DISCOVERY_WINDOW_SECONDS
                ):
                    self.server.discovery_request_times.popleft()
                if len(self.server.discovery_request_times) >= self.DISCOVERY_LIMIT:
                    return False
                self.server.discovery_request_times.append(now)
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
                    "api_scope": "authenticated_kernel_connected_loopback",
                    "work": _work_status(kernel) if kernel is not None else {
                        "kernel": "not_connected"
                    },
                })
            elif self.path == "/kaggle/status" and kernel is not None:
                adapter = getattr(kernel, "kaggle_adapter", None)
                if adapter is None:
                    self._send_json({"error": "kaggle_adapter_unavailable"}, status=503)
                    return
                kernel_ref = os.environ.get(
                    "XYFUSS_KAGGLE_KERNEL_REF",
                    "sidneykhulilekhoza/notebookf202ae9649",
                )
                try:
                    result = adapter.kernel_status(kernel_ref)
                    credentials = adapter.credential_status()
                except Exception as exc:
                    self._send_json({
                        "status": "failed",
                        "error": type(exc).__name__,
                        "credentials": adapter.credential_status(),
                    }, status=502)
                    return
                self._send_json({
                    "status": "connected",
                    "kernel": kernel_ref,
                    "result": result.get("output", ""),
                    "credentials": credentials,
                    "note": "Credential values are never returned.",
                })
            elif self.path == "/grid/status" and kernel is not None:
                grid = getattr(kernel, "global_grid", None)
                if grid is None:
                    self._send_json({"error": "global_grid_unavailable"}, status=503)
                    return
                self._send_json({
                    "status": "connected",
                    "grid": grid.status(),
                    "note": "Control-plane status only; this endpoint does not dispatch or execute tasks.",
                })
            elif self.path == "/work/status" and kernel is not None:
                self._send_json(_work_status(kernel))
            elif self.path == "/work/services" and kernel is not None:
                services = kernel.work_service_registry.list()
                self._send_json({
                    "count": len(services),
                    "services": [
                        {
                            key: item.get(key)
                            for key in (
                                "name", "category", "description", "capability",
                                "executor", "risk_level", "autonomy", "status",
                            )
                        }
                        for item in services
                    ],
                })
            else:
                self._send_json({"error": "not_found"}, status=404)

        def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            if not self._authorized():
                return
            if self.path == "/kaggle/output" and kernel is not None:
                payload = self._read_json()
                if payload is None:
                    return
                adapter = getattr(kernel, "kaggle_adapter", None)
                if adapter is None:
                    self._send_json({"error": "kaggle_adapter_unavailable"}, status=503)
                    return
                kernel_ref = os.environ.get(
                    "XYFUSS_KAGGLE_KERNEL_REF",
                    "sidneykhulilekhoza/notebookf202ae9649",
                )
                try:
                    slug = kernel_ref.replace("/", "__")
                    output_dir = Path.cwd() / "data" / "kaggle_outputs" / slug
                    result = adapter.kernel_output(kernel_ref, output_dir)
                except Exception as exc:
                    self._send_json({
                        "status": "failed",
                        "error": type(exc).__name__,
                    }, status=502)
                    return
                self._send_json({
                    "status": "downloaded",
                    "kernel": result["kernel"],
                    "directory": result["directory"],
                    "files": result["files"],
                    "note": "Output files were downloaded locally; no file contents or credentials were returned.",
                })
                return
            if self.path == "/work/execute":
                self._send_json({
                    "status": "blocked",
                    "reason": (
                        "Remote execution is disabled until executor sandboxing, "
                        "resource quotas, cancellation, and remote approval binding "
                        "are independently verified. Use Xyfuss's authenticated "
                        "local work mission workflow for approved execution."
                    ),
                }, status=423)
                return
            if self.path != "/work/discover" or kernel is None:
                self._send_json({"error": "not_found"}, status=404)
                return
            payload = self._read_json()
            if payload is None:
                return
            query = payload.get("query")
            provider = payload.get("provider")
            if not isinstance(query, str) or not query.strip() or len(query) > 160:
                self._send_json({
                    "error": "query_must_be_a_non_empty_string_of_at_most_160_characters"
                }, status=400)
                return
            discovery = getattr(kernel, "work_opportunity_discovery_coordinator", None)
            if discovery is None:
                self._send_json({"error": "work_discovery_unavailable"}, status=503)
                return
            if provider is not None and (
                not isinstance(provider, str)
                or provider not in discovery.search_providers
            ):
                self._send_json({"error": "unknown_provider"}, status=400)
                return
            if not self._allow_discovery():
                self._send_json({"error": "discovery_rate_limit_exceeded"}, status=429)
                return
            try:
                result = discovery.discover(query.strip(), **(
                    {"provider": provider} if provider else {}
                ))
            except Exception as exc:
                self._send_json({
                    "status": "failed",
                    "error": type(exc).__name__,
                }, status=502)
                return
            self._send_json({
                "status": result.get("status", "unknown"),
                "query": query.strip(),
                "provider": result.get("provider", provider or "default"),
                "searched_count": result.get("searched_count", 0),
                "accepted_count": result.get("accepted_count", 0),
                "rejected_count": result.get("rejected_count", 0),
                "investigated_count": result.get("investigated_count", 0),
                "failure_count": result.get("failure_count", len(result.get("failures", []))),
                "note": "Listings are leads, not verified employment or guaranteed payment.",
            }, status=200 if result.get("status") in {"completed", "partial"} else 502)

        def log_message(self, _format: str, *_args: Any) -> None:
            return

    server = _XyfussHTTPServer((str(address), port), StatusHandler)
    server.discovery_request_times = deque()
    server.discovery_rate_lock = threading.Lock()
    return server
