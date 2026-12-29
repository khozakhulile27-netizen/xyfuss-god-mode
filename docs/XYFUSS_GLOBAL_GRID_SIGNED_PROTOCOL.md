# Signed worker protocol

`core.global_grid.protocol` defines the first signed task-envelope boundary.
The control plane signs canonical JSON using Ed25519; a worker pins trusted
public keys and verifies the signature, protocol version, allowlisted action,
intended node, validity window and payload shape before consuming a nonce.

`SQLiteReplayStore` persists `(issuer, key_id, nonce)` acceptance records so
a previously accepted envelope remains rejected after worker restart. The
nonce insert is protected by a SQLite write transaction and primary key.

This is a protocol primitive, not a worker runtime. It does not claim a task,
renew a lease, execute a handler, submit a result, or open a network listener.
It must be integrated with authenticated lease claims and attempt IDs before
any dispatch is enabled. Keep the Ed25519 private key in a protected secret
store on the control-plane host; distribute only pinned public keys to workers.
Key rotation/revocation, signed result receipts, transport authentication,
and an end-to-end worker integration remain separate engineering gates.

Dispatch remains disabled by default.
