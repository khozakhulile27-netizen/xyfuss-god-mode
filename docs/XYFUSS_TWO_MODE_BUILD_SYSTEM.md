# XYFUSS Two-Mode Engineering Platform

## Product requirement

XYFUSS is one engineering intelligence with two distinct build modes:

1. **Self-Evolution Mode** — XYFUSS inspects and improves the XYFUSS codebase itself.
2. **User-Build Mode** — XYFUSS helps an individual or organisation turn a request into a separate working software project, with an experience comparable in spirit to an AI app-building workspace such as Replit.

Both modes reuse the same core capabilities: requirements understanding, architecture planning, code generation, controlled file changes, execution, testing, debugging, evidence evaluation, and learning. They must not share project data or write permissions.

## Mode A — Self-Evolution

The target is the XYFUSS repository and its approved development branch.

Expected lifecycle:

1. Inspect the repository and current architecture.
2. Identify a concrete problem or capability gap from evidence.
3. Produce a plan, acceptance criteria, affected-file list, and regression tests.
4. Generate a proposed change grounded in inspected source.
5. Apply the change only in an isolated development worktree/branch.
6. Run syntax checks, targeted tests, and the full verification suite.
7. Inspect the diff, security implications, and test evidence.
8. Request owner approval before protected-branch integration, release, deployment, spending, or other consequential action.
9. Record only genuinely verified engineering episodes for future model training.

Self-Evolution must never treat a successful code-generation response as proof that a change works.

## Mode B — User-Build

A user can describe a desired system in ordinary language, for example:
- "Build me an online store."
- "Create a school management system."
- "Make a booking and appointment application."
- "Build an inventory and invoicing tool."

Expected lifecycle:

1. **Intake:** capture the user's goal, intended users, essential workflows, platform, constraints, and success criteria.
2. **Clarification:** ask only for missing decisions that materially affect architecture or scope. Offer sensible defaults for nonessential choices.
3. **Blueprint:** create a project brief, requirements, architecture, data model, UI plan, milestones, and acceptance tests.
4. **Workspace:** provision a new isolated project directory with a unique project ID. Never reuse the XYFUSS source tree as a customer workspace.
5. **Build:** create and modify project files through a controlled patch/build engine. Support multi-file changes and keep a recoverable change history.
6. **Run:** launch the project in a constrained runtime with resource limits, timeouts, network policy, and process isolation.
7. **Preview:** provide a usable preview URL or local preview instructions when the deployment environment supports it.
8. **Verify:** run relevant tests, static checks, and workflow checks; show failures honestly and let the user request fixes.
9. **Deliver:** provide source files, setup instructions, test results, and deployment guidance.
10. **Operate:** support later requests to add features, fix bugs, update content, and maintain the project.

The first supported vertical should be a small web application (frontend plus a lightweight backend where appropriate). Expand to other project types only when their runtimes and verification are implemented.

## Shared engineering pipeline

`User request / self-improvement finding`
→ `Requirements and acceptance criteria`
→ `Architecture and task plan`
→ `Grounded code proposal`
→ `Isolated workspace`
→ `Controlled multi-file patch`
→ `Build and test`
→ `Evidence-based repair loop`
→ `Preview / delivery`
→ `Verified learning`

## Required platform components

| Component | Responsibility |
|---|---|
| BuildModeRouter | Select Self-Evolution or User-Build and enforce mode boundaries. |
| ProjectIntake | Turn user language into a structured brief and acceptance criteria. |
| ProjectWorkspaceManager | Create, list, resolve, archive, and isolate project workspaces. |
| ProjectBlueprint | Store requirements, architecture decisions, tasks, and acceptance tests. |
| MultiFileChangeEngine | Apply a bounded set of reviewed file operations atomically with rollback. |
| RuntimeSandbox | Execute builds and tests with resource, filesystem, process, and network controls. |
| PreviewManager | Expose a preview only through an explicitly configured safe runtime. |
| VerificationEngine | Run project-specific checks and retain reproducible evidence. |
| DeliveryManager | Package source, instructions, test report, and deployment handoff. |

Existing `EvolutionArchitect`, `EvolutionBuildCoordinator`, `CodingWorkExecutor`, `ProjectRegistry`, `ApprovalService`, and `AuditLog` should be reused where they fit. Do not create duplicate registries or bypass existing safety controls.

## Isolation and permission rules

- Each customer project has its own directory, project ID, metadata, dependencies, logs, and runtime.
- A customer project cannot read or modify XYFUSS source, another customer's files, secrets, or host files.
- Self-Evolution is limited to an explicitly configured XYFUSS development checkout and isolated branch/worktree.
- Never execute untrusted generated code directly inside the main XYFUSS process.
- Do not expose a public preview until authentication, isolation, resource limits, and network policy exist.
- Ask for explicit approval before external deployment, domain changes, paid infrastructure, purchases, or irreversible actions.
- Keep credentials out of prompts, source control, logs, generated artifacts, and training data.
- Training data may include only eligible, verified, privacy-screened coding episodes with appropriate project-owner permission.

## Honest delivery states

Use distinct states such as `PLANNED`, `BUILDING`, `BUILT_NOT_TESTED`, `TESTING`, `VERIFIED`, `FAILED`, and `DEPLOYMENT_APPROVAL_REQUIRED`.

A generated project is not "working" until the relevant build and acceptance checks pass. A passing local test is not proof that a public deployment is secure or available.

## Implementation sequence

1. Establish mode contracts and isolated project workspace management.
2. Implement Project Intake and structured project blueprints.
3. Implement a safe multi-file change engine with rollback and tests.
4. Add a first web-app scaffold and repeatable build/test runner.
5. Add a constrained runtime and preview lifecycle.
6. Add iterative error diagnosis and repair using test output.
7. Add downloadable project delivery and deployment handoff.
8. Connect the local XYFUSS coding model as a proposal provider; retain verification and approval gates.
9. Expand supported stacks only when each has a reproducible test and runtime profile.

## Implementation progress

- [x] Step 1 foundation: isolated User-Build project workspace manager, unique project IDs, per-project metadata, customer-scoped list/read operations, archive without deletion, audit events, and kernel service registration.
- [x] Project Intake and structured project blueprints: owner-scoped, validated project brief, requirements, acceptance criteria, milestones, constraints, audit event, and kernel registration. Planning only; no source generation or execution.
- [x] Safe multi-file change engine with rollback: owner-scoped create/update/delete operations, relative-path and symlink checks, bounded file/change sizes, expected-hash checks for update/delete, rollback on application failure, audit events, and kernel registration.
- [x] First static web-app scaffold and repeatable static verification: HTML/CSS/JavaScript/README generation, structural checks, and file-hash evidence. Browser and runtime tests remain outstanding.
- [x] Local static preview lifecycle: owner-scoped, loopback-only server for a whitelist of verified static assets, bounded lifetime, process stop/cleanup, and audit events. This is not an OS/container sandbox and does not run project code.
- [x] Docker-backed project command runner: owner-scoped workspace, digest-pinned local image, no image pulls, no network, read-only container rootfs, non-root UID/GID, dropped capabilities, no-new-privileges, memory/CPU/PID limits, bounded execution time and captured logs. Requires deployment configuration and a rootless daemon or VM for stronger isolation.
- [ ] Iterative diagnosis and repair.
- [ ] Downloadable delivery and deployment handoff.

The workspace manager provisions directories only. Project Intake stores a validated, owner-scoped blueprint in each active project workspace. MultiFileChangeEngine applies bounded, owner-scoped file operations with path/symlink checks and rollback. WebAppScaffoldBuilder creates a deterministic static starter web app, and ProjectVerificationEngine performs repeatable static checks and records file hashes. ProjectPreviewRuntime can serve a whitelist of verified static assets from a staging directory using Python's standard HTTP server bound to 127.0.0.1, with a bounded lifetime and owner-scoped stop operation. It does not execute project-supplied code and is not an OS/container sandbox; it has no enforceable CPU/memory quotas or filesystem/process/network isolation boundary. It is intended for local development only, not public hosting. These services do not authenticate customer identities themselves; callers must pass a customer ID established by the authenticated application layer. Browser-rendered interaction tests, arbitrary application execution, production preview hosting, and deployment remain unimplemented.

The isolated runner requires Docker and a locally available image pinned by digest in `XYFUSS_SANDBOX_IMAGE`; it never pulls images automatically. It runs as the XYFUSS host user's non-root UID/GID so private project permissions remain usable. The project workspace is the only host path mounted into the container, read-write for build outputs; container rootfs is read-only, networking is disabled, capabilities are dropped, `no-new-privileges` is set, and memory/CPU/PID/time/output limits are applied. For stronger host protection, deploy with a rootless container daemon or dedicated VM. This is defense in depth, not a claim that containers eliminate kernel escape risk. The service is registered but remains unavailable until Docker and the pinned image are configured.

The repository still does **not** provide the complete Replit-like user experience: no general multi-file app builder, isolated customer runtime, live preview service, or production deployment platform is claimed. This document distinguishes implemented foundations from planned capabilities.
