# Xyfuss God Mode

**Founder:** Sidney Khoza
**Repository:** [khozakhulile27-netizen/xyfuss-god-mode](https://github.com/khozakhulile27-netizen/xyfuss-god-mode)

Xyfuss is a Python-based personal engineering, intelligence, opportunity, data-quality, and business-workflow system. Its design principles are truth, evidence, safety, explainability, verified learning, and human authorization for consequential actions.

> **Current scope:** Xyfuss has a working Python kernel and command interface, registered data-quality and work-opportunity components, and automated tests. It is still an evolving project—not a fully autonomous commercial service. Passing tests do not prove that a live opportunity is legitimate, geographically available, or payable.

## Requirements

- Python 3.14 (the GitHub verification workflow currently tests Python 3.14)
- Git
- Internet access for live public opportunity discovery
- The packages listed in `requirements.txt`

## Install

From the repository directory:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For the test suite:

```bash
python -m pip install pytest
python -m compileall -q core tests
pytest -q
```

## Start Xyfuss

The kernel command-line launcher is:

```bash
python xyfuss_kernel.py
```

At the `Xyfuss>` prompt, type:

```text
help
```

to list registered commands. Type `exit` to leave command mode.

The older `xyfuss.py` file is a separate legacy menu entry point. Use `xyfuss_kernel.py` for the kernel command interface.

## First-time local authentication

Some commands—especially online-work discovery and review—require a local Xyfuss identity.

1. Start Xyfuss with `python xyfuss_kernel.py`.
2. At the prompt, run `authentication setup` and follow the prompts.
3. Run `authentication login`.
4. Run `authentication status` to confirm the local session.

Authentication is local to this Xyfuss installation. It is not an employer, freelance-platform, bank, or payment-provider account.

## Online work: what is currently available

The online-work path is designed as a staged, evidence-led workflow:

1. Discover public listings.
2. Investigate listing details and requirements.
3. Assess legitimacy and evidence.
4. Match the work against registered Xyfuss capabilities.
5. Review eligibility and unresolved questions.
6. Prepare a mission for human review.
7. Require the applicable approval and execution safeguards.
8. Verify results and delivery evidence.
9. Record verified payment information and learning.

After logging in, start with:

```text
work discover
work candidates
work legitimacy
work requirements
work match
work qualified
opportunity status
```

Manual and background discovery build search queries from Xyfuss's registered production work services. Provider selection is:

1. Freelancer.com when `freelancer_enabled` is true.
2. SearXNG when `searxng_enabled` is true.
3. Himalayas when `himalayas_enabled` is true (enabled by default).
4. Arbeitnow as the fallback.

The public Himalayas remote-jobs API needs no API key. Xyfuss searches jobs restricted to South Africa and jobs marked worldwide, then records the listing's country and timezone restrictions. Its data is refreshed about once per day; see the [Himalayas Remote Jobs API documentation](https://himalayas.app/docs/remote-jobs-api). Xyfuss displays Himalayas as the source and retains a source-site link for attribution.

Freelancer.com is optional and disabled by default. When enabled, its read-only project search reads an OAuth access token from the `XYFUSS_FREELANCER_ACCESS_TOKEN` environment variable. Keep that token outside the repository and configuration files. Never paste it into source code or commit it.

Discovery results are **leads, not verified job offers**. A South Africa or worldwide filter is only a first eligibility check; Xyfuss still records the listing's own restrictions and unknowns. Confirm that the role is open, that the employer is genuine, that the work is eligible for your location, and that payment terms are clear before accepting any work.

The following commands are available for later stages:

```text
work mission prepare
work approvals
work mission execute
work results
work delivery status
revenue
revenue transactions
verified learning
```

These commands do not remove the approval gates. A candidate or a passing automated test is not authorization to apply, contact an employer, accept a contract, spend money, or submit work. Keep automatic work execution and continuous runtime disabled unless a separately reviewed and explicitly authorized deployment requires otherwise.


## Two-mode engineering platform

XYFUSS is being designed for two separate build modes: **Self-Evolution**, where it improves its own codebase under controlled verification, and **User-Build**, where it helps people create and maintain their own software projects in isolated workspaces. The target experience includes requirements intake, project planning, multi-file building, running, testing, debugging, preview, and delivery. See [XYFUSS Two-Mode Build System](docs/XYFUSS_TWO_MODE_BUILD_SYSTEM.md) for the architecture and honest implementation boundaries.

## XYFUSS coding model training

XYFUSS now includes a verified-patch dataset recorder and an optional local
fine-tuning pipeline. See
[XYFUSS Coding Model Training](docs/XYFUSS_CODING_MODEL_TRAINING.md) for
dataset rules, training setup, checkpoint activation, and evaluation gates.
No trained checkpoint is bundled with this repository; the local model is
used only after a separately reviewed training run and local configuration.

## Core capabilities

- Kernel, service registry, command center, configuration, authentication, audit history, backup, stability, and recovery services
- Project and repository understanding
- Evidence collection and evaluation
- CSV/JSON data profiling, cleaning, validation, reconciliation, anomaly analysis, and data-job orchestration
- Work-opportunity discovery, requirement investigation, legitimacy assessment, capability matching, approval, execution, and delivery-verification components
- Commerce, customer, opportunity, payment-profile, order, and revenue-tracking components
- LifeStory integration and shared-gallery discovery/import components

The available command list is the authoritative view of commands registered by the current kernel.

## Verification

GitHub Actions runs the Python verification workflow on pushes to `main` and `integration/**`, and on pull requests targeting `main`. The workflow:

- installs `requirements.txt` and pytest,
- compiles `core` and `tests`,
- checks patch whitespace,
- runs the complete pytest suite.

Tests use controlled fixtures and simulations. They must not be interpreted as proof of live employer access, successful applications, real payments, or production readiness.

## Safety and operating boundaries

- Missing or unsupported legitimacy/evidence assessments must block work execution.
- Human approval is required for consequential external, financial, legal, security-sensitive, or irreversible actions.
- Never put passwords, API tokens, private keys, or payment credentials in source files or commits.
- Use demo/test environments for payment integrations until separately reviewed.
- Do not claim revenue until payment evidence is verified.
- Preserve user data and existing project architecture when making changes.

## Project principles

See [XYFUSS_FOUNDATION.md](docs/XYFUSS_FOUNDATION.md) and [ROADMAP.md](ROADMAP.md) for the engineering constitution and longer-term roadmap.
---

## Support Xyfuss & Work With Me

Xyfuss God Mode is an independently developed engineering intelligence project.

Your support helps fund continued development, testing, documentation, and improvements.

### Support the Project

If you believe in the vision, you can support development through GitHub Sponsors:

https://github.com/sponsors/khozakhulile27-netizen

### Work With Me

I am available for project-based work involving:

- Python development and debugging
- Excel and CSV data cleaning and validation
- Workflow automation
- Software development and technical problem-solving
- AI and video-generation projects
- Logo and digital design

Project scope, timelines, and pricing are agreed upon before work begins.

### Projects

- Xyfuss God Mode — Engineering intelligence and automation
- LifeStory AI — AI-powered video creation
- PHANERION — Clothing and lifestyle brand

**Creator:** Sidney Khoza

**GitHub:** https://github.com/khozakhulile27-netizen

---

## Services & Contact

Looking for help with a technical project? I welcome serious project enquiries and collaboration.

### Services

- Python development and debugging
- Excel and CSV data cleaning
- Data validation and analysis
- Workflow automation
- Software development
- AI and video-generation solutions
- Logo and digital design

### Request a Project

To discuss a project, [open the Project Enquiry form](https://github.com/khozakhulile27-netizen/xyfuss-god-mode/issues/new?template=project-enquiry.md) and include:

1. A short description of the problem.
2. What you need built or fixed.
3. Your expected deadline.
4. Your budget or proposed payment.

Please do not share passwords, API keys, or private information in public issues.

I will review the request and discuss scope, pricing, and timelines before accepting any work.

### Contact

- **Facebook:** https://www.facebook.com/share/1FKgkg9QjE/
- **LinkedIn:** https://www.linkedin.com/in/khulilekhoza
- **WhatsApp:** +27 66 404 6662
- **GitHub:** https://github.com/khozakhulile27-netizen
- **GitHub Sponsors:** https://github.com/sponsors/khozakhulile27-netizen

TikTok is intentionally omitted for now.

**Independent Developer | Founder of Xyfuss**
