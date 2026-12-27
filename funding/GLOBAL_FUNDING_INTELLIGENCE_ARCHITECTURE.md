# XYFUSS Global Funding Intelligence

**Status:** The provider-neutral assessment engine is integrated into the shared kernel and registered as `funding_opportunity_intelligence`. It is a pure domain component; discovery-provider integration, persistent funding-call tracking, scheduling and application workflow integration remain future work.

## Purpose

Turn funding discovery into a disciplined XYFUSS mission: discover calls, establish source provenance, determine applicant fit, expose eligibility gaps, prioritise deadlines, prepare evidence-backed applications, and track outcomes.

Funding is not a single opportunity lane. It includes grants, research awards, innovation programmes, accelerators, prizes, fellowships, venture investment and research partnerships. Each category has different eligibility, obligations, ownership and repayment terms. XYFUSS must classify those differences rather than treating every funding result as a grant.

## Current implementation

`core/funding_opportunity_intelligence.py` provides a provider-neutral assessment layer:

- Validates the minimum opportunity record and public HTTP(S) URL shape.
- Evaluates explicit country and applicant-type eligibility.
- Keeps missing eligibility facts as `unknown`; it never converts unknown into eligible.
- Checks deadline expiry against an injectable assessment date.
- Requires both an upstream `official_funder` source type and explicit `verified` source status before calling a source verified.
- Computes an explainable 100-point fit score: sector (35), geographic scope (25), supported stage (20), and programme-detail completeness (20).
- Returns `shortlist`, `review`, `monitor`, or `hold`, with warnings, blockers, unknowns and next actions.
- Ranks a batch without discarding held or incomplete records.
- Does not mutate input records or perform network calls.

The score is a prioritisation aid, not a probability of award, a legal eligibility decision, or proof that a funder is legitimate. The source-verification fields must be supplied by a trusted upstream verification workflow; this module does not verify sources itself.

## Opportunity record contract

Minimum fields:

- `title`: public opportunity title.
- `url`: public call or funder page URL.

Recommended fields:

- `opportunity_id`, `application_url`, `source_type`, `source_verification`.
- `eligible_countries`, `eligible_applicant_types`.
- `geographic_scope`, `sectors`, `supported_stages`.
- `funding_type`, `funding_amount`, `currency`, `deadline`.

Applicant profile fields:

- `country`, `applicant_type`, `stage`, `sectors`.
- Missing or explicitly unknown profile facts must remain unknown. The engine must not infer a company, individual, prototype stage, country, or eligibility from a generic default.

Use ISO-8601 date strings for deadlines. Preserve the original source text and source URL in the evidence store; do not rely on a score alone.

## Required integration sequence

1. **Discovery adapters:** reuse the existing public opportunity search-provider and URL-discovery abstractions. Add funding-specific query sets and call-page normalization without duplicating the global collector.
2. **Source and call verification:** reuse evidence provenance and opportunity-legitimacy components. Verify the funder identity, official call page, current call status, application route, terms and deadline. A search snippet is not verification.
3. **Funding-specific requirement investigation:** extract applicant type, geography, sector, stage, funding instrument, amount, eligible costs, co-funding, IP conditions, reporting obligations and required attachments. Preserve unknowns and contradictory terms.
4. **Applicant profile:** maintain a private, consent-controlled profile of legal entity, country, ownership, stage, capabilities and evidence. Never put identity documents, tax records, bank details or private correspondence in the public repository.
5. **Persistent opportunity and application register:** store source snapshots, assessment versions, deadlines, contacts, submissions, decisions and next actions with audit history. Avoid duplicate applications and preserve existing application identifiers in private storage.
6. **Funding application workbench:** prepare call-specific drafts, budgets, milestones and evidence maps. Mark every unsupported claim and missing document. Human review and explicit approval are mandatory before external submission or commitments.
7. **Outcome learning:** learn from documented feedback and verified outcomes only. Do not infer why an application failed when the funder has not supplied a reason.
8. **Monitoring and reminders:** schedule rechecks only for open opportunities and active applications, respect rate limits and source terms, and alert the owner to material changes.

## Safety and integrity invariants

- No automatic application submission, signatures, acceptance of funding terms, spending, or commitments.
- No claim of eligibility while a material eligibility condition is unknown.
- No claim of source verification based only on a URL, search result or model-generated summary.
- No invented grant amount, award probability, deadline, partner, customer, revenue, TRL or impact metric.
- Distinguish grants, loans, equity investment, prizes, procurement, fellowships and in-kind support.
- Do not create duplicate submissions where an existing application is already under assessment.
- Store private applicant records outside public Git history and apply access controls and retention rules.

## Validation

The focused test suite is `tests/test_funding_opportunity_intelligence.py`. It covers positive fit, unknown eligibility, country and applicant-type exclusions, expired and missing deadlines, unverified sources, invalid URLs, ranking and input immutability.

A passing unit test demonstrates the behaviour of this assessment component only. It does not establish live global discovery, independent source verification, persistent tracking, or end-to-end funding automation.
