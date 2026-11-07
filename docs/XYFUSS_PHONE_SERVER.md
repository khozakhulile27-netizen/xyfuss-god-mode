# Xyfuss Phone-Hosted Local Status Server

This milestone lets the Android/Termux device host a small, dependency-free
HTTP status service for the Xyfuss private-cloud foundation.

## Start on Android / Termux

From the cloned repository:

```bash
cd ~/xyfuss-god-mode
python xyfuss_phone_server.py
```

The default address is `http://127.0.0.1:8765`. In a second Termux session,
check it with:

```bash
curl http://127.0.0.1:8765/health
curl http://127.0.0.1:8765/status
```

Stop the service with Ctrl+C.

## Security and resource boundaries

- The server accepts only literal loopback IP addresses (127.0.0.1 or ::1).
- It cannot be reached from the public internet or another device on the LAN.
- It exposes GET-only health and status information.
- Unknown paths return 404; there is no command, upload, credential, or job API.
- No third-party package, cloud account, paid service, or external connection is
  required to start this local status service.
- Workload execution, remote enrollment, public networking, and automatic job
  execution remain disabled.

This is a local phone-hosted control/status endpoint, not yet a public cloud
server. Android may suspend Termux in the background, and the phone's battery,
thermal limits, connectivity, and available memory constrain uptime. Do not
advertise it as a 24/7 production host.

## Next gates

Before any LAN or internet exposure, add authenticated enrollment, TLS,
authorization, request limits, audit logging, and a reviewed threat model.
Before running customer work, add resource quotas, sandboxing, timeouts,
job isolation, recovery, and explicit human approval.
