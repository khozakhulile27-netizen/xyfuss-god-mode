"""Start Xyfuss's authenticated, loopback-only phone status server."""
from __future__ import annotations

import argparse
import os
import secrets

from core.private_cloud import XyfussPrivateCloud
from core.private_cloud_http import create_private_cloud_http_server
from core.private_cloud_node import PrivateCloudNodeManager


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the authenticated read-only Xyfuss status API."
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

    cloud = XyfussPrivateCloud(root_path=".")
    nodes = PrivateCloudNodeManager(cloud.inspect_host)
    nodes.register_local_node(name="xyfuss-phone")
    server = create_private_cloud_http_server(
        cloud=cloud, nodes=nodes, host=args.host,
        port=args.port, api_token=token,
    )
    print(f"Xyfuss authenticated local API: http://{args.host}:{server.server_port}")
    print("Read-only endpoints: /health and /status")
    print("No remote job execution or command endpoint is enabled.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\nStopping Xyfuss local status API.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
