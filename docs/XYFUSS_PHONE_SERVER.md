# Xyfuss Phone-Hosted Status Server

This dependency-free service lets the Android/Termux device host a small
read-only status API for the Xyfuss private-cloud node.

## Start on Android / Termux

```bash
cd ~/xyfuss-god-mode
python xyfuss_phone_server.py
```

On first start, Xyfuss generates a random one-time bearer token and prints it.
Keep it private. Do not paste it into GitHub, chats, screenshots, or source code.
For a persistent token, set `XYFUSS_API_TOKEN` in the Termux environment to a
random value of at least 32 characters before starting the server.

In a second Termux session, test it (replace the placeholder with your token):

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/health
curl -H "Authorization: Bearer YOUR_TOKEN" http://127.0.0.1:8765/status
```

Stop with Ctrl+C.

## Public access boundary

- The process binds only to loopback (127.0.0.1 or ::1). It does not open a
  public or LAN listener.
- Every endpoint requires a bearer token of at least 32 characters.
- Use a separately configured HTTPS tunnel/reverse proxy to make the loopback
  service reachable remotely. The tunnel must enforce HTTPS and must not
  bypass the bearer-token check. Never publish the token in a URL.
- A tunnel URL is not a substitute for access control. Revoke/rotate the token
  immediately if it is exposed.
- Do not use plain HTTP port forwarding or bind the app to 0.0.0.0.
- This API exposes GET-only health/status. POST requests are rejected; there
  are no command, upload, credential, or job-execution endpoints.

## Job execution boundary

Xyfuss already has a controlled WorkExecutionCoordinator and registered
executors. Its execution path requires accepted opportunities, passed
legitimacy/evidence checks, a matching registered service, geographic
eligibility, and human approval. Runtime authorization is separate and is
not human approval. Do not expose these internal methods as an unauthenticated
HTTP route.

Remote job submission/execution is intentionally not enabled by this API.
Before adding it, Xyfuss needs a persistent job queue, authenticated owner
identity, replay protection, per-job approval binding, sandbox isolation,
CPU/memory/time/output quotas, cancellation, audit records, and independent
delivery verification. External applications, customer contact, contracts,
payments, and spending remain human-approved.

## Phone limitations

This is not a 24/7 production host. Android may suspend Termux; battery,
thermal limits, mobile data, carrier-grade NAT, and network availability
affect uptime. An HTTPS tunnel can provide a route around inbound NAT, but
may depend on a third-party service and its terms/limits. No tunnel is started
or account connected by this code.
