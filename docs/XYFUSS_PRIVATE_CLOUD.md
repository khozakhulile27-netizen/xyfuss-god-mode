# Xyfuss Private Cloud

## Purpose

Build a self-hosted infrastructure control plane that Xyfuss can operate on
hardware owned or explicitly controlled by its operator. The project should
not require a paid cloud subscription merely to run its local control plane.

"Private cloud" describes the intended architecture; it does not mean that
software can create free physical compute, electricity, storage, or internet
connectivity. Remote availability requires real hardware and a network path.

## Current implementation: foundation milestone

`core/private_cloud.py` provides a read-only local host inventory and health
report. It reports CPU visibility, portable memory metrics where available,
disk capacity, and whether networking is configured. It makes no external
network requests and does not provision resources or modify host settings.

Run from the repository root:

```text
cloud status
cloud inspect
```

## Architecture and staged delivery

1. **Local control plane:** host inventory, health checks, audit integration,
   configuration and safe command interface.
2. **Node management:** explicitly enrolled machines, node identity, heartbeat,
   resource inventory and revocation.
3. **Workload scheduler:** resource-aware placement, quotas, queueing and
   controlled start/stop operations.
4. **Storage services:** local volumes, checksums, snapshots, backup and
   restore verification.
5. **Network services:** private addressing, authenticated node-to-node
   communication, firewall-aware configuration and TLS.
6. **Distributed operation:** multiple owned machines, failure handling,
   observability and recovery.
7. **Optional compatibility layer:** only after the core is secure and tested,
   consider selected cloud APIs or orchestration standards.

## Safety boundaries

- No cloud account creation, paid service activation, billing, or remote
  provisioning is performed by this foundation.
- No inbound ports are opened and no network listener is started.
- No shell commands or arbitrary workloads are executed.
- Do not store credentials in source code, configuration committed to Git, or
  logs.
- Node enrollment, destructive storage actions, public exposure, spending,
  and workload execution require explicit authorization and audit records.
- A healthy local inventory is not proof of production availability.

## Resource reality

A phone can develop and test the control plane, but a 4 GB Android device is
not a practical replacement for a reliable multi-user cloud server. Start
with the local host, then add owned hardware when resources and power are
available. Use remote/cloud compute only as an optional, explicitly approved
bridge—not as a hidden dependency.
