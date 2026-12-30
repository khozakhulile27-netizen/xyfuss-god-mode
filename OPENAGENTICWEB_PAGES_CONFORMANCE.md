# Open Agentic Web — GitHub Pages deployment and conformance verification

## Issue
khozakhulile27-netizen/xyfuss-god-mode#50 — Publish Open Agentic Web site and pass official live conformance checks

## Verification results

### 1. GitHub Pages settings (repository Settings → Pages)
- Site enabled: yes
- Build/deployment source: GitHub Actions (workflow)
- Source branch: `main`, path `/`
- HTTPS enforced: yes
- Public site URL: https://khozakhulile27-netizen.github.io/xyfuss-god-mode/

### 2. Deployment workflow permissions
File: `.github/workflows/deploy-xyfuss-pages.yml`

Required permissions are present:
```yaml
permissions:
  contents: read
  pages: write
  id-token: write
```

### 3. Deploy workflow run
The deploy workflow `deploy-xyfuss-pages.yml` has completed successfully on pushes to `main` (most recently 2026-12-27, run #9, conclusion: success). The GitHub Pages artifact is deployed and live.

`workflow_dispatch` trigger is declared in the workflow (`workflow_dispatch:`). It requires admin rights to trigger manually; the site is already deployed via the push trigger.

### 4. Deployed HTTPS URL serves public files
All required public files return 200:

| File | Status |
|------|--------|
| `index.html` | 200 |
| `agent-manifest.json` | 200 |
| `xyfuss_opportunity_network.network.json` | 200 |
| `links.json` | 200 |
| `runtime/index.js` | 200 |
| `runtime/action-bridge.js` | 200 |
| `dist/app.js` | 200 |
| `_headers` | 200 |
| `.nojekyll` | 200 |

### 5. CORS / public-file access (upstream `check_partner.mjs`)
Ran against the deployed network URL with `--origin` set to the site origin:

```
OK: https://khozakhulile27-netizen.github.io/xyfuss-god-mode/xyfuss_opportunity_network can be called from https://khozakhulile27-netizen.github.io.
```

Exit code 0 (no errors). CORS `Access-Control-Allow-Origin: *` is present on the manifest and network file.

### 6. Official Cognizant AI Labs conformance check
Command:
```
node conformance/check_site.mjs https://khozakhulile27-netizen.github.io/xyfuss-god-mode/ --chrome /usr/bin/google-chrome
```
Node v22.22.2, Chrome/159.0.8154.112.

Result: **PASS**.

All file checks pass (S1, S2, M1–M5, L1, N1–N12, F1, R1). All page checks pass (P1 `page.runs`, P3 `page.grounded`, P4 `page.asks`, P5 `page.partner`, P6 `page.key`). P2 `page.model` reports INFO only — the real model request was skipped because no conformance key was set, which the check allows and does not fail the site.

Final line:
```
Result: PASS. The files and the page meet the Stage 1 criteria. The check skipped the real model request (no key was set), so it didn't confirm that a real model accepts the page's requests.
```

Tested URL: https://khozakhulile27-netizen.github.io/xyfuss-god-mode/

### 7. Errors fixed
None. All Stage 1 conformance checks pass on the first run.

## Tested URL
https://khozakhulile27-netizen.github.io/xyfuss-god-mode/

## Claim
/claim #50
