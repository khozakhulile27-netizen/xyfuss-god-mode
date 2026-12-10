# XYFUSS Open Agent Network

A browser-first opportunity review website for the Open Agentic Web Challenge.

## Current scope

This first implementation provides:
- a responsive opportunity review interface;
- three clearly labelled synthetic example briefs (not live vacancies);
- a public JSON agent-network definition and manifest;
- a browser runtime loaded from the official Cognizant AI Lab agentic-web project;
- user-selected model routing through the runtime's AI model settings;
- read-only tools for sample discovery, wording-based listing screening, and checklist generation.

It does **not** verify employers, live vacancy availability, company registration, identity, or payments. It does not submit applications or contact employers. A screening result is not a fraud verdict or a guarantee of safety.

## Run locally

Node.js 22 or newer is recommended by the upstream Open Agentic Web project.

```bash
npm install
npm run build
python -m http.server 8000
```

Open http://localhost:8000/hackathon/open-agentic-web/ from the repository root, or serve this folder directly with a static server that adds CORS headers to public JSON files.

The official browser runtime is pinned to the Cognizant AI Lab agentic-web repository commit in `site.js`. The visitor supplies their own model provider key in the runtime settings; do not paste keys into source code or commit them.

## Public files

- `agent-manifest.json`: public index of this site's agent network.
- `xyfuss_opportunity_network.network.json`: portable agent network definition.
- `links.json`: network link metadata.
- `site-actions.js`: browser-local, read-only actions available to the agent.
- `src/app.ts`: TypeScript source for the opportunity explorer.
- `app.js`: compiled browser JavaScript.

## Validation still required

Before entering the Devpost URL, validate the published files with the current official scripts, check that the browser runtime boots on the deployed origin, verify the required CORS headers, and record a real browser demo. Do not submit until these checks pass.
