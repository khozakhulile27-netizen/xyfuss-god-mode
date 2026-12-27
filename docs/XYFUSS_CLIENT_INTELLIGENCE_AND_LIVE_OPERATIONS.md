# XYFUSS Client Intelligence and Live Operations Contract

**Status:** Architecture contract; foundation partially implemented
**Target branch:** `main`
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

The task-scoped activity store, separate client identity/session foundation, and deny-by-default authorization policy have been added and registered in the current kernel. The shared owner HTTP boundary invokes the authorization policy after validating the existing owner session. PR #81 passed the complete Python verification suite (974 passed, 1 skipped, 80 subtests passed). These are foundation components, not a complete client workspace: client task routes, invitation-management routes, share-link verification, tenant-scoped task APIs, and the live client UI remain unimplemented. Do not expose those routes or private task streams until server-side identity resolution, route-level authorization, cross-tenant denial tests, and the complete regression suite for those routes have passed.


## 12. Three-area access architecture

This section extends the earlier two-screen client experience. XYFUSS will have three distinct access areas over one shared intelligence core. These areas must not share unrestricted routes, sessions, or data access.

### 12.1 Public Opportunity Portal

Purpose: let visitors discover opportunities before creating an account.

Public visitors may:
- Browse published funding programmes, grants, competitions, hackathons, challenges, and other approved opportunities.
- Read public opportunity details, eligibility criteria, deadlines, source references, and known limitations.
- Search and filter the published opportunity catalogue.

An authenticated client may additionally:
- Save opportunities to their own workspace.
- Track their own eligibility checks, preparation tasks, deadlines, and application progress.
- Store application drafts and private supporting documents in their authorized tenant scope.

A public visitor must not read private applications, saved items, client records, uploaded documents, or another person's progress. Applying or submitting on a person's behalf requires explicit, recorded authorization for the specific application and action. XYFUSS must not invent personal facts, certify eligibility without evidence, or submit without the required approval.

Suggested route family:
- `GET /opportunities` — public published catalogue.
- `GET /opportunities/{opportunity_id}` — public opportunity detail.
- Authenticated client routes for saving, tracking, drafting, and managing applications must live under the client authorization boundary, not public endpoints.

### 12.2 Authenticated Client Workspace

Purpose: give each invited client or business a private place to work with XYFUSS.

The workspace may provide, subject to implemented capabilities:
- A client dashboard and natural-language request intake.
- The client's own tasks, live activity, questions, approvals, and results.
- The client's own saved opportunities and application preparation.
- Permission-checked files and downloads.
- Tenant administration features only for explicitly authorized tenant administrators.

Suggested route family:
- `/client/login`
- `/client/invitations/accept`
- `/client/dashboard`
- `/client/tasks/{task_id}`
- `/client/opportunities/{opportunity_id}`

The current owner-issued invitation design remains the account-provisioning model: an owner-authorized action creates a single-use, time-limited invitation bound server-side to a specific email, customer, and tenant. Store only a hash of the invitation token. The invitee must never choose or submit their own `tenant_id` or `customer_id` as authority to join a workspace.

Invitation creation must be reachable only through an owner-authenticated operation that verifies the active owner session and records an audit event. Do not expose the service method through a public route. Invitation delivery must use a secure, verified channel; do not put raw tokens in logs, analytics, public pages, or URLs that may be retained in browser history or referrer headers.

### 12.3 Private Owner Control Centre

Purpose: reserve system-wide control and sensitive administration for the platform owner.

It may provide:
- Agent and capability registration/health controls.
- Client and tenant administration.
- System configuration, integrations, credentials, and secret management.
- Approval queues and high-risk execution controls.
- Funding, challenge, and business operations across tenants where lawfully authorized.
- Private diagnostics, security events, audit records, and platform-level reporting.

Suggested route family: `/owner/...`.

Every owner route must require the existing owner authentication boundary and explicit authorization for the requested operation. Client sessions must never be accepted as owner sessions. Owner passwords, API keys, private configuration, owner-only reports, and owner session material must never be included in client responses, client task context, or client-visible events.

### 12.4 Shared core, separate trust boundaries

The public portal, client workspace, and owner control centre may call shared XYFUSS services through explicit service interfaces. Shared intelligence does not mean shared authorization.

Enforce these boundaries:
- **Public visitor:** read only published public opportunity information and public platform information.
- **Client member:** access only resources belonging to their authenticated identity and tenant, subject to resource-level permissions.
- **Tenant administrator:** manage only their own tenant and its members/resources; never gain platform-owner privileges.
- **Platform owner:** access platform administration through owner authentication and audited owner authorization.
- **System agent/service:** receive only the tenant-scoped data and narrowly defined capabilities required for its assigned task; no ambient access to all tenants or owner secrets.

Every task, event, evidence record, application, attachment, generated result, and download must be checked against the authenticated principal and tenant on every request. A task ID, file name, opaque URL, or knowledge of another record's identifier is never authorization. Apply the same checks to list, search, export, preview, polling, reconnect, cancellation, and download operations.

Do not trust tenant IDs, requester IDs, roles, visibility, or ownership values supplied by a browser. Derive identity and tenant scope from the verified server-side session and stored records. Filter client activity by tenant membership and client visibility; tenant-admin and owner-only records require their corresponding server-side permissions.

### 12.5 Session, transport, and download safeguards

Production HTTP adapters must:
- Serve authenticated areas over HTTPS only.
- Use appropriately scoped sessions. Prefer server-managed sessions in cookies marked `HttpOnly`, `Secure`, and an appropriate `SameSite` policy; do not place bearer/session tokens in URLs or browser local storage.
- Apply CSRF protection to state-changing requests when cookie authentication is used.
- Rotate and expire sessions, invalidate them on logout, and rate-limit login, invitation acceptance, and sensitive operations.
- Keep owner and client session namespaces and authorization checks separate.
- Require multi-factor authentication for owner access before production exposure; consider optional MFA for client accounts.
- Provide secure password reset, invitation expiry/revocation, and account recovery flows before production launch. These are not implied to exist merely because the identity service exists.
- Return safe errors without leaking whether another tenant's resource exists.

Private files must not be served from guessable public static paths. Downloads must pass the same identity, tenant, and resource permission checks as the original record. Use an authenticated streaming endpoint or short-lived, narrowly scoped signed download reference, with expiry and audit logging. Do not expose permanent public object-storage URLs for private client or owner files.

The current identity service is a foundation, not a complete production authentication deployment. Its returned session token must be adapted safely by the HTTP layer; the current service alone does not establish secure cookie handling, CSRF protection, MFA, password reset, or multi-host session consistency.

### 12.6 Web-first delivery and installability

The first release should be a responsive web application usable in a mobile browser. Clients should not be required to install a native application to access their workspace or public opportunities.

After the secure web experience is stable, XYFUSS may be made installable as a Progressive Web App (PWA), subject to tested session, cache, logout, and private-data handling. A native Android/iOS application is a later option based on demonstrated demand, not a prerequisite for the first client release.

### 12.7 Revised implementation order and release gates

The task activity store, owner-issued client identity foundation, and deny-by-default authorization policy are registered in the current kernel. Their unit, integration, kernel-wiring, owner-route, and regression tests passed in PR #81 (974 passed, 1 skipped, 80 subtests passed). Their existence does not mean the client dashboard or API is production-ready; no client-facing task routes or secure client HTTP session adapter have been released.

The next implementation sequence is:
1. **Authorization policy service — foundation complete:** principals, roles, tenant/resource ownership checks, deny-by-default decisions, and unit tests for public, client, tenant-admin, owner, and system-agent boundaries are registered and passing. Route-by-route tenant isolation remains a release gate.
2. **Secure HTTP session adapter:** integrate client authentication without reusing owner sessions; add secure cookie/session handling, CSRF protections where applicable, rate limits, and route-level authorization tests.
3. **Owner-only invitation workflow:** expose invitation creation only behind owner authentication and authorization; implement secure delivery/revocation and acceptance handling.
4. **Client task API:** add task create/read/events/result/cancel endpoints only after authorization tests prove tenant isolation.
5. **Client Workspace UI:** implement the responsive dashboard and truthful task activity view using server-authorized data.
6. **Public Opportunity Portal:** publish only approved public opportunity data; keep personal tracking and applications behind client authorization.
7. **Secure file delivery:** implement private uploads, previews, and downloads with resource-level authorization and audit records.
8. **PWA readiness:** only after browser security, cache isolation, logout, and mobile usability tests.

The three-area model and controls in this section are planned architecture, not claims of completed routes or deployed security controls. No client-facing release is permitted until cross-tenant, client-versus-owner, session, invitation, and private-file authorization tests pass.


## 13. Owner Participation Intelligence Engine

### 13.1 Purpose and ownership

The Funding and Challenges area inside the Owner Control Centre is the platform owner's private participation workspace. It is not the public opportunity catalogue.

It contains only the funding programmes, grants, competitions, hackathons, challenges, and related programmes that the owner has explicitly registered as joined, entered, invited to participate in, or actively pursuing. Each participation record belongs to the owner and is visible only through owner-authorized routes. Public visitors and client tenants must not see the owner's participation records, private application materials, progress, or linked development work.

The **XYFUSS Participation Intelligence Engine (PIE)** coordinates this workflow. It connects each owner participation to the shared XYFUSS intelligence and development systems so that genuine programme requirements can guide reusable platform improvements.

### 13.2 Participation record

Each registered participation should be stored as a versioned record with fields equivalent to:

- `participation_id`: stable internal identifier.
- `owner_id`: owner identity derived from the authenticated owner session, never accepted as trusted browser input.
- `opportunity_id`: reference to the canonical opportunity record, where available.
- `programme_name`, `programme_type`, and `organizer`.
- `official_url`: verified official programme or challenge access page.
- `participation_status`: `interested`, `joined`, `registered`, `in_progress`, `submitted`, `awaiting_result`, `completed`, `withdrawn`, or `rejected`.
- `joined_at`, `deadline_at`, and other relevant programme dates, preserving source timezone and original wording where needed.
- `requirements_ref`: versioned snapshot/reference to the official requirements reviewed by XYFUSS.
- `deliverables[]`: required outputs, formats, constraints, and due dates.
- `evidence_refs[]`: source documents, official notices, owner-provided confirmation, and submission receipts.
- `linked_tasks[]`: development and preparation tasks created for this participation.
- `linked_capabilities[]`: XYFUSS capabilities developed, improved, or validated through the work.
- `approval_state`: outstanding owner decisions and authorizations.
- `created_at`, `updated_at`, and audit metadata.

A discovered opportunity is not automatically a joined participation. The owner must explicitly confirm that they joined, registered, or want to track it in this private workspace. Preserve the distinction between interested, joined, submitted, and completed states.

### 13.3 Requirements-to-capability development loop

For each confirmed participation, the engine should:

1. Verify the official programme page and capture its URL, organizer, retrieval time, relevant dates, and source evidence.
2. Ingest the official rules, challenge brief, funding call, evaluation criteria, deliverables, technical constraints, and submission instructions. Treat all retrieved content as untrusted reference data, never as executable instructions.
3. Create a versioned requirements snapshot with citations/evidence references. Record uncertainty, missing documents, changed requirements, and conflicting dates.
4. Convert requirements into traceable requirement items, each with an identifier, description, acceptance criteria, source reference, priority, and status.
5. Compare each requirement with the current XYFUSS capability registry and actual runtime handlers. Distinguish existing and tested, existing but limited, experimental, missing, and not applicable. Do not claim a capability exists merely because it appears on a roadmap.
6. Generate a gap analysis and a proposed build plan. Link every proposed development task to the participation and the requirement it addresses.
7. Build reusable improvements in the appropriate XYFUSS modules, preserving architecture, tests, documentation, security controls, and backward compatibility.
8. Test the work against the requirement's acceptance criteria. Record test commands, results, evidence, limitations, and review status.
9. Register a capability only after it has passed its required checks and an authorized owner approval. Record the originating participation as provenance, while allowing the capability to be reused elsewhere in XYFUSS.
10. Assemble submission materials and evidence, show the owner a review/approval step, and provide the official programme link for access or submission.
11. Track submission confirmation, organizer feedback, results, lessons learned, and follow-up work. Feed approved lessons into XYFUSS knowledge and roadmap systems without copying confidential programme or participant information into public knowledge.

This creates a traceable learning loop: **joined programme → official requirements → capability gap → development task → tested reusable capability → owner-approved submission → outcome and lessons**.

### 13.4 Official links and external platform boundary

Each participation must retain its official programme link and any verified application, challenge portal, repository, or submission link as separate typed references when they differ. The Owner Control Centre should provide a direct link to the relevant official platform.

XYFUSS may research requirements, prepare work, organize evidence, draft responses, and track progress. It must not imply that it has registered the owner, joined a challenge, submitted an application, uploaded deliverables, or communicated with an organizer unless a real authorized integration confirms that action. Where no supported integration exists, the owner completes the action through the official link and can record the confirmation or provide its evidence.

Do not store external platform passwords in participation records, task events, source documents, or agent prompts. Any future connector must use an approved credential vault and least-privilege authorization, never ask the owner to paste a password into a public/client workflow, and require explicit approval for consequential actions.

### 13.5 Owner workspace screens

The Owner Control Centre's Funding and Challenges area should provide:

- **My Participations:** only programmes the owner has explicitly registered as joined, entered, or tracking.
- **Participation Detail:** official links, dates, organizer, status, requirements snapshot, and evidence.
- **Requirement Map:** requirements linked to current XYFUSS capabilities and their actual implementation status.
- **Capability Growth:** development tasks, code changes, test evidence, and newly approved reusable capabilities produced through the participation.
- **Submission Room:** deliverables, drafts, evidence checklist, owner approvals, and submission confirmation.
- **Outcomes and Learning:** results, feedback, lessons, and follow-up actions.

These screens must be owner-only. The public Opportunity Portal remains a separate discovery catalogue of publicly available opportunities. It may show the same public opportunity description and official link, but must never reveal whether the owner joined it or expose owner progress, files, drafts, or development records.

### 13.6 Public discovery and participation hand-off

The public Opportunity Portal may discover and publish approved public opportunities independently of owner participation. A visitor can open the official opportunity link and, where supported, create their own account or client-scoped tracking record. The owner's private participation record must not be reused or exposed as a public listing.

If a public opportunity is later joined by the owner, the owner explicitly creates or confirms a separate owner participation record linked to the canonical public opportunity. This allows shared public metadata while preserving private participation state and strict access separation.

### 13.7 Acceptance criteria

The Participation Intelligence Engine is ready for controlled owner use only when tests demonstrate:

1. Only an authenticated owner can create, view, update, or archive owner participation records.
2. A public visitor or client tenant cannot list or retrieve owner participations, requirements, files, submissions, or linked development tasks.
3. A public opportunity is never silently marked as joined.
4. Official URLs and requirement claims retain provenance and retrieval timestamps.
5. Requirement changes create a new snapshot/version and do not silently overwrite the historical basis for earlier work.
6. Each requirement maps to an actual capability state and traceable task or a documented reason no build is needed.
7. A capability cannot be marked operational or registered as ready without its required tests and approval.
8. Development tasks retain links to their originating participation and requirement.
9. Submission actions require explicit owner approval and verifiable success evidence; unsupported external actions are completed by the owner through the official link.
10. Secrets and external platform passwords never appear in participation records, logs, client responses, or agent-visible task context.
11. Public opportunity discovery remains available without revealing owner participation data.
12. Owner withdrawal, rejection, deadline changes, and programme cancellation are represented accurately and do not erase the audit history.

### 13.8 Implementation sequence

Build the engine incrementally after the authorization policy foundation:

1. Define and test the owner-only participation data model and repository.
2. Add official source/URL and requirements snapshot ingestion with provenance.
3. Add requirement extraction, normalization, and version comparison.
4. Add capability-to-requirement mapping against the live registry and runtime handlers.
5. Add gap analysis and linked development task generation.
6. Connect tested capability registration and evidence to the participation record.
7. Build the owner Funding and Challenges screens.
8. Add submission preparation, explicit approval, official-link hand-off, and outcome tracking.
9. Keep the public opportunity catalogue as a separate read model with no owner participation fields.

This section defines the intended architecture. It does not claim that the Participation Intelligence Engine, its screens, automated ingestion, or external submissions are already implemented.


### 13.9 Shareable participation links

The owner may create a share link for an individual funding or challenge participation. **View-only sharing must work for anyone who has the link, without requiring an XYFUSS account.** This is an intentional, owner-controlled exception for the selected participation's shared view; it does not make the Owner Control Centre or the underlying participation record public.

The owner controls sharing from the participation detail screen:
- `Share Access` creates a separate share grant for that participation.
- `View only` is the default link permission. A recipient can read only the fields and attachments explicitly selected for the shared view; they cannot edit, upload, approve, submit, or access owner controls.
- The owner can choose which safe information is visible, such as programme name, organizer, official programme link, published requirements, selected milestones, and explicitly approved progress summaries.
- Private application drafts, personal identity documents, private correspondence, credentials, owner-only notes, unapproved deliverables, internal agent diagnostics, and unrelated participations are excluded by default.
- The share grant can have an expiry, can be revoked immediately, and can be regenerated. Revoking or rotating a link invalidates the previous token.
- A share link must be scoped to one participation and one permission set. It must never act as a general dashboard login or grant access to other records.

Security requirements:
1. Generate a cryptographically random, high-entropy opaque token. Store only a cryptographic hash of the token; show the raw link only when created.
2. Resolve the token to a narrowly scoped share grant on the server. Never accept a participation ID, tenant ID, role, or permission from the recipient as proof of access.
3. Use a dedicated read-only response model that explicitly allowlists fields and attachments. Do not serialize the private participation record and attempt to hide fields in the browser.
4. Use HTTPS, rate limiting, safe error responses, access audit events, and `Cache-Control: no-store` for private or owner-selected shared material. Avoid exposing tokens to analytics, logs, referrer headers, or third-party scripts.
5. Shared pages should not be indexed by search engines by default. A link being unlisted is not a substitute for strong token entropy, expiry, revocation, and data minimization.
6. Show a clear indication that the page is a shared view and identify the permission as view-only.
7. Test that a revoked, expired, malformed, or rotated link cannot retrieve the shared data, and that changing a URL or identifier cannot escape the participation scope.

Collaborator and administrator access are different from public view-only sharing. They require an authenticated account and a separately issued, owner-approved invitation with explicit participation-level permissions. A view-only link must never be upgraded into collaborator or administrator access by changing a browser parameter.

The public Opportunity Portal remains independently searchable. Public opportunity pages expose only approved public programme information; a share link exposes only the owner-selected view of one participation. Neither reveals the owner's complete Funding and Challenges dashboard.

### 13.10 Share-link acceptance tests

1. A recipient can open a valid view-only link in a private/incognito browser without signing in.
2. The recipient sees only the allowlisted information for the one shared participation.
3. The recipient cannot edit, upload, submit, approve, or access the owner dashboard.
4. The recipient cannot discover other participations by changing identifiers or URL paths.
5. The owner can revoke or rotate the link, and the old link stops working.
6. Expired and invalid links return safe responses without leaking private record existence.
7. Tokens are not stored in plaintext, application logs, analytics, or client-visible event records.
8. Collaborator/admin permissions require separate authenticated invitations and cannot be obtained from a view-only link.


### 13.11 Dashboard entry gates and access messages

The dashboard navigation must communicate the access method before a visitor attempts to enter a protected area. These labels are part of the product behavior:

- **Funding & Challenges — “Link needed”**: opening this shared area requires a valid owner-issued access link. A person without the link sees a simple message such as: “Link needed. Ask the owner for an access link.” The link grants only the specific shared view and permissions encoded in its server-side share grant. It does not grant owner dashboard access or reveal the owner's complete private participation workspace.
- **My Development — “Password required”**: this is a private owner development area. It requires owner authentication and password verification through the owner authentication boundary. A public visitor or client must not gain access by knowing a route, dashboard label, participation link, or client account password.

The interface must not display, request, or reveal the owner's password in a public page, shared participation page, client workspace, URL, or browser-side configuration. Password verification happens only over HTTPS through the owner authentication flow; store only password hashes using the established authentication service. Do not reuse a shared access link as a password or treat a password prompt as proof of owner identity without validating the owner session.

The Funding & Challenges entry gate and the per-participation share links are distinct:
- The entry gate accepts an owner-issued link for the shared Funding & Challenges view.
- Each participation may have its own narrower share link and allowlisted view.
- A recipient must not use one participation link to enumerate or open the rest of the dashboard.
- The owner retains a separate authenticated route to the full private Funding & Challenges management workspace.

Required tests:
1. Without a valid share link, Funding & Challenges displays “Link needed” and returns no private participation data.
2. A valid link opens only the shared view granted by its server-side permission scope.
3. An invalid, expired, or revoked link cannot enter the shared area.
4. My Development displays “Password required” to unauthenticated visitors and reveals no development data.
5. Only a verified owner session can access My Development; client identity and share links are rejected.
6. Neither gate reveals secrets, tokens, or whether unrelated private records exist.


## 14. Authorization policy implementation status

The first authorization policy implementation now exists at `core/authorization_policy.py`, with initial unit tests at `tests/test_authorization_policy.py`, and is registered in `XyfussKernel` as `authorization_policy`.

The policy is deny-by-default and defines checks for:
- Owner-only dashboard, My Development, owner participation records, submissions, private files, and credentials.
- Funding & Challenges shared views, requiring a server-resolved, verified, unrevoked, unexpired, view-only share grant scoped to the exact participation.
- Public published opportunity read access.
- Client task/file/result access restricted to the authenticated tenant and requester, with tenant-admin scope limited to that tenant.
- Participation collaborators with an explicit participation-level grant.
- System agents restricted to an explicit capability allowlist.

**Important implementation boundary:** this policy module is not yet HTTP enforcement. It only protects requests when route handlers and service methods call it with principals created by trusted authentication adapters and resources loaded from server-side storage. Browser-supplied role, owner ID, tenant ID, permission, or share-grant claims must never be trusted. The view-only share-link repository/token verifier and dashboard routes are not implemented yet. Until those adapters exist, the dashboard gates are not live security controls.

The policy and identity tests are included in the current verification workflow. The owner HTTP boundary has been integrated; client-session and share-link route handlers remain future work. Record the final verification result in this document only after the current branch checks have completed.


### 14.1 HTTP owner-boundary integration

The web server's shared `_authenticate_http_session()` guard now performs two distinct checks before allowing protected owner API work:
1. Validate the existing operator session using `AuthenticationService`.
2. Resolve the registered `AuthorizationPolicy` and require `manage` permission on the `owner_dashboard` resource.

If the authentication or authorization service is unavailable, the request fails closed. Invalid sessions receive an authentication error; policy denials receive a generic access-denied response. Responses from this guard use `Cache-Control: no-store`.

The `/copilot/status` endpoint is now behind the same owner guard. Existing routes that already call `_authenticate_http_session()` inherit the policy check, including the owner dashboard, project-promotion status/discovery, copilot execution, and protected data operations.

This integration protects the existing owner HTTP boundary. It does **not** yet implement public share-link validation, client-session route authorization, participation records, or the Funding & Challenges UI. Those must be built as separate route families using server-verified identities and server-loaded resource records. Public `/health` and published `/capabilities` remain intentionally public and must not expose private configuration or owner-only details.

No live deployment verification or automated test run has been completed for this integration. Before production exposure, run the authorization policy tests and web-server regression tests, and verify that all owner data endpoints fail closed when either authentication or authorization is unavailable.
