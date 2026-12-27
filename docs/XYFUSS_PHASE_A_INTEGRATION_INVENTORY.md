# XYFUSS Phase A Integration Inventory — Evidence Ledger Demo

**Status:** Source inspection completed; runtime changes not yet made.
**Branch:** `architecture/central-intelligence-integration-v1`
**Scope:** One opportunity-discovery request through Central Intelligence, one specialist, evidence review, adversarial checking, and a traceable result.

## 1. Existing orchestration foundations

| Area | Existing implementation | Current boundary / finding |
|---|---|---|
| Specialist identities | `core/agent_catalog.py` and `hackathon/open-agentic-web/specialist-manifest.json` | Defines 16 Python identities: 15 shared specialist roles plus the kernel-only World Information handler. The public browser directory exposes the 15 shared roles. |
| Agent registry | `core/agent_registry.py` | Holds registered agent definitions. |
| Dispatch | `core/agent_coordinator.py` | Validates a message, calls one registered handler, validates its response, and checks task/agent identity. It is in-process dispatch, not a planner or security boundary. |
| Message contract | `core/agent_message.py` | Version 1.0 envelope includes task/message IDs, sender/recipient, purpose, payload, evidence, limitations, requested action, sensitivity and consent scope. Trusted sender IDs are contract identities, not cryptographic authentication. |
| Response contract | `core/agent_response.py` | Structured response includes status, summary, findings, limitations, risk flags, next step, approval requirement and timestamp. It does not yet define an Evidence Ledger or checker verdict. |
| Kernel wiring | `core/kernel.py` | Builds the catalogue and coordinator; instantiates and registers all 16 Python handlers (15 shared specialists plus kernel-only World Information). `delegate_agent_task(...)` sends bounded requests as Central Intelligence. |
| Evidence persistence | `core/evidence_engine.py` | Stores typed records with source, classification, confidence, verification state, tags and timestamps; supports querying. Existing record model is not yet a per-request immutable ledger with claim-to-source links and trace events. |
| Evidence evaluation | `core/evidence_evaluator.py` | Provides evidence evaluation routines. Its contract must be inspected before integration; do not equate a score with independent verification. |
| Opportunity discovery | `core/work_opportunity_discovery_coordinator.py` | Coordinates provider → URL discovery → opportunity investigation / WorkHunter / EvidenceEngine. Its own docstring explicitly excludes legitimacy verification, applying, contact, payment and execution. |
| Legitimacy assessment | `core/opportunity_legitimacy_assessor.py` | Assesses supplied candidate evidence and returns pass/review/hold, risk, confidence, warnings and required checks. It is not a discovery engine or final human decision. |
| Work lifecycle | `core/work_lifecycle_coordinator.py` | Connects opportunity, approval, execution and delivery verification. Consequential execution is gated; this should remain outside the discovery demo's automatic path. |

## 2. Active specialist status

The current kernel registers all 16 specialist handlers:
- `education`
- `cash`
- `health`
- `politics_civic`
- `guidance`
- `talent`
- `safety`
- `research_evidence`
- `coding_engineering`
- `execution_delivery`
- `marketing`
- `customer_support`
- `payment_revenue`
- `memory_learning`
- `opportunity_verification`
- `world_information`

This registration is verified by `tests/test_kernel_startup_smoke.py`. It establishes that each identity can be dispatched to a handler; it does not prove production-grade capability, independent browsing, or permission for external side effects. The next integration work is to verify that `opportunity_verification` and `research_evidence` actually use the shared EvidenceEngine, EvidenceEvaluator, source provenance, and discovery services, with tests proving the real service path rather than only handler presence. Browser specialist handlers remain bounded, read-only plan generators.

## 3. Recommended first request path

1. UI submits one opportunity-discovery request with a task ID.
2. Central Intelligence validates and classifies it as `opportunity_discovery`.
3. Router selects exactly one active opportunity-discovery handler.
4. Handler invokes the existing discovery coordinator with a bounded query and returns a structured result.
5. Evidence Ledger records each candidate claim, source URL/identity, retrieval time, evidence reference, verification state and limitation. Preserve original source material and distinguish provider assertions from independently checked facts.
6. Adversarial Checker receives the specialist result plus its cited evidence, but no authority to execute actions. It returns structured issues: unsupported claim, stale source, contradiction, missing field or scope mismatch.
7. Orchestrator either accepts, revises/re-runs a bounded check, or lowers confidence / returns `needs_input` or `partial`. Never manufacture evidence to satisfy the checker.
8. UI displays decision, confidence with reasons, evidence receipts, checker verdict/issues and a timestamped trace: request → classification → route → specialist → evidence → checker → result.

## 4. Evidence Ledger contract to add

A request-scoped ledger should be distinct from the existing general evidence store. Minimum fields:
- `ledger_id`, `task_id`, schema version and creation time;
- ordered trace events with stage, component/agent ID, status, timestamp and safe metadata;
- claims with stable claim ID and exact claim text;
- evidence items with stable evidence ID, source name, canonical URL or source reference, retrieval time, publication time when known, excerpt/data pointer, and verification status;
- explicit claim-to-evidence links and support/contradiction/insufficient relation;
- confidence level plus machine-readable reasons and missing evidence;
- checker verdict, findings, severity, and disposition (accepted, revised, downgraded, needs_input, blocked).

Do not label evidence verified merely because a search provider returned it. Avoid storing unnecessary personal data or secrets in the ledger. Ensure UI trace data is derived from actual execution events, not a prewritten illustrative sequence.

## 5. Adversarial Checker contract

The checker is a separate review component with a narrow read-only input and output contract. It must:
- test whether each material claim is supported by cited evidence;
- identify missing, stale, duplicate, low-quality or contradictory sources;
- flag conclusions that exceed the evidence;
- report issues and severity with evidence references;
- return `passed`, `issues_found`, or `unable_to_check`.

It must not silently rewrite the specialist's conclusion, invent sources, approve execution, or mark a result verified. A deterministic schema/provenance checker should be implemented first; an LLM-based critic may be added later as an additional signal, never the sole authority. If the checker is unavailable, result status must disclose that fact and confidence must not be increased.

## 6. Test inventory

Relevant existing tests found in the repository:
- `tests/test_agent_catalog.py`
- `tests/test_agent_coordinator.py`
- `tests/test_agent_message.py`
- `tests/test_agent_response.py`
- `tests/test_talent_education_integration.py`
- `tests/test_evidence_engine_storage.py`
- `tests/test_evidence_evaluator.py`
- `tests/test_work_opportunity_discovery_coordinator.py`
- `tests/test_opportunity_legitimacy_assessor.py`
- `tests/test_work_opportunity_evidence_isolation.py`
- `tests/test_work_lifecycle_coordinator.py`
- `tests/test_kernel_startup_smoke.py`

This inventory is repository inspection only. The original Python test suite has **not** been executed in this inspection environment; no passing baseline is claimed.

## 7. Implementation sequence and acceptance gates

**A1 — Baseline:** run the focused tests above and the complete existing suite in the intended local environment; record failures before changing code.

**A2 — Contracts:** add versioned ledger, trace-event and checker-result schemas with validation and unit tests.

**A3 — One specialist path:** implement/register one opportunity-discovery handler that adapts the existing discovery coordinator. No other specialist activation.

**A4 — Orchestration:** add Central Intelligence v1 request classification, one-handler routing, structured result synthesis and failure/degraded behaviour. Reuse existing message/response contracts where compatible.

**A5 — Adversarial review:** implement deterministic claim/evidence/provenance checks first; add bounded critic only after tests establish the deterministic gate.

**A6 — UI:** show actual route, claims, receipts, confidence reasons, checker outcome and trace events. Test both a supported request and an intentionally vague request that returns low confidence / needs input.

**Demo acceptance:** one live request must traverse all stages; every displayed evidence item must be traceable to a source/reference; checker failures must visibly change the outcome; vague input must not produce fabricated facts; no application, contact, payment or execution action occurs.

## 8. Open questions to resolve from code before implementation

- Exact `WorkOpportunityDiscoveryCoordinator` construction and kernel-owned service instance to reuse.
- Exact opportunity object/evidence shape emitted by discovery and available to the legitimacy assessor.
- Whether evidence records expose canonical source URLs and retrieval/publication timestamps or require a safe adapter.
- Existing UI-to-Python bridge contract for submitting a request and rendering trace events.
- Full Python baseline test results and any existing failures.
