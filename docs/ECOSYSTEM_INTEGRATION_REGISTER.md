# XYFUSS Ecosystem Integration Register

**Purpose:** consolidate reusable XYFUSS capabilities into `xyfuss-god-mode` without indiscriminately copying independent products, third-party forks, runtime data, secrets, or unrelated repositories.

**Review date:** 19 December 2026
**Target repository:** `khozakhulile27-netizen/xyfuss-god-mode`
**Working branch:** `main`

## Integration decisions

| Source repository | Observed purpose | Decision | Rationale / next step |
|---|---|---|---|
| `xyfuss-work-automation-public` | Public snapshot of work-opportunity lane classification and client requirement verification | Already represented in the main repository; do not duplicate | Main repository search shows `core/work_opportunity_lane_classifier.py` is imported by discovery components and `core/client_requirement_verifier.py` is wired into the kernel and lifecycle coordinator. Verify parity against the source snapshot in a local checkout if newer commits exist. |
| `xyfuss-cloud` | Rust cloud control plane, agent presence, audit and host inventory | Keep as a separate deployable service; integrate through a documented API boundary later | It is a separate Rust service with development-only infrastructure and explicit fail-closed controls. Copying it into the Python kernel would blur deployment and security boundaries. |
| `xyfuss-forex-autopilot` | Independent evidence-led FX research and paper-trading system | Keep separate; expose only non-executing research summaries if later needed | It is intentionally self-contained; live trading is disabled by default. Trading execution and financial-risk state must not be coupled to the research platform or enabled by this consolidation. |
| `lifestory-ai` | Creative media and storytelling production system | Keep separate | Creative production is a distinct product domain, not a core dependency for the proposed research-intelligence platform. Reusable generic media utilities can be evaluated individually later. |
| `Riona-AI-Agent` | Social-media automation platform | Exclude from core merge | It is not a core XYFUSS research capability. Review licensing, provenance and security before any component reuse. |
| Other repositories/forks | Various unrelated projects and upstream mirrors | Exclude unless individually justified | Repository ownership alone does not establish that code belongs in XYFUSS. Assess each candidate for relevance, license, provenance, dependencies, tests and security. |

## Consolidation gates

A component may be integrated only after:

1. Confirming it is owned or licensed for reuse and identifying upstream provenance.
2. Reviewing its source, dependencies, secrets handling and data flows.
3. Checking whether the capability already exists in `xyfuss-god-mode`.
4. Defining a stable interface and keeping independent deployment boundaries where appropriate.
5. Adding or adapting tests and running relevant regression tests.
6. Recording the source repository, commit, license, files changed and validation results.

## Current evidence and limitations

- The public work-automation snapshot describes two selected modules: `core/work_opportunity_lane_classifier.py` and `core/client_requirement_verifier.py`.
- GitHub code search in the main repository finds the lane classifier imported by work discovery and URL discovery.
- GitHub code search finds the client requirement verifier wired into `core/kernel.py`, `core/work_lifecycle_coordinator.py`, and associated tests.
- This establishes that the two named capabilities are already present in the main repository's indexed default-branch code. It does not establish byte-for-byte parity with the latest source snapshot.
- The repository inventory available through the connected GitHub account may not include local Termux-only files, unpushed branches, unlisted organizations, or other Git hosting services. Those sources require a local inventory before claiming full consolidation.

## Specialist ecosystem integration

- The shared specialist contract is now `hackathon/open-agentic-web/specialist-manifest.json`, manifest version `1.0.0`.
- The manifest defines 16 Python agent identities and maps 15 to executable browser handlers. The additional `world_information` handler is explicitly kernel-only in this release.
- The Python registry loads its definitions from this manifest; the browser specialist runtime imports the same JSON file. Contract tests check counts, identity mappings, input/output schemas, and read-only boundaries.
- The browser identifier `politics` maps explicitly to Python identifier `politics_civic`.
- The browser handlers are deterministic, read-only work-product generators. This manifest does not imply independent LLM sessions, live external integrations, or permission to perform side effects.
- External actions remain separately permissioned and require explicit human approval. Provider payment confirmation must come from verified provider flows, not caller-supplied claims.

## Next engineering actions

- Compare the public work-automation snapshot against the main repository's corresponding files and tests in a local checkout.
- Inspect pending feature branches and merge only relevant, reviewed work.
- Keep the cloud and forex systems separate while documenting explicit integration contracts.
- Do not delete or archive source repositories as part of consolidation.
