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
action-to-handler mapping, project/customer identity binding, approval
binding to the exact receiving node, cancellation propagation, artifact
hashing and provenance, and end-to-end security tests. Do not enable Grid
dispatch or expose a public listener as a workaround.

## Next engineering gates

1. Add a reviewed worker protocol with signed/verified task envelopes,
   cancellation, result acknowledgement, lease renewal, and idempotent
   completion.
2. Bind task approval to project, action, payload digest, and the exact
   receiving node.
3. Add a sandboxed executor with CPU, memory, disk, network, and time limits.
4. Add HTTPS transport, key rotation, revocation propagation, and rate limits.
5. Wire the control plane into the live kernel lifecycle and mirror its
   lifecycle events into the existing Xyfuss `AuditLog` with failure handling.
6. Deploy to a managed server only after threat modelling, integration tests,
   backup/restore tests, and operational monitoring.

The 15 specialist agents remain the agent architecture; Central Intelligence
coordinates them and is not a sixteenth specialist.
