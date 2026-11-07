# Private Cloud Node Management — milestone 2

This milestone introduces a safe local node registry. It registers the host
only from Xyfuss's own local inventory provider and reports its CPU, memory,
storage, platform, and last-observed time.

## Current boundary

- Only the local host can be registered.
- Registry data is held in memory and is not yet persistent.
- No remote agent protocol or network listener exists.
- No jobs are scheduled or executed on nodes.
- No port is opened and no cloud provider is contacted.
- Workload execution remains explicitly disabled.

## Next engineering gates

1. Persistent node identity and audit-backed state.
2. Authenticated remote enrollment with revocation and replay protection.
3. Heartbeat protocol with TLS and network exposure review.
4. Resource reservation and quotas.
5. Sandboxed workload execution with human approval and strict limits.
6. Multi-node recovery, monitoring, and backups.

A node being listed as online means only that the local inventory was read
successfully; it is not a promise of internet reachability or 24/7 uptime.
