# XYFUSS — TIA–TuksNovation Pre-Seed and Seed Fund Readiness Pack

**Prepared:** 19 December 2026  
**Call:** TIA–TuksNovation Pre-Seed and Seed Fund 2026/27  
**Published closing date:** 10 January 2027  
**Status:** Preparation document only. No application has been submitted and no eligibility, funding or award is confirmed.

## 1. Verified call facts

The current 2026/27 call invites eligible technology and innovation entrepreneurs to apply for grant funding and venture-development support. It is intended to advance technology towards commercialisation.

- **Closing date:** 10 January 2027. Late applications are not considered.
- **Information session:** Monday 21 December 2026 at 09:00 South Africa time: https://meet.google.com/mjr-hgbz-fhc
- **Enquiries:** funding@tuksnovation.co.za; +27 12 420 3003.
- **Funding period:** projects should generally be structured over 12–18 months.
- **Pre-Seed focus:** proof-of-concept/prototype development, technology validation, technical feasibility and relevant market research.
- **Seed focus:** further development and optimisation, advanced prototype testing, demonstration, market validation, customer development and commercialisation readiness.
- **Priority alignment:** digital transformation and inclusive innovation explicitly includes AI and digital-economy solutions.
- **Important:** the current call page does not publish a grant amount in the reviewed material. Do not insert an assumed amount.

Official call page: https://tuksnovation.co.za/tia-tn-challenge-2027/

## 2. Initial fit assessment for XYFUSS

### Potential fit

XYFUSS is an evolving AI-enabled software platform. Its current repository contains a Python runtime, a coordinated specialist-agent system, evidence-aware opportunity workflows, and an Open Agentic Web challenge interface. This is a plausible fit for the call's digital-transformation/AI priority.

### What the current engineering evidence supports

At the 19 December 2026 review:

- The Python specialist catalogue and browser challenge handlers use a shared versioned manifest.
- The manifest defines 16 Python agent identities, with 15 mapped to read-only browser handlers and one Python/kernel-only specialist.
- The latest main-branch Python verification workflow completed successfully, including compilation, whitespace checks and the full test suite.
- The Open Agentic Web browser build and challenge test workflows also completed successfully on the specialist-manifest integration PR before merge.

These results establish software engineering and automated-test evidence at the tested commits. They do **not** independently establish customer demand, revenue, commercial traction, cybersecurity certification, independent product validation, or a particular Technology Readiness Level (TRL).

### Funding stream — decision still open

Do not select Seed simply because the repository has many modules or passing tests.

- Consider **Pre-Seed** if the application is primarily for product proof-of-concept, prototype refinement, technical feasibility, structured validation and primary market research.
- Consider **Seed** only if XYFUSS can evidence a sufficiently developed technology and validated commercial opportunity, with credible customer/market evidence and a realistic demonstration or market-entry plan.

The final stream should be confirmed against the application form and TuksNovation's guidance at the 21 December session.

## 3. Eligibility questions requiring written confirmation

The current 2026/27 call page uses the phrase “eligible technology and innovation entrepreneurs” but the reviewed page does not fully spell out the legal-entity and applicant-network rules. Older TuksNovation rules pages may not describe this particular funding call, so do not assume they apply unchanged.

Ask TuksNovation to confirm:

1. Can an independent South African founder apply directly, or must the applicant be a CIPC-registered company/SMME?
2. Is a company outside the University of Pretoria/GIBS student, alumni, staff or partner network eligible for this specific 2026/27 fund?
3. Is TuksNovation incubation mandatory, preferred, or optional?
4. What are the exact Pre-Seed and Seed funding ranges, matching-fund requirements and eligible-cost restrictions?
5. What is the official application submission route and the final list of mandatory supporting documents?
6. What evidence is required to justify the selected TRL and funding stream?
7. What IP declarations, ownership documents, tax/CIPC/B-BBEE/CSD documents, financial statements or director declarations are required?
8. Are there restrictions on applying while another TIA application for the same technology is under assessment? XYFUSS already has an existing TIA SOI; obtain a written answer before submitting overlapping project costs or a duplicate funding request.

## 4. Evidence pack to assemble

Only include evidence that exists and can be verified.

| Evidence item | What to assemble | Status |
|---|---|---|
| Technology description | Concise XYFUSS overview, user problem, target users and product boundary | Draft from existing project material |
| Working prototype | Reproducible demo with a defined input, workflow, output and limitations | Must be packaged and demonstrated |
| Engineering verification | Main-branch commit SHA, GitHub Actions run links, test summary and release notes | CI has passed; capture final links |
| Architecture | Component map, specialist manifest, data flow, permissions and human-approval gates | Present in repository; prepare concise diagram/document |
| Market validation | Interview notes, user feedback, letters of interest, pilot requests or customer evidence | Not established by repository tests; collect genuine evidence |
| Competitor analysis | Named alternatives, comparison criteria, pricing where verifiable, differentiation | Prepare with sourced evidence |
| Commercial model | Customer segments, proposed pricing logic, delivery costs and route to market | Needs validation; do not invent sales |
| IP position | Background IP, authorship/contributor records, third-party licences, open-source dependencies and ownership | Review before submission |
| Project plan | Work packages, milestones, responsibilities, dates and measurable deliverables for 12–18 months | Prepare after scope and stream are confirmed |
| Costed budget | Itemised eligible development costs tied to milestones | Do not invent amounts; obtain quotations |
| Risk register | Technical, market, data-protection, security, delivery and IP risks | Draft and validate |
| Legal/administrative pack | CIPC documents, tax status, B-BBEE affidavit/certificate, CSD and financial records if required | Eligibility to confirm; private documents remain outside public GitHub |

## 5. Proposed 12–18 month technical work plan

This is a planning scaffold, not a promise of funding or a final budget.

### Work package 1 — Product requirements and market validation
- Interview target users and document recurring, evidenced problems.
- Select one priority use case and define measurable acceptance criteria.
- Compare the current workflow with credible alternatives.
- Deliverables: validated problem statement, user requirements, competitor matrix and baseline.

### Work package 2 — Core platform reliability and security
- Stabilise installation, configuration, logging, backups and error handling.
- Add reproducible integration tests for the Python kernel and specialist coordination.
- Review authentication, authorisation, secrets handling, data retention and audit trails.
- Deliverables: release candidate, security/threat review, automated test report and installation guide.

### Work package 3 — Evidence-grounded opportunity and research workflows
- Strengthen source provenance, evidence quality checks, duplicate detection and uncertainty reporting.
- Test opportunity verification and research evidence workflows against curated cases.
- Ensure the platform distinguishes a draft, an approval, an attempted action and a verified external outcome.
- Deliverables: benchmark set, evaluation report and traceable work products.

### Work package 4 — Controlled pilot and customer validation
- Run a small pilot with consenting users and clearly scoped data.
- Measure task completion, accuracy, time saved, failure rates and user satisfaction.
- Obtain written feedback and, only where genuine, letters of interest or pilot commitments.
- Deliverables: pilot report, revised product requirements and documented customer evidence.

### Work package 5 — Commercialisation readiness
- Define support, hosting, onboarding, pricing hypotheses and service levels.
- Complete IP/licensing review and a product maintenance plan.
- Prepare a route-to-market and post-project sustainability plan.
- Deliverables: commercialisation plan, cost model, product documentation and next-stage roadmap.

## 6. Questions and talking points for the 21 December information session

1. Confirm eligibility for an independent South African founder and/or a registered company not already incubated at TuksNovation.
2. Ask which funding stream is appropriate for an AI software prototype with automated engineering tests but with customer validation still to be completed.
3. Ask for the current grant ranges, eligible cost categories and budget template.
4. Confirm the required TRL evidence and how software platforms should substantiate their TRL.
5. Confirm the application form, submission portal/email, mandatory attachments and signature requirements.
6. Ask how an existing TIA SOI under assessment should be disclosed and whether any overlap is prohibited.
7. Ask whether a technical demonstration or pitch is required and whether there is a prescribed format.
8. Confirm whether incubation participation or an incubation agreement is required for this call.

## 7. Draft enquiry email

**To:** funding@tuksnovation.co.za  
**Subject:** Eligibility and application guidance — TIA–TuksNovation Pre-Seed and Seed Fund 2026/27

Dear TuksNovation Funding Team,

I am preparing an application for the TIA–TuksNovation Pre-Seed and Seed Fund 2026/27 for XYFUSS, an AI-enabled software platform being developed in South Africa.

Before completing the application, could you please clarify:

1. Whether an independent South African founder or a registered company outside the University of Pretoria/GIBS network may apply directly to this specific call.
2. Whether TuksNovation incubation is mandatory or preferred.
3. The current Pre-Seed and Seed funding ranges and the eligible-cost rules.
4. The evidence required to support the selected Technology Readiness Level and funding stream.
5. The official submission method and complete list of mandatory supporting documents.
6. How applicants should disclose an existing TIA Statement of Interest for the same technology that is currently under assessment, and whether this creates any restriction on applying to this separate call.

I would also appreciate confirmation of whether these questions can be addressed during the information session scheduled for 21 December 2026 at 09:00.

Thank you for your guidance.

Kind regards,  
XYFUSS Project Applicant

## 8. Submission integrity and approval gates

- Do not claim revenue, customers, pilots, endorsements, awards, IP protection or independent validation unless documentary evidence exists.
- Do not invent TRL, grant amount, budget, team credentials or partner commitments.
- Do not submit an application or sign an agreement without the applicant's review and explicit approval.
- Do not publish identity documents, bank details, tax records, private correspondence or confidential business records in this repository.
- Do not pay an intermediary or release fee without independent confirmation from TuksNovation through its official contact details.
- Preserve the existing TIA SOI; do not create a duplicate application without written direction from TIA.

## 9. Official references

- Current 2026/27 call: https://tuksnovation.co.za/tia-tn-challenge-2027/
- TuksNovation contact page: https://tuksnovation.co.za/contact/
- TuksNovation general rules (older general programme rules; confirm applicability to this call): https://tuksnovation.co.za/rules/
- TIA application checklist: https://www.tia.org.za/application-checklist/
- TIA funding portal: https://funding.tia.org.za/gateway
