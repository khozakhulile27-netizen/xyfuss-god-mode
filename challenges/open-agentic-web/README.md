# Cognizant — Open Agentic Web Challenge

**Official Devpost:** https://cognizant-agenticweb.devpost.com/
**Official rules:** https://cognizant-agenticweb.devpost.com/rules
**Specification:** https://github.com/cognizant-ai-labs/agentic-web
**Submission deadline:** 11 January 2027, 18:00 South Africa time
**Judging period:** 11–18 January 2027

## Competition objective

Deliver a working open-agentic website built with standard web technologies and conforming to the specification published by Cognizant AI Lab. The site must be publicly accessible, work consistently in a current browser, and behave as represented in the submission.

## Mandatory deliverables

1. Public HTTPS website URL.
2. Public, conforming JSON file describing the agent network and its capabilities.
3. Browser runtime that executes the network.
4. Interface for users or agents to interact with the network.
5. Public judge access free of charge and without restrictions through the judging period.
6. Project description explaining the problem, functionality and significant updates made during the submission period.
7. Public YouTube demonstration shorter than two minutes, showing the live browser project and including the entrant personally explaining it.
8. One or more screenshots of the website.
9. If Mozilla Otari is used, required account-email and honest experience disclosure.

Stage one is a pass/fail conformance gate. Stage two evaluates technological implementation, design, potential impact and quality of idea equally.

## Existing XYFUSS implementation

The primary implementation is in `hackathon/open-agentic-web/`. Its README documents the browser runtime, manifest/network files, public read-only bridge, specialist actions and local build process. GitHub Actions successfully deployed the GitHub Pages artifact on 27 December 2026. This confirms the deployment job, not live browser usability or official conformance; those still require separate checks.

## Remaining delivery sequence

1. Confirm the exact pinned upstream specification/runtime revision.
2. Resolve hosting and publish the site over HTTPS.
3. Verify the manifest, network JSON, runtime, interaction UI and required CORS/public-file access.
4. Run the official full browser conformance checker against the public URL.
5. Run the partner/CORS check from a second origin.
6. Test current desktop and mobile browsers, visitor-controlled model-key handling, peer consent and fail-closed behaviour.
7. Capture real screenshots from the deployed build.
8. Record the entrant's own sub-two-minute explanation and upload it publicly to YouTube.
9. Complete the Devpost form and verify the submission receipt.

## Current verified build status

- Existing browser implementation and local tests are documented in the repository.
- GitHub Pages deployment succeeded on 27 December 2026. The published base URL is `https://khozakhulile27-netizen.github.io/xyfuss-god-mode/`, with the portfolio at `/portfolio/` and the public judge demo at `/public-agentic-demo/`. Complete a browser smoke test before claiming the pages are independently verified.
- No successful live conformance result or completed Devpost submission has been verified.
- The public project can be available to judges without exposing the private XYFUSS owner dashboard or its data. Keep judge-facing access limited to the public challenge project.

## Acceptance gates

- [x] GitHub Pages deployment workflow completed successfully (27 December 2026).
- [ ] Browser smoke test confirms the public pages, network JSON and runtime load.
- [ ] Public network JSON and runtime load from the deployed site.
- [ ] Official full conformance check passes.
- [ ] Partner/CORS check passes.
- [ ] Working browser interaction matches the demo.
- [ ] Judge access is free and unrestricted for the judging period.
- [ ] Screenshots and entrant-narrated YouTube demo are ready.
- [ ] Devpost submission receipt is verified.
