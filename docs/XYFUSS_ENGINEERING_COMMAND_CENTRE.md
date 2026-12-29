# XYFUSS Engineering Command Centre (XECC)

## Purpose

XECC is the governed control plane for development work across XYFUSS and registered projects. It connects local Termux development, GitHub-hosted workspaces, Kaggle workflows, and future project adapters without merging project data or credentials.

XECC extends existing XYFUSS services. It must reuse the kernel, authentication, authorization policy, audit log, backup manager, project registry, project workspace manager, verification engine, and plugin manager wherever suitable. It must not introduce parallel versions of those services.

## Operating model

- **Local workspace:** Termux remains the founder's local development environment.
- **Cloud development workspace:** GitHub Codespaces provides a reproducible remote development environment for supported repositories.
- **Project adapters:** narrowly scoped adapters expose approved operations for GitHub, Kaggle, and future tools.
- **Control plane:** XYFUSS authenticates the operator, checks authorization, records intent, invokes an approved adapter, verifies the result, and records evidence.
- **Human control:** publishing, merging, deleting, deploying, spending money, changing credentials, and external submissions require explicit approval.

A Codespace is a cloud development environment, not an always-on production host. It can stop after inactivity and has a maximum lifetime. Persistent project files belong in the repository workspace and must be committed/pushed for durable source control. Long-running production services require a separately selected hosting platform and cost/security review.

## Initial project registry

Each project is isolated by a stable project ID and root path:

| Project ID | Purpose | Initial adapter |
|---|---|---|
| xyfuss-god-mode | Core intelligence and engineering platform | local repository + GitHub |
| petfinder-furfund | Kaggle competition and ML experiments | Kaggle CLI/API, read/execute with approval |
| lifestory-ai | Media and video production | local repository |
| future projects | Extensible project workspaces | registered per project |

The registry must never infer a project root from untrusted user input. Resolve project IDs through an explicit allowlisted registry and enforce path containment.

## Permission tiers

1. **Inspect:** list approved files, read source, inspect Git status and job results.
2. **Validate:** run allowlisted tests, syntax checks, profilers, and static analysis.
3. **Prepare:** create isolated branches, edit files, prepare notebook versions, and generate reports.
4. **Publish:** push branches, create pull requests, publish releases, deploy, or submit externally. Requires explicit per-action approval.

No adapter may expose unrestricted shell execution over a network endpoint. Commands must be selected from named, typed operations with validated arguments, bounded timeouts, output limits, and working-directory allowlists.

## Execution lifecycle

Every operation follows:

1. Authenticate the operator.
2. Resolve the project ID and adapter.
3. Validate requested action and arguments.
4. Check authorization and approval requirements.
5. Create a pre-change backup or Git checkpoint where applicable.
6. Execute with a timeout and bounded output.
7. Verify the outcome independently.
8. Record actor, project, action, arguments summary, timestamps, result, and evidence reference in the existing audit system.
9. Return a concise report with success, failure, or needs-review status.

A command returning exit code zero is not sufficient proof of a business outcome. Verification must match the action, such as checking the resulting commit, test report, Kaggle kernel status, or generated artifact.

## Security requirements

- Never store API tokens, passwords, private keys, or Kaggle credentials in source control, notebook output, logs, or project reports.
- Use environment secrets or a supported secret manager; redact credentials from output.
- Use least-privilege tokens scoped to the smallest required repositories and operations.
- Bind local-only development servers to loopback by default.
- Any remote bridge must use TLS, strong authentication, request signing or equivalent replay protection, rate limits, and explicit project/action authorization.
- Do not expose an arbitrary command, Python eval, file-system traversal, or unrestricted file-write endpoint.
- Keep project workspaces and credentials isolated.
- Default all autonomous execution, deployment, and external publication to disabled.

## Delivery phases

### Phase 0 — Architecture and inventory
- Reuse existing kernel services.
- Identify repository roots and supported project adapters.
- Define permissions, audit events, and threat model.

### Phase 1 — Reproducible cloud development
- Add a devcontainer configuration.
- Verify the repository can be opened and tested in GitHub Codespaces.
- Keep Termux as the local workflow.

### Phase 2 — Local control API
- Implement typed project inspection and validation operations.
- Integrate existing authentication, authorization, backup, and audit services.
- Add tests for path traversal, unauthorized projects, invalid operations, timeouts, and secret redaction.

### Phase 3 — GitHub and Kaggle adapters
- GitHub: inspect repository, branch, workflow, and pull-request state; prepare changes on isolated branches.
- Kaggle: use the locally installed Kaggle CLI and its existing local credential store (for example, `$HOME/.kaggle/access_token`) to inspect kernel status and retrieve outputs; push/execute only after explicit approval. The credential must remain on the local device and must never be copied into Git. GitHub Actions runs on separate hosted machines and cannot see a Termux token; an optional hosted workflow would require its own separately configured GitHub Actions secret and is not needed for local XYFUSS operation.
- Verify remote outcomes using authoritative API/CLI results.

### Phase 4 — Remote cloud runner
- Select hosting based on budget, uptime, secrets support, and operational needs.
- Use a job queue and isolated workers rather than exposing a public shell.
- Add health checks, restart policy, backups, and cost limits.

### Phase 5 — Future add-ons
- Add adapters through a documented interface and capability manifest.
- Require permission declarations, tests, audit coverage, and review before activation.

## Acceptance criteria

- Existing XYFUSS tests remain passing.
- Project IDs resolve only to registered roots.
- A user cannot read or modify another project's files without authorization.
- No remote arbitrary-shell endpoint exists.
- Every write operation has a checkpoint and audit event.
- Credentials are never returned in API responses or logs.
- Local Kaggle operations must inherit the user's local Kaggle CLI configuration without reading or printing the token. A successful authenticated read-only Kaggle command is the credential verification.
- Publish/deploy/submit actions require explicit approval.
- Cloud workspace setup is reproducible from committed configuration.
- Documentation clearly distinguishes persistent workspace storage from always-on compute.
