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
evolution build-plan capability-benchmark
```

The assessment reports:
- a repository snapshot,
- evidence observed for each recommendation,
- priority and reason,
- a proposed next engineering step,
- existing XYFUSS services intended for reuse,
- limitations and uncertainty.

Recommendation IDs depend on the repository state. Run `evolution assess` first and use an ID that appears in that report.

## Current implementation boundary

Version 0.1.0 is a read-only assessment and planning milestone. It does not yet:
- research the live web for emerging technologies,
- invoke an LLM coding agent,
- write or delete source files,
- run arbitrary shell commands,
- create branches or commits,
- autonomously merge or deploy changes,
- claim that a recommendation is solved without verification.

A build plan is a plan, not an executed build.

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

The next implementation milestone is to connect the plan to XYFUSS's existing controlled coding/execution services, with isolated workspaces and test evidence. Autonomous code generation must not bypass existing approval, runtime-path, authentication, backup or audit safeguards.

## Trust rule

A recommendation is a hypothesis until investigated. A generated patch is not a successful capability until tests and acceptance criteria pass. A passing test suite is not proof of market demand, security certification or production readiness.
