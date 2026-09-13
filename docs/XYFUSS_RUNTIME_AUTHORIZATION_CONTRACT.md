# Xyfuss Runtime Authorization Contract

## Purpose

This document defines the security boundary required before Xyfuss may perform
bounded unattended work.

Runtime authorization is separate from human authentication and human approval.
It must never impersonate a human operator or bypass the existing Guardian,
AuthenticationService, ApprovalService, WorkExecutionPolicy, or controlled
execution lifecycle.

## 1. Security Boundaries

### Human authorization

The existing human path remains:

AuthenticationService
→ Guardian
→ human-authorized action
→ ApprovalService when required
→ WorkExecutionCoordinator
→ WorkDeliveryVerifier

This path must not be weakened or replaced.

### Runtime authorization

The future unattended path is:

Xyfuss Runtime
→ Runtime Authorization Boundary
→ WorkExecutionPolicy
→ controlled execution
→ WorkDeliveryVerifier

Runtime authorization is a distinct security identity.

## 2. Runtime Identity

The runtime identity:

- represents Xyfuss runtime execution, not a human;
- must not reuse the human AuthenticationService session;
- must not create or invent a human username;
- must not automatically log a human into the system;
- must not reuse payment credentials as an authorization credential;
- must have explicit bounded permissions;
- must be auditable;
- must support revocation;
- must fail closed when its identity or authorization state is invalid.

## 3. Scope

Runtime authorization must be scoped to the smallest practical unit.

At minimum, authorization must identify:

- runtime identity;
- exact action;
- exact opportunity;
- matched work service;
- executor;
- allowed inputs or an equivalent immutable input scope;
- maximum permitted risk;
- creation time;
- expiration time;
- authorization status.

A general-purpose token meaning "Xyfuss may do anything" is prohibited.

## 4. Risk Ceiling

Runtime authorization must have a maximum permitted work risk.

Supported work risk levels are:

- low
- medium
- high
- unknown

Unknown risk is never automatically authorized.

An authorization may not grant a risk level above the configured runtime
ceiling.

The existing configuration setting:

`maximum_automatic_work_risk`

remains the policy ceiling.

## 5. Policy Versus Authorization

`WorkExecutionPolicy` decides whether an opportunity qualifies for automatic
execution.

A policy result of:

`AUTO_EXECUTE`

does not itself authorize execution.

Execution requires both:

1. an automatic policy decision; and
2. valid runtime authorization.

Therefore:

AUTO_EXECUTE != AUTHORIZED

## 6. Human Approval Protection

Runtime authorization must never convert an automatic policy decision into:

`approved=True`

for the existing human approval path.

The existing `ApprovalService` continues to represent explicit human approval.

A human-approved execution and an automatically authorized execution must remain
distinguishable in the audit history.

## 7. Guardian Protection

The runtime authorization mechanism must not:

- bypass Guardian;
- modify Guardian's human authentication meaning;
- fabricate an authenticated human session;
- reuse a human session token;
- automatically call human authorization as if a person were present.

If a work action requires human authorization, runtime authorization cannot
override that requirement.

## 8. Prohibited Automatic Authority

Runtime authorization must not authorize:

- payments or movement of funds;
- financial-account changes;
- legal commitments;
- irreversible external actions;
- security-sensitive actions outside an explicitly bounded policy;
- architectural self-modification;
- unrestricted code execution;
- changes to Xyfuss ownership identity;
- changes to security policy that would expand its own authority;
- creation of another unrestricted runtime identity.

## 9. Exact Input Protection

If authorization contains approved inputs, execution inputs must match the
authorized inputs exactly.

Changing the inputs invalidates the authorization for that execution.

This follows the existing WorkLifecycleCoordinator protection.

## 10. Expiration

Runtime authorization must expire.

Expired authorization must fail closed.

Authorization must not silently renew itself merely because Xyfuss remains online.

Any renewal mechanism must itself be separately bounded and auditable.

## 11. Revocation

Runtime authorization must support explicit revocation.

Revoked authorization must become unusable immediately after the revocation
state is recognized.

Execution must not proceed using a revoked authorization.

## 12. Audit Requirements

Authorization decisions must be auditable.

The audit record should distinguish at least:

- authorization requested;
- authorization granted;
- authorization denied;
- authorization expired;
- authorization revoked;
- authorization consumed;
- authorization rejected during execution.

Sensitive credentials or plaintext authorization secrets must not be written
to audit logs.

## 13. Fail-Closed Rule

If any required authorization condition is missing, invalid, expired,
revoked, ambiguous, or inconsistent, execution must not proceed automatically.

The safe result is:

HOLD

or:

APPROVAL_REQUIRED

depending on the nature of the missing condition.

## 14. Separation of Responsibilities

The runtime authorization component must not replace:

- AuthenticationService;
- Guardian;
- ApprovalService;
- WorkExecutionPolicy;
- WorkExecutionCoordinator;
- WorkDeliveryVerifier;
- WorkServiceRegistry;
- OpportunityLegitimacyAssessor.

Each component retains its existing responsibility.

## 15. Configuration Defaults

Automatic work execution remains disabled by default.

The current safe defaults remain:

- continuous runtime: disabled;
- work execution: disabled;
- automatic work execution: disabled;
- maximum automatic work risk: low.

Creating the runtime authorization component must not enable any of these
settings.

## 16. Implementation Rule

The runtime authorization mechanism must be implemented and tested before it
is connected to actual automatic execution.

The first implementation milestone must prove authorization decisions without
executing real customer work.

Only after the authorization boundary passes regression tests may it be
considered for controlled integration with the execution lifecycle.

## 17. Core Principle

Xyfuss may become autonomous in operation only within explicitly bounded
authority.

Autonomy must never mean unlimited authority.

Policy decides eligibility.

Authorization grants bounded authority.

Execution performs the authorized action.

Verification proves the outcome.

Audit records what happened.

When uncertainty exists, Xyfuss stops.
