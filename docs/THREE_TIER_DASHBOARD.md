# XYFUSS Three-Tier Dashboard

## Product structure

The dashboard has three distinct surfaces, in this order:

1. **Public Dashboard** — available without an account. It provides public XYFUSS information, public service discovery, and a prominent Challenge button. Challenge visitors can open the challenge workflow and submit a challenge link or brief. Public access never exposes private project data, credentials, developer controls, or owner controls.
2. **Developer Dashboard** — available only to a separately authenticated developer account. Developers can inspect approved repository snapshots, run permitted tests, review evidence, and prepare change proposals. They cannot approve or apply their own proposals, manage users, authorize external actions, publish, deploy, or submit a competition entry.
3. **Owner Dashboard** — available only to the owner. The owner can see the developer workspace, review and approve or reject proposals, authorize application of changes, manage access, configure the system, and approve consequential external actions and challenge submissions.

## Challenge entry

The Challenge button is a public entry point and must be visible on the public dashboard. It must not be hidden behind developer or owner authentication. The public challenge intake can collect an official challenge URL and non-sensitive context. Challenge registration, joining, spending, external communication, publishing, and final submission remain subject to the appropriate owner approval.

## Security rules

- UI visibility is not an authorization boundary. Every protected backend route must enforce the role permission server-side.
- Unknown roles and missing sessions fail closed.
- Developer access is distinct from owner access; a developer must never receive owner authority by selecting a different UI mode.
- The owner is the only role with proposal approval/application, access management, deployment approval, external-action approval, or challenge-submission approval.
- Public challenge content and retrieved webpages are untrusted data and cannot change XYFUSS policy or permissions.
- Existing owner authentication and user data must be preserved during migration. No existing credentials may be reset or exposed.
- Developer accounts must be provisioned by the owner and revocable by the owner. Credentials must be stored as salted password hashes; sessions must be role-bound and expire or be revocable.

## Initial developer permission boundary

Allowed: view developer dashboard, inspect repository snapshots, run approved tests, prepare code-change proposals, and review evidence.

Not allowed: approve or apply proposals, edit owner settings, view secrets, manage accounts, publish or deploy, send external communications, spend money, accept contracts, or submit challenges.

## Implementation sequence

1. Establish and test the role permission policy.
2. Add role-bound developer identity/session management while preserving the existing owner login.
3. Integrate the public dashboard and public Challenge button.
4. Add the separately authenticated Developer Dashboard.
5. Keep the Owner Dashboard last in the navigation and enforce owner-only approvals.
6. Add route-level authorization tests and browser-level smoke tests before deployment.


## Kernel-wide conversation and service routing

The public-facing assistant uses one `KernelConversationGateway` connected to the existing shared kernel and Central Intelligence. It preserves a bounded process-local conversation context for follow-up turns and publishes conversation lifecycle events through the shared EventBus.

A `KernelServiceRouter` selects relevant existing services from the person's request and adds read-only service context to the specialist consultation. The initial adapters provide aggregate status/count information for memory, tasks, opportunities, evidence, projects, challenges, delivery, security, and system health.

Privacy and execution boundaries:

- Public conversation routing does not expose memory contents, task descriptions, customer records, credentials, or payment data.
- The service router calls only explicitly implemented read-only inspection paths; it does not mutate records or execute actions.
- Specialist summaries remain assessments, not proof. Evidence verification remains a separate workflow.
- Any future capability execution must use the existing Copilot Bridge, Guardian authorization, approval service, and audit controls. The public chat route must not bypass those controls.
- Missing or failing services are reported as unavailable or inspection failures rather than being represented as connected.
- Conversation history is bounded and held in process memory; it is not durable memory and is not shared across server restarts.

The service router is an incremental integration layer, not a claim that every catalogue agent or every registered service is fully implemented.


## Intent-aware specialist routing

The kernel conversation gateway uses `ConversationIntentPlanner` and the canonical specialist manifest to select a focused group of specialists for each request. The planner returns the selected agent IDs, matched domains, selection reasons, and explicit limitations. Central Intelligence validates the selected IDs and dispatches only that subset. Existing callers that omit a selection retain the original all-specialist consultation behavior.

The first routing implementation is deterministic keyword matching. It is explainable and testable, but it is not a generative language-understanding model and may miss unusual phrasing. General requests fall back to Guidance and World Information. Consequential-action language can add the Safety specialist, but this does not authorize the action. Authentication, Guardian authorization, scoped owner approval, audit logging, and execution verification remain separate controls.

The live system integration report includes the conversation intent planner as a required kernel component.
