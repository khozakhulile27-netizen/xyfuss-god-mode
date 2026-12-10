# XYFUSS Open Agent Network

A browser-first opportunity review website for the Open Agentic Web Challenge.

## Current scope

- Responsive opportunity review interface.
- Three clearly labelled synthetic example briefs (not live vacancies).
- Public agent manifest, portable JSON network definition, link metadata, and discovery files.
- Official Cognizant AI Lab browser runtime, pinned to a specific upstream commit.
- Visitor-selected model routing through AI model settings (bring your own key).
- Read-only actions for sample discovery, wording-based listing screening, and checklist generation.
- A public action bridge that shares only those read-only capabilities; no user accounts or private data are shared.

It does **not** verify employers, live vacancy availability, company registration, identity, or payments. It does not submit applications or contact employers. A screening result is not a fraud verdict or a guarantee of safety. The sample opportunities are synthetic demonstration records.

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
- Build command: `npm install --no-audit --no-fund && npm run build`
- Build output directory: `.`

The `_headers` file enables public cross-origin reads of the manifest, network, discovery, and bridge artifacts. Confirm the actual response headers and public runtime before using the URL in Devpost. GitHub Pages does not provide a configurable custom-header file; Cloudflare Pages reads `_headers`.

The official browser runtime is pinned to the Cognizant AI Lab agentic-web repository commit in `site.js`. The visitor supplies their own model provider key in the runtime settings; do not paste keys into source code or commit them.

## Public files

- `agent-manifest.json`: public index of this site's agent network.
- `xyfuss_opportunity_network.network.json`: portable agent network definition.
- `links.json` and `.well-known/`: link and discovery metadata.
- `site-actions.js` and `actions-core.js`: browser-local read-only capabilities.
- `bridge/`: public read-only action bridge for other agent sites.
- `src/app.ts`: TypeScript source for the opportunity explorer.
- `app.js`: compiled browser JavaScript.

## Validation still required

Before entering the Devpost URL:
1. Run the official upstream network build/check script against the published network and manifest.
2. Deploy to HTTPS hosting and verify CORS on the manifest, network JSON, discovery files, and bridge.
3. Test the runtime in a current browser using a visitor-controlled provider key.
4. Test that an external agent site can load the network and that consent is shown before any peer interaction.
5. Record the required public YouTube demonstration (under two minutes) with Sidney explaining the running site.

Do not submit until these checks pass.
