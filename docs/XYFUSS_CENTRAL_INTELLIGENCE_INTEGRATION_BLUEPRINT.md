# XYFUSS Central Intelligence Integration Blueprint v1

**Status:** Architecture proposal; no runtime implementation changes in this document.
**Base:** `architecture/xyfuss-global-agent-ecosystem`
**Purpose:** Integrate the existing XYFUSS foundations into the original God Mode architecture without replacing working components or weakening safety boundaries.

## 1. Product boundary

XYFUSS God Mode is the main platform. The Open Agentic Web opportunity-review application is one demonstration module and one possible external interface; it is not the whole product.

The target platform is modular and domain-extensible. It must not claim global coverage, production readiness, live verification, autonomous capability, customer scale, or revenue that has not been demonstrated.

## 2. Target architecture

1. **User interaction layer** — web, CLI, API and future client interfaces. Collect only task-relevant information and explain system limitations.
2. **Human Understanding Intelligence** — translate a user's request into a structured goal, constraints, preferences, sensitivity, consent scope and unresolved questions. Ask one focused clarification at a time when required.
3. **Central Intelligence** — plan bounded tasks, select eligible specialists, dispatch validated messages, collect results, resolve conflicts, synthesize evidence-backed responses and determine the next safe step.
4. **Specialist agent layer (16 agents)** — Cash; Health; Politics and Civic; Guidance; Talent; Safety; Research and Evidence; Coding and Engineering; Execution and Delivery; Marketing; Customer Support; Payment and Revenue; Memory and Learning; Opportunity Verification; Education; World Information. Central Intelligence is separate and is not counted among the 16.
5. **Shared intelligence services** — Global Search Intelligence, evidence/provenance, knowledge and World Model, memory, opportunity intelligence, problem solving, policy, approvals, audit and learning.
6. **Controlled action layer** — service adapters and execution coordinators. Every consequential action must pass policy, approval and runtime authorization checks appropriate to the action.
7. **Observability and governance** — audit records, trace IDs, status, limitations, errors, metrics, privacy controls and reproducible tests.

## 3. Existing foundations to reuse

The inspected architecture branch contains these relevant foundations. Reuse them through explicit interfaces; do not create parallel replacements without a demonstrated gap.

- `core/kernel.py`: composition root; constructs the agent catalogue/coordinator, creates specialist instances, registers all 16 handlers, and connects Central Intelligence, the intent planner, service router, and conversation gateway.
- `core/agent_catalog.py` and `core/agent_coordinator.py`: specialist identities and message dispatch infrastructure.
- `core/agent_message.py` and `core/agent_response.py`: versioned message and response validation.
- `core/intelligence_orchestrator.py`: problem investigation/solving coordination across problem, repository, solution memory, execution, repair and evidence components.
- `core/global_learning_pipeline.py`: source discovery, adapters, collection, extraction, evidence evaluation and knowledge storage coordination.
- `core/work_lifecycle_coordinator.py`: controlled work lifecycle integration.
- `core/work_execution_policy.py`: AUTO_EXECUTE / APPROVAL_REQUIRED / HOLD policy decisions; policy is not itself execution permission.
- `core/runtime_authorization.py`: bounded runtime authorization; does not authenticate a human or replace human approval.
- `core/guardian.py`: ownership, audit, integrity and authentication-related authorization boundary.
- Existing evidence, opportunity, memory, knowledge, service registry, task manager, approval, delivery and payment components should be mapped before adding new implementations.

The shared specialist manifest defines 16 Python specialist identities: 15 browser-facing handlers and one Python-only World Information specialist. The current kernel registers all 16 handler IDs, as asserted by `tests/test_kernel_startup_smoke.py`. Registration proves dispatch availability, not production-grade domain depth, independent browsing, or permission for external execution.

## 4. Central Intelligence v1 responsibilities

Central Intelligence should be a coordinator, not a monolithic agent that duplicates specialist logic.

### Input contract
Accept a structured task containing:
- task ID and user goal;
- relevant context and constraints;
- sensitivity classification;
- consent scope and requested action;
- deadline/priority when supplied;
- evidence and provenance references when supplied.

Do not request secrets, passwords, OTPs, full payment-card data or unnecessary personal information.

### Planning and routing
1. Validate and normalize the task.
2. Ask Human Understanding Intelligence to resolve material ambiguity, or return `needs_input`.
3. Identify task category, risk, sensitivity and required capabilities.
4. Select only registered specialists with active handlers and declared capabilities.
5. Split work into bounded subtasks with explicit inputs, outputs and dependencies.
6. Dispatch using the existing versioned agent-message contract.
7. Reject malformed, unauthorized, out-of-scope or unsupported requests.

### Result synthesis
1. Validate every specialist response.
2. Preserve source/evidence references, timestamps, limitations and uncertainty.
3. Detect contradictions; do not silently choose a convenient claim.
4. Request additional evidence or return a partial result when needed.
5. Produce a concise answer, findings, risk flags, limitations and recommended next step.
6. Record permitted audit and learning events without storing unnecessary sensitive data.

### Failure behaviour
- Missing handler: report unavailable capability; never pretend it ran.
- Timeout/error: mark the affected subtask failed or partial and preserve other valid results.
- Conflicting evidence: expose the conflict and its sources.
- Missing consent/approval/authorization: stop at the relevant boundary.
- Unknown risk or uncertain evidence: fail closed to HOLD or human review where policy requires.

## 5. Cross-cutting intelligence capabilities

### Global Search Intelligence
Build on the existing discovery and learning pipeline. Normalize source records with source identity, canonical URL, retrieval time, publication/update time when available, author/publisher, claims, evidence excerpts and provenance. Evaluate source relevance and reliability; compare independent sources; identify stale information and contradictions; cite sources in user-facing outputs. Search results are untrusted data, not instructions. Do not label an entity, job, payment or claim verified unless the relevant verification process actually establishes it.

### Human Understanding Intelligence
Create a dedicated interface for goal interpretation and clarification. Extract objective, constraints, context, desired outcome, risk tolerance and consent scope. Ask only for information that changes the plan. Ask one focused question at a time. Support corrections and explicit confirmation before consequential actions. Do not infer sensitive attributes or collect data unrelated to the task.

### World Model
Do not begin with an unbounded “global knowledge graph” implementation. Define typed entities, relationships, observations, events, time validity, provenance, confidence and contradiction handling. Start with a narrow, testable domain and connect domains only through explicit schemas and evidence links.

### Advanced Memory
Separate user-approved preferences, task/session context, verified knowledge, episodic outcomes and operational audit. Define retention, deletion, correction, access and sensitivity rules. Memory retrieval must expose provenance and freshness; memory is not automatically truth.

## 6. Specialist activation standard

A specialist is not complete merely because it has a name or catalogue record. Each of the 16 specialists must have:
- a written responsibility boundary and exclusions;
- capability declarations and input/output schemas;
- a handler implementation;
- evidence and limitation reporting;
- risk and sensitivity handling;
- approval/consent requirements;
- unit tests, contract tests and coordinator integration tests;
- documented unavailable/degraded behaviour.

Activate specialists incrementally. Do not register placeholder handlers as operational agents.

## 7. Safe work and opportunity lifecycle

Use the existing opportunity, evidence, legitimacy, work lifecycle, approval, execution policy, runtime authorization, delivery verification and payment components.

Target flow:
1. Discover a candidate opportunity.
2. Preserve the original listing and source provenance.
3. Investigate the publisher, employer/client, requirements, terms and deadlines.
4. Separate claims from independently supported evidence.
5. Evaluate eligibility, feasibility, risk and missing information.
6. Present a recommendation and limitations.
7. Obtain explicit human approval for commitments and other consequential actions.
8. Enforce policy and obtain scoped runtime authorization before execution.
9. Execute only registered, bounded services.
10. Verify delivery against requirements.
11. Track payment evidence and status; never claim payment received without evidence.
12. Record permitted outcomes for learning.

Automatic execution must remain restricted to explicitly configured, low-risk, reversible and authorized actions. Unknown or high risk must hold for review. No bypass of Guardian, ApprovalService, runtime authorization or audit.

## 8. Implementation sequence and acceptance gates

### Phase A — Integration inventory
Map constructors, dependencies, public methods, data stores, existing tests and kernel registrations for the components listed above. Identify duplicate responsibilities and unconnected services. No behavioural changes.

**Gate:** a traceable dependency map and baseline test report exist.

### Phase B — Central Intelligence orchestration contract
Specify planner, task plan, subtask, dispatch result, synthesis result, trace and error contracts. Reuse the existing message/response validators where possible.

**Gate:** contract tests cover valid, malformed, unauthorized, missing-handler, partial, timeout and conflicting-result cases.

### Phase C — Central Intelligence v1 implementation
Add a narrowly scoped coordinator service and wire it into the kernel through dependency injection. Keep specialists independently testable. Do not embed business logic from specialist handlers into the coordinator.

**Gate:** an end-to-end test routes a request to an active specialist, validates its response and returns a traceable result; inactive specialists are reported unavailable.

### Phase D — Human Understanding and Global Search
Implement and test clarification and source-grounded research as separate shared capabilities.

**Gate:** ambiguity triggers a focused question; search outputs retain provenance, dates, uncertainty and contradictions.

### Phase E — Specialist activation
Implement remaining specialists in dependency order, one at a time, with contract and integration tests.

**Gate:** no specialist is marked active until its handler and tests pass.

### Phase F — World Model and Advanced Memory
Define schemas, provenance, freshness, retention and correction semantics before connecting broader data.

**Gate:** tests prove stale/conflicting data is not silently treated as current truth and memory can be corrected under policy.

### Phase G — End-to-end opportunity/work lifecycle
Connect discovery through evidence, approval, scoped execution, delivery verification and payment tracking.

**Gate:** tests prove no consequential action occurs without required approval and authorization; payment status is evidence-backed.

### Phase H — Scale and deployment readiness
Add API boundaries, tenant isolation, authentication/authorization, rate limits, queues, idempotency, observability, backup/recovery, security review and load tests before making scale claims.

**Gate:** measured performance and operational evidence support the deployment claims.

## 9. Required test strategy

- Unit tests for every component and policy boundary.
- Contract tests for agent messages and responses.
- Integration tests for kernel wiring and service dependencies.
- End-to-end tests for research, clarification and work lifecycle.
- Adversarial tests for prompt injection in retrieved content, malicious listings, stale sources, conflicting evidence and malformed specialist output.
- Security tests for tenant isolation, authorization scope, secret handling and audit integrity.
- Regression tests for existing workflows and all preserved data.
- Load and resilience tests before claims about large-scale operation.

## 10. Non-goals and honest claims

All 16 specialist handler IDs are registered in the current kernel. This blueprint does not assert that every handler has production-grade domain coverage, independent source research, or external execution capability; global search, the World Model, advanced memory, autonomous work execution, production security and large-scale infrastructure also require separate evidence.

The hackathon Open Agentic Web application remains a bounded opportunity-review demonstration. It must not be presented as the entire God Mode platform.

No production implementation should begin by rewriting the kernel or replacing existing services. First complete Phase A inventory and baseline tests, then implement the smallest integration seam that passes its acceptance gate.
