"""Start the authenticated phone API against the real Xyfuss kernel."""
from __future__ import annotations

import argparse
import os
import secrets

from core.cloud_heartbeat import CloudHeartbeat
from core.kernel import XyfussKernel
from core.private_cloud_http import create_private_cloud_http_server


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Xyfuss's authenticated phone-hosted control/status API."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    token = os.environ.get("XYFUSS_API_TOKEN", "").strip()
    if not token:
        token = secrets.token_urlsafe(36)
        print("Generated one-time Xyfuss API token (save it securely):")
        print(token)
        print("Set XYFUSS_API_TOKEN to reuse a token on the next start.")

    print("Starting the existing Xyfuss kernel...")
    kernel = XyfussKernel()
    server = create_private_cloud_http_server(
        cloud=kernel.private_cloud,
        nodes=kernel.private_cloud_nodes,
        host=args.host,
        port=args.port,
        api_token=token,
        kernel=kernel,
    )
    heartbeat = CloudHeartbeat.from_environment()
    if heartbeat is not None:
        heartbeat.start()
        print("XYFUSS CLOUD presence reporting enabled (heartbeat only).")

    print(f"Xyfuss authenticated local API: http://{args.host}:{server.server_port}")
    print("Read-only endpoints: /health, /status, /work/status, /work/services")
    print("POST /work/discover runs the existing bounded work-discovery pipeline.")
    print("Remote job execution is blocked; use local approval-gated workflow.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\nStopping Xyfuss phone API.")
    finally:
        if heartbeat is not None:
            heartbeat.stop()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
