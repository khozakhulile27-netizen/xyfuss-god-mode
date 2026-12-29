# XYFUSS GLOBAL GRID — control-plane foundation

## Status

This is an initial local control-plane library, not a deployed global network.
It does not open a network port, contact a cloud service, or execute task code.
The control-plane library itself does not open a listener. The existing authenticated loopback phone API exposes read-only `/grid/status`; it does not expose Grid task dispatch or execution. The outbound heartbeat remains presence-only. `XyfussKernel` now registers the control plane as `global_grid` and injects its existing `ApprovalService`; dispatch remains disabled.

## First milestone

`core/global_grid/control_plane.py` provides:
- SQLite persistence for node records, task records, and append-only audit events.
- Random node identifiers and one-time bearer credentials. Only a SHA-256
  digest is stored; credentials must be protected by the operator.
- Authenticated node heartbeats and node revocation.
- A small named-action allowlist; arbitrary shell commands and arbitrary
  Python are not accepted as task actions.
- Project-scoped idempotency keys, bounded JSON payloads, and task expiry.
- Tasks start in `awaiting_approval`; an explicit approval moves them to
  `queued`. When connected to the kernel's `ApprovalService`, direct approval is
  blocked: dispatch can be queued only by consuming a scoped human approval
  bound to the task ID, receiving node ID, and a digest of its project,
  action, payload, and receiving node. Only that node can claim the queued task.
  Standalone direct approval remains available only when no approval service
  is configured (isolated development/test use).
- Optional leases with bounded duration and retry counts. A worker can renew only its own authenticated, still-live lease; renewal is bounded and cannot extend a task beyond its TTL. Expired leases that can be retried and task TTL expiries are both recorded in the audit ledger; exhausted retries become terminal failure events. Lease delivery is
  disabled unless the control plane is explicitly constructed with
  `dispatch_enabled=True`.
- Lease-bound result acknowledgement: only the node holding the unexpired
  lease may submit a bounded structured result before the task TTL. Late
  results become terminal expiry records. Claimed task envelopes include the
  assigned node and lease deadline; lease renewal is authenticated and bounded.
  This records a worker report;
  it does not prove the reported work was performed correctly.
- Lifecycle events are stored in the Grid's append-only SQLite audit table and a durable SQLite audit outbox. The kernel supplies its existing `AuditLog`; startup replays pending outbox events into it using stable event IDs to avoid duplicates after interrupted replay. The authenticated loopback phone API exposes Grid component status for local inspection only; it has no task-creation, approval, claim, or acknowledgement routes. An unsafe/unreadable AuditLog causes startup to fail visibly rather than silently discarding audit history; the outbox retains the event and records a bounded failure diagnostic for retry. New Grid events remain in the outbox until the next replay. The kernel exposes `handle_global_grid_audit_sync()` for an explicit replay during a running session; startup also replays pending events. Continuous background mirroring is not yet implemented. Kernel status reports whether the Grid is registered, whether dispatch is disabled, and how many audit events remain pending. Approval requests and decisions use the kernel's existing `ApprovalService`, which writes directly to the existing Xyfuss `AuditLog`.

## Local development example

```python
from core.kernel import XyfussKernel

kernel = XyfussKernel()
grid = kernel.registry.get("global_grid")
node = grid.register_node("android-phone")
# Save node["token"] securely. It is returned only at registration time.

grid.heartbeat(node["node_id"], node["token"])
task = grid.create_task(
    project_id="xyfuss",
    action="work.discover",
    payload={"query": "remote Python data work"},
    idempotency_key="discovery-2026-001",
)
# Bind the approval to the exact registered receiving node.
request = grid.request_task_approval(
    task["task_id"], node_id=node["node_id"]
)
# The approval token is delivered to the human through a trusted channel.
# After the human accepts it, consume the exact approval:
grid.approve_task_with_service(task["task_id"], request["approval_id"])
```

Do not enable dispatch in a production deployment yet. This milestone does
not include a worker, result acknowledgement protocol, sandboxing, resource quotas, transport authentication, tenant isolation,
or a public API. Result acknowledgements are not cryptographic attestations. A task lease is not permission to execute code.

## Existing local sandbox component (not yet federated)

The repository also contains `core/isolated_project_runner.py`, a separate
Docker-backed runner for customer project build/test commands. It requires
a locally available image pinned by SHA-256 digest, never pulls images,
disables container networking, uses a read-only container root filesystem,
runs as a non-root user, drops Linux capabilities, applies memory/CPU/PID
limits, bounds command arguments and output, and enforces a wall-clock
timeout. Its customer project workspace is mounted read-write so build
outputs can be produced. The runner explicitly reports that it does not
provide an OS-level isolation guarantee.

This existing component is not called by `GlobalGridControlPlane`, is not
exposed through the phone API, and is not a remote worker. Grid actions
currently have no execution handler. Integrating it requires a reviewed
action-to-handler mapping, project/customer identity binding, cancellation
propagation, artifact hashing and provenance, and end-to-end security tests.
The control-plane approval record is already bound to the task envelope and
exact receiving node; a revoked receiving node cannot authenticate to claim
its task, and another node cannot claim that node-bound task. Do not enable Grid
dispatch or expose a public listener as a workaround.

## Verification and remaining engineering gates

The local control-plane approval boundary binds approval to the task ID,
project, action, payload digest, and exact receiving node. The database
migration adds this binding field to existing Grid databases. Regression
coverage includes legacy database migration, assigned-node claim restriction,
unknown/revoked receiving nodes, and revocation after approval. The kernel
lifecycle integration and durable audit-outbox replay are also implemented.

The Ed25519 envelope primitive is implemented in
`core/global_grid/protocol.py`. It signs canonical task data and verifies the
signature, trusted key ID, action allowlist, node binding, issue/expiry window,
payload bounds, and a durable one-use nonce. Its regression tests pass in CI.
This is not yet an operational worker protocol: the primitive is not wired to
lease claims or a network transport, and no production key lifecycle exists.

### Deployment blockers — do not enable dispatch

1. **Key lifecycle:** authenticated node enrollment, public-key pinning,
   rotation, revocation, recovery, and protected server private-key storage.
2. **Worker integration:** a real worker service that claims a lease, receives
   a signed envelope bound to the exact task and attempt, verifies it, renews
   or cancels safely, and submits an idempotent signed result receipt.
3. **Execution boundary:** reviewed action-to-handler registry; no arbitrary
   shell, Python, or user-supplied command execution. Bind handlers to an
   authenticated project/customer identity and sandbox policy.
4. **Isolation:** integrate the existing isolated runner only after validating
   image provenance, workspace ownership, disk/CPU/memory/PID quotas, network
   policy, cancellation propagation, artifact hashing, and output provenance.
5. **Transport:** authenticated HTTPS/mTLS or an equivalent mutually
   authenticated channel, bounded request bodies, rate limits, replay controls,
   request timeouts, and multi-node integration tests. No public listener yet.
6. **Operations:** threat model and security review, secrets management,
   monitoring/alerting, backup and restore drills, database migration tests,
   incident response, and a staged deployment with rollback.
7. **Platform validation:** test supported Python/OS/CPU combinations, including
   the actual Android Termux target if it is to be a supported worker platform.

Current status: local control-plane and signed-envelope foundations are
implemented and CI-verified; global worker dispatch, public transport, and
production deployment are not implemented. Dispatch remains disabled by
default. Do not enable it or expose a public listener until every blocker
above has a reviewed implementation and passing integration/security tests.

The 15 specialist agents remain the agent architecture; Central Intelligence
coordinates them and is not a sixteenth specialist.
