# XYFUSS — DELTAS Africa Platform
## Draft research concept note for consortium discussion

**Status:** Early concept for partner discussion only; not an application and not yet checked against the full RFP.  
**Proposed track:** AI and data-driven approaches for discovery research.  
**Proposed role:** African technology and research-infrastructure partner in an eligible, African-led consortium.  
**Applicant/lead institution:** To be identified.  
**Country base:** South Africa; consortium eligibility and geographic scope must be confirmed in the RFP.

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

**XYFUSS technology partner:** Subject to eligibility and consortium agreement, contribute platform engineering, evidence provenance, AI workflow integration, technical documentation, training and software evaluation.

**Independent evaluation:** Domain scientists, biostatisticians, research-methods experts and responsible-AI specialists should validate the study design and outputs.

The lead scientific institution must own the research question, scientific interpretation, ethics and research leadership. XYFUSS should not substitute for a qualified research team.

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

## 12. Immediate decisions required

1. Obtain the complete DELTAS Africa Platform RFP and confirm the exact AI track scope, eligibility, consortium composition, country requirements, grant size, duration, co-funding rules and EOI deadline.
2. Identify a South African or other eligible African university/research institute willing to lead.
3. Select the research domain with scientists and data custodians.
4. Agree XYFUSS's formal role, IP, licensing, budget and data-governance responsibilities.
5. Register for the SFA Foundation applicant webinar announced for 20 January 2027, 14:00–16:00 EAT (15:00–17:00 South Africa time).
6. Build the EOI only from verified RFP requirements and confirmed partner commitments.

## 13. Important qualification

The US$83 million announced for the broader platform is not an individual grant amount or a guaranteed allocation to the AI track. Funding availability, award size, duration, eligible costs and selection conditions must come from the official RFP.

**Enquiry contact in the announcement:** Deltas@scienceforafrica.foundation
