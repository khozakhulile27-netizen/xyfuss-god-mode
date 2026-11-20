# Xyfuss Phone-Hosted Kernel API

This dependency-free service starts the real Xyfuss kernel and exposes a
small authenticated API on the phone. It is a control/status interface, not a
general-purpose remote shell.

## Start on Android / Termux

    cd ~/xyfuss-god-mode
    python xyfuss_phone_server.py

On first start, Xyfuss generates a random one-time bearer token and prints it.
Keep it private. Do not paste it into GitHub, chats, screenshots, or source
code. For a persistent token, set XYFUSS_API_TOKEN in the Termux environment
to a random value of at least 32 characters before starting.

## Optional XYFUSS CLOUD connection

When the local Rust Cloud API is running on the same phone, configure:

    export XYFUSS_CLOUD_URL="http://127.0.0.1:8080"
    export XYFUSS_CLOUD_AGENT_TOKEN_FILE="$HOME/.config/xyfuss-cloud/agent.token"

The token file must contain the same secret used as XYFUSS_API_TOKEN by
XYFUSS CLOUD and should be readable only by the phone owner (chmod 600).
The heartbeat client sends only the fixed agent identity, software version,
and local_only mode every 60 seconds. It sends no kernel data, work records,
account information, or credentials. If Cloud is unavailable, GOD MODE keeps
running and its presence becomes offline after the Cloud heartbeat TTL expires.
Plain HTTP is accepted only for loopback; remote Cloud URLs require HTTPS.

## Test the phone API

In a second Termux session, use the phone API's own token:

    curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/health
    curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/status
    curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/work/status
    curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/work/services

Stop with Ctrl+C.

## Connected Xyfuss components

The launcher instantiates XyfussKernel and passes its existing private-cloud
inventory, local node manager, work-service registry, discovery coordinator,
approval service, work execution coordinator, and lifecycle coordinator to
the HTTP interface. It does not construct a second, disconnected work engine.

- GET /health and GET /status: local host and kernel status.
- GET /work/status: discovery providers, registered/available work services,
  pending approval count, and a redacted last-execution summary.
- GET /work/services: safe public fields for registered work services.
- POST /work/discover: authenticated call to the existing bounded work
  discovery coordinator. Query length is capped at 160 characters; provider
  must already be registered; at most five requests per minute are accepted.
  Results are leads, not verified jobs or guaranteed payment.
- POST /work/execute: intentionally returns HTTP 423. Remote execution remains
  disabled until executor sandboxing, resource quotas, cancellation,
  replay-resistant approval binding, and remote audit/recovery controls are
  independently verified.

## Public access boundary

- The process binds only to loopback (127.0.0.1 or ::1).
- Every phone API endpoint requires a bearer token of at least 32 characters.
- The optional Cloud heartbeat uses a separate environment setting and the
  Cloud bootstrap token; it reports presence only.
- Do not use plain HTTP port forwarding or bind to 0.0.0.0.
- No tunnel, third-party account, public listener, or paid service is started
  by this code.

## Job execution boundary

The HTTP interface is connected to Xyfuss's existing work discovery and
approval-gated execution components. It does not bypass opportunity status,
legitimacy/evidence assessments, service matching, geographic eligibility,
structured human approval, runtime authorization, or delivery verification.
External applications, customer contact, contracts, payments, and spending
remain human-approved.

Remote execution remains disabled because the current executors are not yet
isolated in a dedicated sandbox with enforceable CPU, memory, wall-clock,
filesystem and output quotas. The API must not expose arbitrary Python,
shell, or executor invocation to the public internet.

## Phone limitations

This is not a guaranteed 24/7 production host. Android may suspend Termux;
battery, thermal limits, mobile data, carrier-grade NAT, and network
availability affect uptime. A heartbeat reports process presence, not
continuous availability or successful work execution.
