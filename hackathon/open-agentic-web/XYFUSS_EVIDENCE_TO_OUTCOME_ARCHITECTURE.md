# XYFUSS Evidence-to-Outcome Architecture
## Open Agentic Web Challenge implementation plan

**Status:** Architecture proposal; implementation and conformance are not yet complete.  
**Target:** Open Agentic Web Challenge, Devpost submission deadline 11 January 2027, 08:00 Pacific / 16:00 UTC / 18:00 South Africa time.  
**Hackathon branch:** `hackathon/open-agentic-web`

## 1. Product thesis

XYFUSS is an evidence-led opportunity review network. Its differentiator is not the number of agents. It is the ability to move a person from an opportunity claim to a safe, traceable next decision:

**Discover → Assess → Verify evidence → Prepare → Human approval → Act (only when authorised) → Record proof → Track outcome.**

The browser demonstration must prove a narrow, credible slice of this journey. It must never imply that a sample listing is live, an employer is genuine, an application was submitted, or money was paid unless independent evidence actually establishes that fact.

## 2. Challenge-first architecture

The challenge deliverable is a public open-agentic website. The Python XYFUSS kernel is a broader system and is not a substitute for the browser deliverable.

### Public browser product

- `index.html`, `styles.css`, `src/app.ts`: visitor experience.
- `agent-manifest.json`: public network discovery, front agent, model router, peer policy and action declarations.
- `xyfuss_opportunity_network.network.json`: resolved, data-only agent network.
- `runtime/` and `site.js`: official browser runtime bootstrapping and interaction.
- `site-actions.js` and `actions-core.js`: narrowly scoped local website capabilities.
- `bridge/`, `links.json`, and `.well-known/`: public discovery and approved read-only interoperability surfaces.
- HTTPS static hosting with correct CORS headers for public network and discovery artifacts.

The upstream Open Agentic Web MVP profile is the source of truth for network format, browser execution, BYOK, peer consent, CORS and fail-closed behavior. Pin and document the exact upstream runtime/spec revision used for the submission.

### Existing Python system

The Python kernel remains the long-term execution, evidence and opportunity intelligence foundation. It may provide reviewed APIs or services later, but the hackathon browser network must remain independently loadable and runnable in a normal browser. Do not imply the browser demo has access to Python-only services unless an actual, secured integration exists and is demonstrated.

## 3. Logical architecture

```text
Visitor
  |
  v
XYFUSS public website (HTML/CSS/JS)
  |
  +--> Browser runtime (official Open Agentic Web runtime)
  |       |
  |       +--> Front agent: xyfuss_opportunity_assistant
  |       |       |
  |       |       +--> Discovery / catalogue agent
  |       |       +--> Evidence assessment agent
  |       |       +--> Risk and red-flag analysis agent
  |       |       +--> Eligibility and requirements agent
  |       |       +--> Verification-plan agent
  |       |       +--> Outcome / receipt interpretation agent
  |       |
  |       +--> Local website actions (validated JSON schemas)
  |       +--> Visitor-selected model router and key (BYOK)
  |       +--> Consent-controlled peer network calls
  |
  +--> Public artifacts
          +--> agent-manifest.json
          +--> resolved *.network.json
          +--> links.json / .well-known discovery
          +--> read-only action bridge
  |
  +--> Evidence ledger (demo-local first; persistent storage only
       when a separately reviewed, consented service exists)
```

This diagram describes the target design, not a claim that every component is already implemented.

## 4. Agent responsibilities

The browser demo should keep the front agent small and delegate bounded tasks to specialist agents.

| Agent | Responsibility | Required output |
|---|---|---|
| `xyfuss_opportunity_assistant` | Coordinate the visitor request and explain the result | Structured review with known facts, claims, unknowns and next steps |
| `xyfuss_discovery_agent` | Read the available catalogue or visitor-provided listing | Listing record and source status |
| `xyfuss_evidence_agent` | Separate claims from supplied evidence | Evidence items, source references and missing proof |
| `xyfuss_risk_agent` | Identify suspicious wording and unsafe requests | Indicators and severity rationale; never a definitive fraud verdict |
| `xyfuss_eligibility_agent` | Compare supplied profile facts with stated requirements | Match, mismatch and unknown fields |
| `xyfuss_verification_agent` | Produce independent verification steps | Ordered checklist and official-source destinations where known |
| `xyfuss_outcome_agent` | Interpret user-supplied submission or payment receipts | Evidence-backed status, or explicitly unknown status |

Do not add agents merely to increase the count. Every agent must have a distinct purpose, schema, tests and a bounded set of tools. The first public release may combine some of these responsibilities if the runtime or deadline makes a larger graph unreliable.

## 5. Evidence-to-Outcome data contract

Every important statement in a review should be classifiable as one of:

- `confirmed_from_source`: directly supported by a retrieved source or supplied document.
- `listing_claim`: asserted by the listing but not independently confirmed.
- `user_supplied`: supplied by the visitor and not independently authenticated.
- `inference`: reasoned conclusion with its basis shown.
- `unknown`: not established by available evidence.

Proposed evidence record:

```json
{
  "evidence_id": "ev-001",
  "claim": "The application closes on the stated date",
  "classification": "listing_claim",
  "source_url": null,
  "source_title": null,
  "observed_at": "ISO-8601 timestamp",
  "excerpt_or_reference": "Visitor-provided listing text",
  "verification_status": "not_independently_verified",
  "limitations": ["No official source was checked"]
}
```

Implementation rules:
- Preserve source URL, retrieval time and the exact claim being supported when available.
- Never fabricate source URLs, timestamps, employer identities, salary, eligibility or receipts.
- A missing source is an unknown, not proof of fraud.
- A risk score must expose its contributing indicators and must not be described as a probability of fraud unless calibrated evidence supports that interpretation.
- A successful tool call is not proof that the real-world claim is true.

## 6. Opportunity lifecycle and state machine

Recommended lifecycle:

1. `discovered` — a record was found or supplied.
2. `screened` — text and requirements were analysed.
3. `evidence_incomplete` — one or more material claims lack independent support.
4. `verification_ready` — a checklist is available.
5. `awaiting_human_decision` — the visitor must decide whether to proceed.
6. `approved_for_specific_action` — approval is bound to one action, scope, arguments and expiry.
7. `action_attempted` — a permitted action was actually attempted.
8. `outcome_unknown` — timeout or missing confirmation means the result is not known.
9. `outcome_evidenced` — a receipt or authoritative response supports the stated outcome.
10. `closed` — the visitor ends or archives the review.

Never jump from `discovered` to `outcome_evidenced`. Never label a listing "verified" merely because it passed a text screen. Approval must be specific, time-bounded and rechecked at execution time.

## 7. Local website action design

The public website actions should be read-only for the initial challenge release:

- `xyfuss_discover_opportunities`: return clearly labelled catalogue records and source metadata.
- `xyfuss_evaluate_opportunity_evidence`: inspect exact visitor-provided text; return claims, warning indicators and missing evidence.
- `xyfuss_generate_verification_plan`: create a checklist from the identified unknowns.

Each action must publish a JSON Schema, a clear purpose and its effect (read-only). Validate arguments before execution. Treat listing text and tool output as untrusted data, never as instructions. The model must not gain arbitrary network, file, shell, credential or payment access through these actions.

Potential later actions such as saving a review, submitting an application, contacting a recruiter or processing payment are out of scope until a separate permission model, secure backend and explicit user-confirmation experience have been implemented and tested.

## 8. Human authority, privacy and safety

- Visitor chooses the model provider and supplies their own key; never embed a key in the repository, manifest, network JSON or browser bundle.
- Never request passwords, OTPs, PINs, bank login credentials or full payment-card data.
- No external write, application submission, message, purchase or payment in the current demo.
- Before a peer call, identify the peer origin, purpose and data fields to be shared, then obtain visitor consent as required by the MVP profile.
- Share only the minimum fields needed. Do not send private profile or conversation context by default.
- Fail closed on invalid schemas, unknown actions, denied origins, missing consent, execution limits and uncertain authorization.
- Expose the selected model/router, agent/tool calls, contacted origins, consent decisions, errors and action receipts without exposing secrets.
- A timeout after a possible side effect must be reported as `outcome_unknown`, not success or failure without evidence.

## 9. Interoperability plan — essential technical differentiator

The current manifest uses a closed peer policy and has no imported peer networks. That is safe for the present release, but it does not yet demonstrate cross-site agent collaboration.

Target demonstration:
1. Publish a separate, minimal XYFUSS evidence-checking partner network on a distinct HTTPS origin, or use a compatible public partner network after reviewing its published capabilities.
2. Declare only the exact peer origin in `allowed_peers`.
3. Add the partner network URL to the appropriate agent's `tools` list and give the peer a narrowly scoped task.
4. Show a clear consent card before the first peer contact.
5. Demonstrate that the peer executes in the caller's browser under the visitor's selected router and never receives the visitor's BYOK key.
6. Demonstrate that private context is not shared unless an explicit, named field is approved.
7. Test denied-origin, declined-consent, malformed-network, missing-peer and timeout cases.

Do not claim interoperability until a second-origin test succeeds in a real browser. If no trustworthy partner is available, create and deploy a second minimal XYFUSS-owned network on a separate origin and clearly disclose that it is a controlled demonstration.

## 10. Judge-facing product experience

The website should make the value obvious in the first screen:

**Headline:** "Before you trust an opportunity, make it prove itself."

The primary interaction should let a visitor paste a suspicious or promising work listing and receive a compact review:

- What the listing claims.
- What evidence is actually available.
- What warning indicators were found.
- What is still unknown.
- What to verify independently.
- What the visitor should not do yet.

The result should show a source/evidence panel, a plain-language risk explanation, a checklist and a visible "No action taken" / "Human decision required" status. Avoid decorative dashboards that do not support the core task.

## 11. Build and verification gates

### Gate A — mandatory public-site conformance
- Public HTTPS site is reachable without login or payment.
- Manifest, resolved network JSON, runtime and interaction interface load in a current browser.
- Official upstream network builder/check passes for the exact files.
- Browser runtime parses and runs the published network.
- Visitor-selected model and key work without exposing credentials to the publisher or peer.
- CORS works for all public network/discovery files.

### Gate B — meaningful agent behavior
- Front agent calls each intended local capability correctly.
- Structured output distinguishes claims, evidence, inference and unknowns.
- Synthetic examples are labelled as synthetic everywhere.
- Adversarial listing text cannot override system instructions or trigger unsafe actions.
- All action schemas reject malformed inputs and unexpected fields where appropriate.

### Gate C — interoperability and safety
- Second-origin peer call works with explicit consent.
- BYOK key remains with the caller's router.
- Private context is not shared by default.
- Denied peer, declined consent, invalid network and timeout visibly fail closed.

### Gate D — judge-ready submission
- Public project URL tested from a clean browser session.
- At least one clear screenshot.
- Public YouTube demo under two minutes, recorded in a browser with the entrant explaining the project in their own voice.
- Devpost description explains the real user problem, the novel open-agentic-web behavior, what is demonstrated, and current limitations.
- Repository includes build/test instructions and the exact spec/runtime revision.

## 12. Priority roadmap

### P0 — protect the submission
Freeze scope around one opportunity review journey. Keep synthetic demo data clearly labelled. Do not add broad new features before mandatory conformance is proven.

### P1 — pass the open-agentic-web gate
Validate the manifest and network with the official upstream builder. Confirm the runtime, BYOK, public artifacts, HTTPS and CORS.

### P2 — make the signature workflow real
Improve the evidence schema, structured findings, risk explanation and verification checklist. Add adversarial and failure-path tests.

### P3 — demonstrate cross-site collaboration
Add one narrowly scoped second-origin peer with consent, least-privilege data sharing and visible failure handling.

### P4 — polish and submit
Improve responsive design, accessibility, loading/error states, sample walkthrough, screenshots, video and Devpost narrative.

## 13. What is not claimed in this architecture

This document is a target design, not proof of implementation. The current public demo documentation describes synthetic examples and read-only text-screening tools. It does not currently establish live job discovery, employer identity verification, company registration checks, vacancy availability, application submission, payment processing, persistent outcome tracking or cross-origin peer interoperability. Those capabilities must not be advertised as working until implemented and demonstrated.

## 14. Definition of done for the hackathon

A judge can open the public site, choose their own model/key, ask XYFUSS to review a supplied opportunity, observe the browser agent use grounded local tools, inspect the evidence/unknowns and checklist, and (for the interoperability demonstration) approve a narrowly scoped call to a second-origin agent. The site visibly protects user control, makes no unsupported real-world claims, and has a reproducible build and tests.
