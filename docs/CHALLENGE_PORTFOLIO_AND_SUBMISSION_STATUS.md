# XYFUSS Challenge Portfolio and Submission Status

**Reviewed:** 27 December 2026
**Primary repository:** `khozakhulile27-netizen/xyfuss-god-mode`

This register distinguishes completed code integration from external challenge submission. A merged pull request is not the same as a completed competition submission.

## 1. Kaggle — PetFinder.my: AI Fur Good

- **Platform:** Kaggle — https://www.kaggle.com/competitions/petfinder-ai-fur-good
- **Organiser:** PetFinder.my.
- **Task:** build a working digital fundraising system powered by data science or machine learning to help animal shelters and rescuers raise funds for animal care.
- **Published dates:** entry deadline 21 February 2027; final submission deadline 28 February 2027.
- **Allowed product forms:** standalone website/mobile app or an add-on, plugin or service integrated with PetFinder.my.
- **Data:** provided PetFinder.my starter datasets, external data, synthetic data or a combination; explain how the data is used and how outputs are produced.
- **Quality constraints:** the model must do meaningful work and inference/hosting costs should remain affordable for PetFinder.my, shelters and rescuers.
- **Award tracks:** main digital fundraising system; low-cost deployment; community engagement with abuse/bot filtering; and premium features useful to pet owners.
- **Participation status:** user-reported as joined; Kaggle account entry and team status have not been independently verified.
- **Repository status:** no Kaggle-specific implementation, dataset manifest, model/evaluation pipeline or submission evidence was located in the checked branch on 27 December 2026. Do not claim engineering integration or submission completion yet.

### Proposed build and evidence sequence

1. Confirm the Kaggle competition entry and read the current competition rules, dataset description, licences and submission format.
2. Select one narrow fundraising problem and define measurable success criteria.
3. Create a documented dataset manifest with provenance, permitted use and data-quality checks.
4. Build a reproducible baseline and model pipeline; separate training, validation and final evaluation data.
5. Demonstrate a working fundraising experience and explain the model's actual contribution. Use a simulated payment journey unless a permitted, authorised payment integration is explicitly approved.
6. Measure model quality, inference/hosting cost, accessibility, privacy and abuse resistance.
7. Prepare the required competition submission and verify Kaggle's receipt before changing status to submitted.

## 2. Cognizant Open Agentic Web Challenge

- **Platform:** Devpost — https://cognizant-agenticweb.devpost.com/
- **Organizer:** Cognizant, with Cognizant AI Lab and ecosystem partners.
- **Project:** XYFUSS — Open Agentic Web Network.
- **Submission deadline:** 11 January 2027, 08:00 Pacific Standard Time = **16:00 UTC / 18:00 South Africa time**.
- **Judging period:** 11–18 January 2027.
- **Official rules:** https://cognizant-agenticweb.devpost.com/rules
- **Specification repository:** https://github.com/cognizant-ai-labs/agentic-web
- **Upstream commit pinned during challenge work:** `7d99d6361743812963d071c65705a151e1e09293`.

### Current status

**Code integrated into main; competition submission not yet complete.**

- The Open Agentic Web challenge implementation was integrated from `hackathon/open-agentic-web` through PR #43 into the global agent-ecosystem branch.
- The global agent ecosystem and challenge implementation were integrated into `main` through PR #44.
- The challenge workflow passed specialist/challenge tests and TypeScript compilation on the final integration revision.
- The Python verification workflow, including module compilation, patch-whitespace checks and the complete test suite, passed on the final integration revision.
- The network JSON and canonical HOCON definitions were aligned to the same 15-handler challenge configuration.
- GitHub Pages deployment succeeded on 27 December 2026 from merge commit `1b3d2259e63242e27953773bbb637794f8623360`. GitHub Actions reported deployment success and the Pages environment URL as `https://khozakhulile27-netizen.github.io/xyfuss-god-mode/`. The artifact publishes the challenge site at the root, the public portfolio at `/portfolio/`, and the judge demo at `/public-agentic-demo/`. A successful deployment is not proof of live browser conformance; the public URLs still need smoke testing and official conformance/partner checks.
- The official live-site conformance check has not yet been run against a public URL.
- The Devpost submission has not yet been made.

### Submission requirements

Before submitting, complete and verify every item below:

1. **Public HTTPS website:** deploy the project and keep it publicly accessible, free to test and unrestricted through the judging period.
2. **Public agent network:** publish a conforming network JSON file describing agents and capabilities.
3. **Browser runtime:** publish the runtime needed to execute the network in a current browser.
4. **Working interface:** let users or agents interact with the network; ensure the behaviour shown in the demo matches the deployed project.
5. **Official conformance:** from the Cognizant AI Labs repository, run:
   `node conformance/check_site.mjs https://YOUR-PUBLIC-SITE/`
   Use Node.js 22 or newer and Chrome/Chromium. Run the full browser check, not only the files-only check. The check exercises the published files and browser behaviour, including grounded capability use, approval before irreversible actions and safe routing of the visitor's model key. It can make one real model request when a dedicated conformance key is supplied; without that optional key, that one request is skipped.
6. **Partner access:** run the upstream `check_partner.mjs` against the public site to verify CORS and public-file access from another website.
7. **Text description:** explain the real problem, intended users, features and what was significantly updated during the submission period.
8. **Demo video:** less than two minutes, show the project running in a browser, and include the entrant personally explaining it. Upload it publicly to YouTube. The entrant's explanation must not be AI-generated. Do not use unlicensed third-party trademarks or copyrighted music/material.
9. **Screenshots:** provide one or more screenshots of the deployed website.
10. **Otari disclosure, if used:** provide the email associated with the Otari account and briefly describe one problem encountered and how Otari could improve.
11. **Devpost submission:** enter the public website URL, text description, public YouTube link and screenshots before the deadline.

### Engineering notes and remaining integration

- The canonical architecture defines 15 domain specialists, with Central Intelligence as a separate coordinating layer. The Python runtime registers those 15 specialists plus one kernel-only World Information handler; the browser challenge exposes the 15 domain specialists.
- The browser challenge contains 15 bounded, deterministic, read-only specialist handlers. These are not 15 independent autonomous LLM sessions.
- The Python kernel and browser challenge load the shared versioned `specialist-manifest.json`. It defines 15 browser-facing specialist handlers and 16 Python identities, including one Python/kernel-only World Information specialist. Central Intelligence is a coordinator, not an additional specialist. The 15 browser handlers are deterministic, bounded, read-only handlers—not 15 independent autonomous LLM sessions.
- The challenge app's public network and browser runtime must be tested against the exact upstream specification before judging. Passing local unit tests does not prove that the live site conforms.

## 3. Novartis — Breast Cancer Progression Prediction

- **Platform:** Kaggle — https://www.kaggle.com/competitions/novartis-breastcancer
- **Organizer:** Novartis.
- **Task:** rank relative risk of earlier breast-cancer progression/worsening from permitted early clinical records.
- **Published dates:** competition start 17 December 2026; entry and team-merger deadline 11 March 2027; final submission deadline 18 March 2027 (11:59 PM UTC).
- **Participation status:** recorded as joined in the XYFUSS challenge register; Kaggle account/rules acceptance must still be confirmed by the owner.
- **Repository status:** no competition-specific dataset pipeline, trained model, validation results or accepted submission was located in the checked branch on 27 December 2026.
- **Required work:** read the official data dictionary, evaluation metric, submission schema and code-competition runtime rules; profile data without exposing patient records; build a reproducible baseline and leakage-aware model; report metric, error analysis and limitations; produce the exact Kaggle submission format.
- **Safety:** clinical data must not be copied into public repository files, logs or documentation. Predictions are for competition evaluation only, not diagnosis, treatment or clinical decision-making.

## 4. `spec-rego` — possible make.fun coding challenge

- **Repository:** https://github.com/khozakhulile27-netizen/spec-rego
- **Campaign page described in its README:** https://make.fun/desk/spec-rego
- The README describes a 96-leaf implementation effort to reproduce Rego behaviour in dependency-free JavaScript ES modules, matching OPA v1.23.0.
- Repository inventory at this review found only the `main` branch and no pull requests.
- **Participation status is unconfirmed.** Treat this as a candidate contribution project, not a confirmed entered competition or guaranteed paid opportunity.

Participation status is unconfirmed; keep this as a candidate opportunity, not one of the three recorded joined challenges. If the user later confirms active participation, preserve the campaign's strict contribution rules:

1. Read `DESIGN.md` and follow its layer and import contracts.
2. Work only on a leaf whose parent dependencies have landed and whose wave has been posted.
3. Replace only that leaf's implementation and permitted private helpers/tests/docs.
4. Submit exactly one leaf or one complete claim group per pull request.
5. Do not touch another leaf's files or special-case hidden tests.
6. Preserve upstream copyright and licence notices for any lawful ported code.

Keep `spec-rego` separate from the XYFUSS runtime. XYFUSS may track it as an external coding opportunity and retain reusable engineering lessons, but should not copy the whole Rego implementation into the core kernel.

## 5. Next execution order

1. Smoke-test the deployed GitHub Pages site, portfolio, public demo, manifest/network JSON and static assets from a browser.
2. Run the official live-site conformance and partner checks; fix every reported failure.
3. Align the Python and browser specialist catalogues through a shared, versioned manifest.
4. Prepare the project description, screenshots and a personally recorded sub-two-minute YouTube demonstration.
5. Submit the Devpost entry before 11 January 2027, 18:00 South Africa time.
6. Confirm whether `spec-rego` is an active campaign the user intends to pursue before selecting a leaf or opening a pull request.

## 5. Safety and truthfulness

- Never claim the Devpost entry is submitted until the submission page confirms it.
- Never claim the live website passes conformance until the official check reports PASS against the public URL.
- Never publish API keys, personal account details, private application numbers or credentials in this repository.
- Keep human approval for irreversible external actions.
