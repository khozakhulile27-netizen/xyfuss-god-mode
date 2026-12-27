# XYFUSS Evolution Architect

## Purpose

The Evolution Architect gives XYFUSS a repeatable way to inspect its own repository, identify potential capability gaps, explain why they matter, and prepare a development plan.

It reuses the existing `RepositoryIntelligence` and `ProjectUnderstandingEngine`. It does not create a second repository scanner or a duplicate agent registry.

## Try it

Start the normal kernel:

```bash
python xyfuss_kernel.py
```

At the `Xyfuss>` prompt:

```text
evolution status
evolution assess
evolution build plan
evolution build status
evolution build propose
evolution build decide
evolution build execute
```

The assessment reports:
- a repository snapshot,
- evidence observed for each recommendation,
- priority and reason,
- a proposed next engineering step,
- existing XYFUSS services intended for reuse,
- limitations and uncertainty.

Recommendation IDs depend on the repository state. Run `evolution assess` first and use an ID that appears in that report.

The build commands form a guarded sequence:
1. `evolution build propose` asks the configured provider for a patch against a project inside `data/runtime_workspace`.
2. `evolution build decide` records an explicit accept or decline using the approval token.
3. `evolution build execute` delegates the approved patch to the controlled coding executor.
4. `evolution build status` reports whether a provider is connected and how many proposals are pending.

The kernel can connect an OpenAI-compatible coding model through environment variables. It uses the standard Chat Completions endpoint by default and does not require an additional Python package:

```bash
export OPENAI_API_KEY="your-api-key"
export XYFUSS_CODING_MODEL="your-supported-coding-model"
# Optional: for a compatible gateway or self-hosted endpoint
export XYFUSS_CODING_API_URL="https://your-provider.example/v1/chat/completions"
python xyfuss_kernel.py
```

Keep API keys in your local environment or a secrets manager; never commit them to the repository. `XYFUSS_CODING_MODEL` must name a model enabled for the configured API account. The provider sends the current recommendation and repository snapshot and requests one structured text patch. It does not edit files or run commands. The coordinator validates the proposal and the normal human-approval and verification steps still apply.

If either `OPENAI_API_KEY` (or `XYFUSS_CODING_API_KEY`) or `XYFUSS_CODING_MODEL` is absent, the provider remains disconnected and `evolution build propose` returns `PROVIDER_UNAVAILABLE`.

## Current implementation boundary

Version 0.2.0 adds an approval-gated controlled patch execution path:
- EvolutionBuildCoordinator is registered in the kernel.
- It binds a proposed exact text change to a current recommendation.
- It restricts the project to the configured runtime workspace.
- It rejects symlink targets, path traversal, unsafe test paths, and stale or ambiguous source text.
- The current executor is limited to Python source files because its file-level check uses Python compilation.
- It requests scoped human approval through the existing ApprovalService.
- After approval, it delegates to the existing CodingWorkExecutor.
- It can call a registered `coding_proposal_provider` service implementing `propose_change(context)`; provider output is validated and still requires human approval.
- The executor uses the existing ProblemSolver repair approval, backup, compile, tests, evidence evaluation and verified-learning path.

No coding proposal provider is currently registered, so automatic patch generation is not active. The coordinator can accept an exact proposed patch or call a future registered provider. It also does not:
- research the live web for emerging technologies,
- write or delete source files without an approved proposal,
- run arbitrary shell commands,
- create branches or commits,
- autonomously merge or deploy changes,
- claim that a recommendation is solved without verification.

A proposal is not an execution. An accepted approval is scoped to one target and one proposed change. A completed edit is not considered verified until the executor's verification and evidence checks finish.

## Intended autonomous development loop

The full target architecture is:

1. **Observe** — inspect repository, tests, architecture, runtime evidence and capability registry.
2. **Diagnose** — compare observed capabilities with XYFUSS's declared goals and identify evidence-backed gaps.
3. **Research** — retrieve current technical sources and record provenance, version and date.
4. **Design** — produce a bounded change proposal, acceptance criteria and rollback plan.
5. **Construct** — use an isolated workspace/branch and a constrained coding executor.
6. **Verify** — run targeted tests, full regression tests, security checks and compatibility checks.
7. **Review** — generate a diff and evidence report; require human approval for protected-branch merges, deployment, spending, secret access and irreversible actions.
8. **Learn** — record only outcomes supported by verification evidence and compare later assessments.

The next implementation milestone is to register a real coding-proposal provider and add isolated branch/worktree management plus a reviewable patch artifact. The provider must be configured by the project owner; this repository currently has no active code-generation provider. Autonomous code generation must not bypass existing approval, runtime-path, authentication, backup or audit safeguards.

## Trust rule

A recommendation is a hypothesis until investigated. A generated patch is not a successful capability until tests and acceptance criteria pass. A passing test suite is not proof of market demand, security certification or production readiness.
