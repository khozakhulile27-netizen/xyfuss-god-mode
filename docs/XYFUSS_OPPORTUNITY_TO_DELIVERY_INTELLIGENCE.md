# XYFUSS Opportunity-to-Delivery Intelligence (ODI)

## Purpose

ODI is a capability inside the existing XYFUSS shared-kernel architecture. It
coordinates existing competition tracking, evidence, validation, audit, and
dashboard services. It is not a separate agent platform or duplicate execution
engine.

ODI aims to help XYFUSS prepare strong, honest competition submissions. It
cannot guarantee eligibility, funding, selection, or a win.

## Existing services reused

- `ChallengeRegistry`: persistent competition and challenge metadata.
- `EvidenceEngine`: evidence record storage.
- `EvidenceEvaluator`: execution-result evaluation.
- `WorkRequirementInvestigator`: requirement extraction and unknown detection.
- `FeatureValidator`: syntax, import, and registration checks.
- `WorkDeliveryVerifier`: delivery contract checks.
- `AuditLog` and `EventBus`: audit and operational events.

## Current ODI implementation

The `OpportunityDeliveryIntelligence` service currently provides:

1. `record_artifact`: records an existing file's path, size, and SHA-256 hash.
   This means the file exists; it does not prove the file is correct.
2. `verify_artifact_integrity`: re-hashes the file and checks it has not
   changed since recording. Integrity is not functional correctness.
3. `record_validation`: evaluates a supplied execution result using the
   existing EvidenceEvaluator. Callers must supply results from an actual
   controlled test run.
4. `test_demo_url`: performs a real HTTPS GET smoke test and can check for an
   expected text marker. This checks reachability, not complete user workflows.
5. `record_demo_journey`: records results from a browser-driven test runner,
   including named steps and the runner's execution result.
6. `readiness_report`: lists missing gates and reports either
   `incomplete` or `ready_for_owner_review`. It does not submit or change the
   challenge status.

## Minimum readiness gates

- An HTTPS challenge source URL has been provided. ODI does not yet
  independently authenticate the organiser or source.
- Challenge requirements and expected deliverables have been recorded.
- At least one artifact has passed a SHA-256 integrity check.
- At least one validation result has passed the existing evidence evaluator.
- A demo URL has passed an HTTPS smoke test.
- A browser-driven demo journey has a recorded passing result.

A readiness result is only a minimum evidence gate for owner review. It is not
proof of eligibility, judge acceptance, funding, or winning. Owner approval is
still required before any external submission.

## Incomplete work / next engineering steps

- Independently authenticate official organiser rules and source provenance.
- Extract competition requirements into source-linked, individually testable
  criteria and confirm ambiguous requirements with the owner.
- Connect controlled build/test runners so evidence is produced directly by
  execution, rather than accepted as caller-supplied result data.
- Integrate a real browser automation runner for judge-like end-to-end demo
  journeys; the current service records journey results but does not launch a
  browser itself.
- Generate a judge-facing demonstration page and verify its complete workflow
  before presenting it as ready.
- Add persistent, queryable ODI event history to the operations dashboard.
- Prepare a submission package for owner review; never submit automatically.

## Honest status vocabulary

- `incomplete`: one or more required evidence gates are missing or failed.
- `present_unverified`: an artifact file was recorded but not yet integrity checked.
- `integrity_verified`: the recorded file still matches its original hash.
- `passed`: a validation or demo test met its stated test criteria.
- `ready_for_owner_review`: minimum ODI gates are recorded; owner review remains required.

Never describe an opportunity as funded, won, eligible, or accepted without
separate authoritative evidence.
