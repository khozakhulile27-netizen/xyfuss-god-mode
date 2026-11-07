# Xyfuss Phone-Hosted Kernel API

This dependency-free service starts the real Xyfuss kernel and exposes a
small authenticated API on the phone. It is a control/status interface, not a
general-purpose remote shell.

## Start on Android / Termux

```bash
cd ~/xyfuss-god-mode
python xyfuss_phone_server.py
```

On first start, Xyfuss generates a random one-time bearer token and prints it.
Keep it private. Do not paste it into GitHub, chats, screenshots, or source
code. For a persistent token, set `XYFUSS_API_TOKEN` in the Termux environment
to a random value of at least 32 characters before starting.

In a second Termux session, test it (replace the placeholder with your token):

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/health
curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/status
curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/work/status
curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/work/services
curl -X POST -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"remote Python data cleaning","provider":"himalayas"}' \
  http://127.0.0.1:8765/work/discover
```

Stop with Ctrl+C.

## Connected Xyfuss components

The launcher instantiates `XyfussKernel` and passes its existing private-cloud
inventory, local node manager, work-service registry, discovery coordinator,
approval service, work execution coordinator, and lifecycle coordinator to
the HTTP interface. It does not construct a second, disconnected work engine.

- `GET /health` and `GET /status`: local host and kernel status.
- `GET /work/status`: discovery providers, registered/available work
  services, pending approval count, and a redacted last-execution summary.
- `GET /work/services`: safe public fields for registered work services.
- `POST /work/discover`: authenticated call to the existing work discovery
  coordinator. Query length is capped at 160 characters; provider must already
  be registered; at most five discovery requests are accepted per minute.
  Results are leads, not verified jobs or guaranteed payment. Request bodies
  are capped at 4 KiB; discovery is limited to five requests per minute; the
  server limits concurrent connections and applies a short socket timeout.
- `POST /work/execute`: intentionally returns HTTP 423. Remote execution is
  not enabled until executor sandboxing, resource quotas, cancellation,
  replay-resistant approval binding, and remote audit/recovery controls are
  independently verified. Existing local Xyfuss work mission commands retain
  the approval-gated execution path.

## Public access boundary

- The process binds only to loopback (127.0.0.1 or ::1).
- Every endpoint requires a bearer token of at least 32 characters.
- A separately configured HTTPS tunnel/reverse proxy may route remote traffic
  to loopback. It must preserve the Authorization header and bearer-token
  check. Never publish the token in a URL.
- Do not use plain HTTP port forwarding or bind to 0.0.0.0.
- No tunnel, third-party account, public listener, or paid service is started
  by this code.

## Job execution boundary

The HTTP interface is connected to Xyfuss's existing work discovery and
approval-gated execution components. It does not bypass opportunity status,
legitimacy/evidence assessments, service matching, geographic eligibility,
structured human approval, runtime authorization, or delivery verification.
Bounty execution remains blocked unless the dedicated program-scope controls
are configured. External applications, customer contact, contracts, payments,
and spending remain human-approved.

Remote execution remains disabled because the current executors are not yet
isolated in a dedicated sandbox with enforceable CPU, memory, wall-clock,
filesystem and output quotas. The API must not expose arbitrary Python,
shell, or executor invocation to the public internet.

## Phone limitations

This is not a guaranteed 24/7 production host. Android may suspend Termux;
battery, thermal limits, mobile data, carrier-grade NAT, and network
availability affect uptime. An HTTPS tunnel can route around inbound NAT but
may depend on a third-party service and its terms/limits.
