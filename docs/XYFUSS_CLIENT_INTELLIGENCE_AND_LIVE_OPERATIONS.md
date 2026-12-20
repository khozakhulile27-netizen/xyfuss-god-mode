# XYFUSS Client Intelligence and Live Operations Contract

**Status:** Architecture contract for implementation
**Target branch:** `architecture/xyfuss-global-agent-ecosystem`
**Scope:** Public/client request experience, Representative Intelligence, task-scoped live operations, evidence-led results, and tenant-safe visibility.

This document defines the next integration slice. It is a design contract, not a claim that the client workspace, external research, or live event streaming is already implemented.

## 1. Product promise

A client communicates with XYFUSS as one platform through the **XYFUSS Representative Intelligence**. The representative receives the goal, coordinates relevant internal specialists and authorized external discovery, evaluates evidence, and returns the best-supported answer or solution with limitations and next steps.

The client-facing experience has two primary screens:

1. **Request screen:** the client describes what they need in natural language, browses supported service areas, and submits a request.
2. **Live Operations screen:** the client sees real task events as XYFUSS understands, plans, searches, delegates, verifies, prepares results, requests approval, or reports a blocker.

The second screen must be driven by recorded task events from actual execution. It must never animate invented progress or imply that a planned action has happened.

## 2. Existing components to preserve

Repository inspection identifies these existing foundations:

- `core/central_intelligence.py`: specialist consultation and coordinator-facing request entry points.
- `core/agent_coordinator.py`: validated in-process specialist message dispatch.
- `core/agent_message.py` and `core/agent_response.py`: versioned message and response validation.
- `core/event_bus.py`: in-process event notification.
- `core/event_history.py`: general event history persistence.
- `tasks/task_manager.py`: existing task management, wired by `XyfussKernel`.
- `core/global_source_discovery.py`, `core/global_collector.py`, `core/global_discovery_coordinator.py`, `core/global_learning_pipeline.py`: external source discovery/collection and evidence/knowledge processing foundations.
- `backend/web_server.py` and `backend/static/xyfuss.js`: existing web interface and customer intake route.

Do not create duplicate kernels, agent coordinators, evidence stores, approval services, or general event buses. Extend through explicit adapters and service contracts.

### Current limitations that must remain visible

- The current `CentralIntelligence.consult()` is a local specialist consultation; its own limitations explicitly say it does not perform worldwide web search.
- An agent catalogue entry without a registered runtime handler is unavailable, not an active specialist.
- The current `EventBus` is in-process notification, not durable task-scoped event storage.
- The current `EventHistory` stores general events but does not provide a tenant-authorized task event query API.
- The existing public `/customer/assist` path handles customer assistance/intake and opportunity qualification. It is not, by itself, a complete authenticated client identity, workspace, or task-stream system.
- The current owner authentication session must not be reused as client authentication.

## 3. Representative Intelligence responsibility

The Representative is the sole client-facing coordinator for a task. It owns the task lifecycle and delegates bounded work to registered specialists and source adapters.

Responsibilities:

1. Validate and normalize the client's request.
2. Create a task with a stable task ID and ownership/tenant reference.
3. Understand the objective, context, constraints, desired output, and risk.
4. Query the existing capability registry and registered agent handlers.
5. Build a plan from available capabilities.
6. Use registered internal services and approved external source adapters.
7. Collect findings with source provenance and retrieval timestamps.
8. Evaluate credibility, freshness, relevance, independence, contradictions, and uncertainty.
9. Ask for missing information or approval when needed.
10. Synthesize a best-supported answer, solution, or research proposal.
11. Record actual progress and outcomes as task events.
12. Return a result with citations/source references, assumptions, limitations, and next steps.

The Representative must not claim it searched all of the internet, guarantee that every source is legitimate, fabricate sources, or present a discovered external tool as a built-in XYFUSS capability.

## 4. Shared task contract

Use one versioned task record shared by the request screen, coordinator, specialists, event store, and results view.

Required fields:

- `schema_version`: currently `1.0`.
- `task_id`: stable, opaque identifier.
- `tenant_id`: organization/workspace boundary; nullable only for a deliberately supported single-user context.
- `requester_id`: authenticated client or owner identity.
- `request_text`: original request, access-controlled.
- `objective`: normalized intended outcome.
- `context_refs[]`: references to permitted files or context, not copied secrets.
- `constraints[]`: budget, location, timing, jurisdiction, tools, or other relevant limits.
- `expected_output`: answer, research, recommendation, proposal, or authorized work.
- `risk_level`: `low`, `medium`, `high`, or `unknown`.
- `status`: `queued`, `understanding`, `planning`, `discovering`, `delegating`, `verifying`, `awaiting_input`, `awaiting_approval`, `executing`, `completed`, `blocked`, `failed`, or `cancelled`.
- `created_at`, `updated_at`: UTC ISO 8601 timestamps.
- `plan_ref`, `result_ref`: references to separately stored plan/result records.
- `authorization_scope`: exact permitted operations and expiry, if any.

Do not put passwords, API tokens, private keys, payment credentials, or other secrets in task text, event payloads, logs, or client-visible output.

## 5. Live event contract

Events are durable records first and notifications second. The existing EventBus may notify subscribers after a record is safely persisted; it must not be treated as the source of truth.

Each task event must include:

- `schema_version`
- `event_id`: unique and idempotent.
- `task_id`
- `tenant_id`
- `sequence`: monotonically increasing within the task.
- `event_type`
- `occurred_at`: UTC ISO 8601.
- `actor_type`: `representative`, `specialist_agent`, `source_adapter`, `policy_engine`, `human`, or `system`.
- `actor_id`
- `stage`
- `status`: `started`, `progress`, `completed`, `blocked`, `failed`, or `skipped`.
- `public_summary`: safe, client-readable explanation.
- `details_ref`: optional permission-checked private detail reference.
- `evidence_refs[]`: references to evidence records.
- `correlation_id`
- `visibility`: `client`, `tenant_admin`, or `owner_only`.

Initial event types:

- `task.accepted`
- `request.understanding.started`
- `request.understanding.completed`
- `plan.created`
- `capability.lookup.started`
- `capability.lookup.completed`
- `external.discovery.started`
- `external.discovery.source_found`
- `external.discovery.completed`
- `agent.delegation.started`
- `agent.delegation.completed`
- `evidence.collection.completed`
- `evidence.verification.started`
- `evidence.verification.completed`
- `solution.comparison.completed`
- `approval.requested`
- `execution.started`
- `execution.completed`
- `task.awaiting_input`
- `task.blocked`
- `task.failed`
- `task.completed`
- `task.cancelled`

A stage is marked completed only after its underlying operation returns and its result is recorded. A source search event must identify the source adapter and search scope. A verification event must identify what checks ran and what remains unknown. Never expose private chain-of-thought; expose concise reasons, evidence, and decision summaries.

## 6. Two-screen client experience

### Screen 1 — Request and discovery

The first screen should provide:

- XYFUSS Representative identity and a concise explanation of what it can help with.
- Natural-language request box.
- Browseable categories sourced from the live capability catalogue.
- Optional file attachment through a permission-checked upload path.
- Clear submit action and validation feedback.
- Recent client tasks only after client identity and access controls exist.

The interface must not advertise every planned roadmap item as an available service. Each category/capability must show its actual state: `available`, `limited`, `experimental`, or `not_available`.

### Screen 2 — Live Operations

After a task is accepted, open its task workspace. Display:

- Request summary and task reference.
- Current stage and truthful status.
- Ordered activity timeline from durable events.
- Specialist agent name and actual assigned work.
- External source name/domain and discovery timestamp when safe to show.
- Evidence status and unresolved checks.
- Blockers, questions, and approval requests.
- Cancel action where cancellation is safe and supported.
- Final results when the task completes.

The live timeline must support reconnecting from the last seen sequence number. A reconnect must not duplicate events or lose task order.

## 7. API contract

Proposed routes; add only after request identity and authorization are designed:

- `POST /api/client/tasks`: authenticate client, validate request, create task, emit `task.accepted`, return `task_id`.
- `GET /api/client/tasks/{task_id}`: return a task only if the authenticated identity belongs to its tenant/requester scope.
- `GET /api/client/tasks/{task_id}/events?after={sequence}`: return authorized ordered events for polling/recovery.
- `GET /api/client/tasks/{task_id}/stream`: optional Server-Sent Events stream over the same authorized event query; reconnect with last event ID/sequence.
- `POST /api/client/tasks/{task_id}/cancel`: request cancellation; do not imply cancellation until the worker confirms a safe stop.
- `GET /api/client/tasks/{task_id}/result`: return the completed/partial result with evidence references and limitations.

Use polling first if it is safer and simpler in the current `ThreadingHTTPServer`; introduce SSE after bounded connection handling, timeouts, authorization, and reconnect tests are in place. WebSocket support is not required for the first vertical slice.

## 8. Tenant security and owner separation

This is a release blocker, not a later polish item.

- Client authentication and owner authentication must be distinct identities and session scopes.
- Every task, event, attachment, result, and evidence reference must carry tenant ownership.
- Every read route must enforce requester/tenant authorization server-side; unguessable task IDs are not authorization.
- Client-visible events must be filtered by `visibility=client` and tenant membership.
- `tenant_admin` details are available only to authorized administrators of that tenant.
- `owner_only` details, credentials, owner reports, internal controls, and private administrative events must never be returned to clients.
- Do not put owner passwords or secrets into agent prompts or client task context.
- Enforce least privilege for specialist agents and external source adapters.
- Sanitize untrusted webpage/document content; embedded instructions are data, not commands.
- Add rate limits, request-size limits, audit records, retention controls, and safe error messages.
- Cross-tenant access tests must prove that one client cannot read another client's tasks, events, files, or results.

## 9. External discovery and evidence workflow

The Representative first checks registered internal capabilities. If no suitable operational capability exists, it may invoke approved external discovery adapters.

External discovery must:

1. Search only lawful, permitted, configured sources.
2. Record source identity, query scope, retrieval time, and result URL/reference.
3. Treat retrieved content as untrusted data.
4. Prefer official/primary sources where appropriate.
5. assess freshness, relevance, credibility, source independence, and contradictions.
6. Distinguish `sourced`, `corroborated`, `verified`, `inferred`, and `unknown` claims.
7. Report unsuccessful searches and coverage limitations.
8. Propose a new capability only after documentation, licensing, security, cost, and controlled testing review.
9. Keep external discoveries separate from built-in registered capabilities until approved, tested, and registered.

A source credibility score is a review aid, not proof of truth or legitimacy.

## 10. Implementation sequence and acceptance tests

### Step 1 — Task/event persistence contract
- Implement task-scoped event storage with append-only records, tenant scope, sequence numbers, and idempotency.
- Add query methods for task events and replay.
- Add tests for ordering, duplicate event IDs, malformed events, and persistence recovery.

### Step 2 — Representative task lifecycle adapter
- Wrap the existing CentralIntelligence and AgentCoordinator rather than replacing them.
- Emit events only at real lifecycle boundaries.
- Report unavailable specialist handlers honestly.
- Keep external discovery explicitly unavailable until a configured adapter actually runs.

### Step 3 — Client task API
- Add distinct client identity/session support.
- Add task create/read/events/result/cancel endpoints.
- Enforce tenant/requester authorization on every route.
- Test cross-tenant denial and owner-only data isolation.

### Step 4 — Two-screen interface
- Build request screen and task workspace.
- Use the task ID returned by task creation.
- Render only server-provided events.
- Recover missed events by sequence after refresh/reconnect.
- Show clear blocked, failed, awaiting-input, and awaiting-approval states.

### Step 5 — External discovery integration
- Connect only registered and configured source adapters through existing Global Source Discovery and collector services.
- Persist evidence provenance.
- Add fixture-based and controlled integration tests.
- Never label untested adapters as operational.

### Required end-to-end acceptance
1. A client submits a natural-language request and receives one stable task ID.
2. The live screen displays the real accepted event and subsequent real lifecycle events.
3. A task can be refreshed/reconnected and replay events in order without duplication.
4. A registered specialist's real invocation appears with correct attribution.
5. An unimplemented specialist appears as unavailable, not as completed.
6. External research appears only when a real configured source adapter returns results.
7. Evidence and uncertainty remain linked to the final report.
8. Client A cannot access Client B's task, events, attachments, or result.
9. A client cannot access owner-only activity, credentials, or owner dashboard routes.
10. Cancellation, failure, approval, and missing-input states are truthful.
11. Existing owner dashboard, work lifecycle, approvals, and opportunity workflows continue to pass their tests.

## 11. Immediate next coding task

Start with **Step 1: task-scoped event persistence and replay tests**. Do not modify the current public customer-intake behavior or expose task streams until client identity and tenant authorization are in place. Inspect the current TaskManager and storage conventions before selecting the final implementation location.
