# Archived integration validation snapshots

These files preserve short documentation markers from historical integration branches. They are retained for traceability, not as proof that the current `main` branch passes those historical checks or that any live deployment, external research, funding submission, or payment occurred.

| Archived marker | Original branch | Scope |
|---|---|---|
| `CI_VALIDATION_ODI_FINAL.md` | `integration/odi-final-validation` | Readiness-time artifact integrity and non-empty test-output checks |
| `CI_VALIDATION_ODI_INTEGRITY_RECHECK.md` | `integration/odi-integrity-recheck` | Re-hashing artifacts before readiness |
| `CI_VALIDATION_XYFUSS_ODI.md` | `integration/odi-validation` | Opportunity-to-Delivery Intelligence evidence gates |
| `CI_VALIDATION_PEER_EVIDENCE_REVIEW.md` | `integration/peer-evidence-review-validation` | Historical peer/evidence review validation branch |
| `CI_VALIDATION_AGENT_COLLABORATION.md` | `integration/agent-collaboration-validation` | Historical agent collaboration gateway validation |
| `CI_VALIDATION_INTENT_ROUTING.md` | `integration/intent-aware-agent-routing-validation` | Historical intent-aware routing validation |
| `CI_VALIDATION_XYFUSS_DASHBOARD_ODI.md` | `integration/xyfuss-dashboard-odi-validation` | Dashboard and bounded activity-stream validation |

For current correctness, use the GitHub Actions runs and tests attached to the exact current commit or pull request. These archived markers must not be used as current validation evidence.
