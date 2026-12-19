# XYFUSS Open Agent Network

A browser-first autonomous challenge and opportunity-intelligence website for the Open Agentic Web Challenge.

## Current scope

- Responsive opportunity review interface.
- Three clearly labelled synthetic example briefs (not live vacancies).
- Public agent manifest, portable JSON network definition, link metadata, and discovery files.
- Official Cognizant AI Lab browser runtime, pinned to a specific upstream commit.
- Visitor-selected model routing through AI model settings (bring your own key).
- An Autonomous Challenge Console that analyses arbitrary problem statements and document text, routes specialist handlers, extracts requirements, creates a structured solution plan, and reports execution boundaries.
- Read-only actions for sample discovery, wording-based listing screening, visitor-supplied source evidence review, and checklist generation.
- A public action bridge that shares only those read-only capabilities; no user accounts or private data are shared.

It does **not** verify employers, live vacancy availability, company registration, identity, or payments. It does not submit applications or contact employers. A screening result is not a fraud verdict or a guarantee of safety. The sample opportunities are synthetic demonstration records.

## Autonomous Challenge Intelligence

The Challenge Console accepts a plain-language problem, task, brief, or supporting document text. It screens the supplied writing, identifies an input category, extracts visible requirements and constraints, routes the task through Central Intelligence, executes the selected local specialist handlers, and returns workstreams, a sequenced plan, and an autonomy report. The console is designed for open-ended judge testing rather than a fixed scripted demo.

**Current autonomy level:** local analysis and specialist orchestration run automatically in the browser. This release does not independently fetch web pages, run arbitrary code, modify external files or accounts, send messages, submit forms, make purchases, or deploy systems. Those capabilities require real authorised connectors, permission checks, and execution evidence. Consequential actions are identified as approval gates; the console never claims that an unperformed external action succeeded. Visitor text is untrusted input, sensitive-looking values are redacted from the analysis payload, and supplied claims remain unverified.

## XYFUSS 15-specialist browser workflow

The browser front agent acts as **Central Intelligence** and can route a visitor's request to 15 registered specialist action handlers:

1. Education
2. Cash
3. Health
4. Politics
5. Guidance
6. Talent
7. Safety
8. Research & Evidence
9. Coding & Engineering
10. Execution & Delivery
11. Payment & Revenue
12. Memory & Learning
13. Marketing
14. Customer Support
15. Opportunity Verification

The shared contract is `specialist-manifest.json` (version 1.0.0): it defines 16 Python agent identities and maps 15 of them to browser handlers. The Python catalogue and browser runtime both load this file. Politics maps from browser ID `politics` to Python ID `politics_civic`; World Information is explicitly kernel-only in this release. The handlers are implemented in `specialist-agents.js`, registered through `actions-core.js`, and published through `agent-manifest.json`. The `xyfuss_review_supplied_sources` action accepts up to ten visitor-supplied HTTPS source records and excerpts, preserves provenance in an evidence ledger, and proposes cross-source checks. It does not fetch URLs or independently authenticate sources. Each accepts a bounded task and optional user-supplied context and returns a domain-specific work plan, safety boundaries, and limitations. Central Intelligence selects one or more handlers based on the visitor request and combines their outputs.

**Execution boundary:** these are executable, deterministic, read-only specialist handlers, not 15 independent autonomous LLM sessions. They do not independently browse the web, access private accounts, persist memory, contact people, submit applications, make payments, or perform external changes. The opportunity-review actions remain available. The browser front agent uses the visitor-selected model for coordination and explanation; each specialist action performs its own bounded structured planning.

## Run locally

Node.js 22 or newer is recommended by the upstream Open Agentic Web project.

```bash
npm install
npm run build
python -m http.server 8000
```

From the repository root, open http://localhost:8000/hackathon/open-agentic-web/. Use a static server that sends CORS headers for the public JSON, discovery, and bridge files when testing cross-site calls.

## Deploy

Use Cloudflare Pages with Git integration:
- Repository: `khozakhulile27-netizen/xyfuss-god-mode`
- Production branch: `hackathon/open-agentic-web`
- Root directory: `hackathon/open-agentic-web`
- Build command: `bash build.sh`
- Build output directory: `.`

The build script downloads the pinned upstream runtime and runs the official network builder before compiling TypeScript. The generated `runtime/` and `dist/` folders are build outputs.

The `_headers` file enables public cross-origin reads of the manifest, network, discovery, and bridge artifacts. Confirm the actual response headers and public runtime before using the URL in Devpost. GitHub Pages does not provide a configurable custom-header file; Cloudflare Pages reads `_headers`.

The official browser runtime is pinned to the Cognizant AI Lab agentic-web repository commit in `site.js`. The visitor supplies their own model provider key in the runtime settings; do not paste keys into source code or commit them.

## Public files

- `agent-manifest.json`: public index of this site's agent network.
- `xyfuss_opportunity_network.network.json`: portable agent network definition.
- `links.json` and `.well-known/`: link and discovery metadata.
- `site-actions.js` and `actions-core.js`: browser-local read-only capabilities.
- `bridge/`: public read-only action bridge for other agent sites.
- `src/app.ts`: TypeScript source for the opportunity explorer.
- `dist/app.js`: compiled browser JavaScript, generated by the TypeScript build.

## Devpost judging walkthrough

The Open Agentic Web Challenge evaluates four equally weighted areas: technological implementation, design, potential impact, and quality of the idea. This project is designed to make each area observable rather than relying on claims:

1. **Technological implementation:** open the public `agent-manifest.json`, the resolved `xyfuss_opportunity_network.network.json`, and the browser runtime; then use the assistant to invoke the registered discovery, evidence-screening, and verification-plan actions.
2. **Design:** demonstrate the opportunity explorer, clearly labelled sample records, assistant, model settings, and readable evidence report in a current browser on desktop and mobile.
3. **Potential impact:** demonstrate an open-ended challenge in the Autonomous Challenge Console. Paste a real problem or written brief, inspect requirement extraction, specialist routing, workstreams, the solution plan, and approval gates. Also explain the opportunity-review use case and its evidence limitations.
4. **Quality of idea:** show how a public agent network and read-only bridge make this evidence-review capability discoverable and callable by other agentic websites without exposing private visitor data.

## Submission checklist

Before submitting on Devpost, verify every required item:
- [ ] The project is registered for the Open Agentic Web Challenge and the submission is entered before the deadline.
- [ ] The deployed public HTTPS website works in a current browser without a login or payment barrier.
- [ ] The public manifest, resolved network JSON, runtime, and user interaction interface all load successfully.
- [ ] The visitor can configure a supported LLM/router and key without exposing the key to the site or a peer site.
- [ ] The demo video is publicly visible on YouTube, is shorter than two minutes, shows the running project in a browser, and includes the entrant personally explaining it. Do not use unlicensed third-party marks or copyrighted music.
- [ ] At least one clear screenshot of the deployed website is attached.
- [ ] The written project description explains the problem, what works, what is original, how the open agentic web specification is used, and the current limitations.
- [ ] If Mozilla Otari is used, provide the Otari account email and a short, honest note about one problem encountered and a suggested improvement.

Suggested video sequence (about 90–110 seconds): introduce the real problem; show the public manifest and network; open the website and select the model settings; paste a sample listing; demonstrate the evidence report and checklist; finish by stating what is and is not independently verified.

## Validation still required

Before entering the Devpost URL:
1. Run the official upstream network build/check script against the published network and manifest.
2. Deploy to HTTPS hosting and verify CORS on the manifest, network JSON, discovery files, and bridge.
3. Test the runtime in a current browser using a visitor-controlled provider key.
4. Test that an external agent site can load the network and that consent is shown before any peer interaction.
5. Record the required public YouTube demonstration (under two minutes) with Sidney explaining the running site.

Do not submit until these checks pass.
