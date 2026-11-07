"""Start Xyfuss's local, loopback-only phone status server."""
from __future__ import annotations

import argparse

from core.private_cloud import XyfussPrivateCloud
from core.private_cloud_http import create_private_cloud_http_server
from core.private_cloud_node import PrivateCloudNodeManager


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the read-only Xyfuss status API on this device."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    cloud = XyfussPrivateCloud(root_path=".")
    nodes = PrivateCloudNodeManager(cloud.inspect_host)
    nodes.register_local_node(name="xyfuss-phone")
    server = create_private_cloud_http_server(
        cloud=cloud, nodes=nodes, host=args.host, port=args.port
    )
    print(f"Xyfuss local status API: http://{args.host}:{server.server_port}")
    print("Read-only endpoints: /health and /status")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Xyfuss local status API.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
