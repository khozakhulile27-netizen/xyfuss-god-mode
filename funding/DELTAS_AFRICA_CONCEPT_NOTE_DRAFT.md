# XYFUSS — DELTAS Africa Platform
## Draft research concept note for consortium discussion

**Status:** Working EOI concept checked against the official DELTAS Africa Platform RFP issued 18 December 2026. Not submitted. The application must be led by an eligible African research institution and senior researcher.
**Proposed track:** Track D — AI and Data-Driven Approaches for Discovery Research, focused on human biology, population health or disease in African populations.
**Proposed role:** XYFUSS as a potential private-sector collaborating institution providing defined AI/data infrastructure and engineering support. The RFP states that collaborating institutions do not receive direct grant funding.
**Applicant/lead institution:** To be identified.
**Country base:** South Africa; Track D is pan-African. The lead institution and funded partner institutions must meet the RFP's institutional and consortium eligibility rules.

## 1. Working title

**XYFUSS: An Evidence-Grounded, Multi-Agent Research Intelligence Platform to Strengthen African Discovery Research**

## 2. Problem statement

African research teams work across fragmented publications, datasets, institutional repositories, protocols and policy materials. Finding relevant evidence, assessing source quality, tracing contradictory findings, and turning evidence into reproducible research questions can require substantial time and specialist capacity.

The proposed research will investigate whether an auditable, human-supervised AI research workflow can improve evidence discovery, evidence appraisal, research traceability and cross-institutional collaboration for African research teams.

This is a research hypothesis, not a claim that XYFUSS has already demonstrated these outcomes.

## 3. Overall aim

Co-design, implement and rigorously evaluate an African-led, evidence-grounded AI research assistant that helps researchers discover, organise, appraise and trace relevant research evidence while retaining researcher control over scientific interpretation and decisions.

## 4. Research questions

1. Can a multi-agent workflow improve the recall and precision of evidence discovery compared with the partner teams' existing search workflows?
2. Can source provenance, claim-level citations and contradiction detection improve the completeness and auditability of evidence reviews?
3. Under what conditions do researchers find AI-generated evidence maps useful, trustworthy and reproducible?
4. What governance, data-protection, language, connectivity and institutional-capacity requirements are necessary for responsible deployment across participating African institutions?

## 5. Proposed work packages

### WP1 — Co-design and research governance
- Select a specific research domain with the lead scientists and participating institutions.
- Map researcher workflows, data sources, users and decision points.
- Establish ethics, data governance, access controls, consent and responsible-AI oversight.
- Agree a preregistered evaluation protocol and baseline.

### WP2 — Evidence discovery and provenance
- Build connectors only for approved open or institutionally authorised sources.
- Preserve source identifiers, timestamps, retrieval methods and licensing restrictions.
- Create claim-to-source traceability and transparent uncertainty labels.
- Prevent unsupported synthesis and clearly expose missing or conflicting evidence.

### WP3 — Multi-agent research workflow
- Evaluate specialised agents for literature discovery, source appraisal, evidence extraction, contradiction detection and synthesis.
- Require human review for scientific conclusions and consequential actions.
- Record reproducible workflow versions, prompts/configurations and audit trails.

### WP4 — Validation and comparative evaluation
- Use a curated benchmark developed and adjudicated by domain researchers.
- Compare the platform with the existing standard workflow.
- Measure precision, recall, source coverage, citation correctness, time-to-evidence-map, reproducibility, usability and subgroup performance.
- Independently review errors, hallucinations, bias and unsafe outputs.
- Do not treat model confidence as scientific validation.

### WP5 — Capacity strengthening and translation
- Train African research staff and early-career researchers in responsible AI, evidence appraisal and reproducible workflows.
- Co-produce open methods, training materials and policy-facing knowledge products where permitted.
- Develop a sustainability plan led by participating African institutions.

## 6. Existing XYFUSS capabilities to assess

The main XYFUSS-GOD-MODE repository has an evolving Python kernel and includes work on research evidence, world information, data quality, source-aware discovery and multi-agent coordination. Prior engineering records report a 14-specialist kernel and a broad test suite; these must be revalidated at the exact proposal baseline.

Candidate capabilities for a technical due-diligence review:
- Research Evidence Agent and contradiction matching.
- World Information Agent.
- Central Intelligence and specialist-agent coordination.
- Evidence and capability registries.
- Data profiling and source-aware collection.
- Auditability, uncertainty handling and human approval boundaries.

These are candidate building blocks. Their maturity, performance, security and research suitability must be independently assessed before they are described as validated project outputs.

## 7. Evaluation framework

The consortium should define baseline and target values after WP1. Proposed measures include:

- Evidence retrieval precision and recall against an expert-labelled benchmark.
- Citation correctness and proportion of claims traceable to primary sources.
- Rate and severity of unsupported or contradictory outputs.
- Researcher time required to produce a reviewable evidence map.
- Reproducibility across users, institutions and repeated runs.
- Usability, accessibility and researcher trust.
- Participation and training outcomes across institutions and career stages.

No numerical impact targets should be invented before baseline measurement.

## 8. Consortium model and roles

**Lead hub:** An established African university or research institution with a recognised scientific lead in the chosen discovery-research domain, research governance capacity and grant-management capability.

**Research spokes:** African universities, public research institutes, relevant laboratories, data custodians and domain-specific research groups.

**Lead institution and Lead Applicant:** One eligible African university, research institution or other research-performing organisation must act as the hub. Its Lead Applicant must be an African national or permanent resident, hold an academic/research or equivalent professional position, be a senior established researcher with a track record of leading programmes and budgets, and hold a permanent or fixed-term appointment at the eligible institution.

**Funded partner institutions:** The consortium must include two to four partner institutions, each based in a different African country from the other funded institutions. The consortium has a maximum of five funded institutions including the lead. Partners must have the research, governance and financial capacity to deliver their assigned work.

**Policy/public stakeholder:** At least one relevant implementation, policy, regulatory or public-sector stakeholder must be engaged from programme inception. This stakeholder is not counted toward the five funded institutions.

**XYFUSS technology contributor:** A private-sector entity may participate as a collaborating institution if it has a defined scientific or technical contribution. The RFP states that collaborating institutions do not receive direct funding under the award. Any role, IP, licensing, procurement or service arrangement must therefore be agreed transparently with the lead institution and comply with the RFP.

**Independent evaluation:** Domain scientists, biostatisticians, research-methods experts and responsible-AI specialists should validate the study design and outputs.

The lead scientific institution must own the research question, scientific interpretation, ethics and research leadership. XYFUSS should provide a clearly scoped technical contribution, not replace the research team.

## 9. Ethics, data governance and responsible AI

- Use only public, open, licensed or explicitly authorised data.
- Respect institutional access controls, copyright, database terms and data sovereignty.
- Obtain ethics approval where human participants, sensitive data or health research require it.
- Minimise personal data and define retention, access, incident response and deletion rules.
- Maintain audit logs and claim-level provenance.
- Disclose model limitations and evaluate bias and performance across relevant settings.
- Keep final scientific judgement with qualified researchers.
- Do not use the system for diagnosis, treatment decisions or automated clinical decisions under this concept.

## 10. Expected outputs

Subject to RFP fit and consortium agreement:
- A validated prototype and documented research workflow.
- An expert-labelled evidence-discovery benchmark or evaluation dataset, subject to permissions.
- Peer-reviewed research outputs and reproducible methods.
- Training materials and capacity-strengthening activities.
- Researcher and institutional evaluation reports.
- Policy and translation products where supported by the findings.
- A sustainability and responsible-maintenance plan.

## 11. Key risks and mitigations

| Risk | Mitigation |
|---|---|
| No eligible scientific lead or consortium | Secure a qualified African institutional hub before submitting. |
| Research scope too broad | Select one scientifically meaningful domain and bounded research question with partners. |
| Inadequate or restricted data access | Confirm source permissions and data agreements before implementation. |
| AI errors or fabricated citations | Ground outputs in retrievable sources, benchmark independently and require human verification. |
| Weak evidence of impact | Establish baseline, comparison workflow and preregistered measures. |
| Platform not mature enough | Conduct a technical readiness and security review; scope a realistic prototype. |
| Unequal institutional participation | Co-design governance, budgets, training and leadership across hub and spokes. |

## 12. Verified RFP requirements and immediate actions

1. **Choose a specific Track D human-health research question.** A general-purpose AI platform proposal is not enough. The research must use AI/data-driven methods to generate new knowledge about human biology, population health or disease in African populations.
2. **Secure an eligible lead institution and senior Lead Applicant.** The Lead Applicant must meet the RFP's nationality/residency, senior-researcher, appointment and track-record requirements.
3. **Build the consortium.** Confirm one lead institution plus two to four funded partner institutions, each in a different African country, and engage a relevant policy, regulatory, implementation or public-sector stakeholder from inception.
4. **Agree XYFUSS's role.** The company may be considered as a private-sector collaborating institution with a defined technical contribution, but collaborating institutions do not receive direct grant funding under this award.
5. **Prepare the EOI pack.** Required items include the online EOI form, CVs for the Lead and partner applicants (maximum five pages each), single-track selection, partner support letters, institutional support letters and an indicative budget.
6. **Submit through the SFA Foundation Fluxx Grant Management System.** The EOI window runs from 18 December 2026 to 19 February 2027 at 14:00 EAT (13:00 South Africa time). Only submissions through the designated system within the window are considered.
7. **Attend the applicant webinar.** The official page lists 20 January 2027, 14:00–16:00 EAT (13:00–15:00 South Africa time).
8. **Contact the DELTAS Africa Programme Management Unit** for call-specific questions: Deltas@scienceforafrica.foundation.

## 13. Funding and source qualification

The RFP sets a ceiling of up to US$6 million, inclusive of indirect costs, for Tracks A–D, for up to 60 months. This is a consortium award made through the eligible lead institution; it is not an individual grant or a guaranteed payment to XYFUSS or its company. Track D anticipates one to two consortia. The award depends on competitive assessment and due diligence.

Official sources:
- Call overview: https://scienceforafrica.foundation/funding/deltas-africa-platform-expanding-african-led-research-and-accelerating-translation-impact
- Full RFP: https://scienceforafrica.foundation/sites/default/files/2026-12/DELTAS-Africa-RFP-2026%20(2).pdf

**Enquiry contact:** Deltas@scienceforafrica.foundation
