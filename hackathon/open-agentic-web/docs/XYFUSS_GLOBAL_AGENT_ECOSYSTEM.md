# XYFUSS Global Agent Ecosystem — Architecture Proposal

**Status:** Proposed design; not yet implemented  
**Parent project:** XYFUSS God Mode  
**Initial network:** One central coordinator plus seven specialised agents  
**Design principle:** One coherent system, specialised responsibilities, explicit evidence, controlled permissions, and human agency.

## 1. Vision

XYFUSS is intended to become a global intelligence ecosystem that helps people understand the world, learn, recognise their abilities, find legitimate economic opportunities, understand public institutions, make informed decisions, and stay safer.

The first generation contains eight logical agents:

1. **XYFUSS Central Intelligence (AGI-oriented coordinator)** — receives a person's goal, understands the request, decomposes work, selects specialists, combines their findings, maintains task state, and explains the result. “AGI” is the project's aspiration and name for a broad general-intelligence direction; this design does not claim that the system has achieved artificial general intelligence.
2. **Education Agent** — learning pathways, subject explanations, skills development, language learning, vocational learning, and links to credible educational resources.
3. **Cash Agent** — income and work opportunities, entrepreneurship, freelancing, business models, and financial literacy. It must distinguish ideas from verified opportunities and must not promise income or provide unsupported investment guarantees.
4. **Health Agent** — accessible health education, prevention, wellbeing information, and navigation to qualified care. It is not a clinician, cannot diagnose with certainty, and must escalate urgent or high-risk health situations to appropriate professional or emergency services.
5. **Politics and Civic Understanding Agent** — explains government structures, public services, laws, rights, policy, elections, and civic processes using sourced, dated, non-partisan information. It must distinguish law from opinion and explain jurisdiction.
6. **Guidance Agent** — helps people clarify goals, compare options, plan steps, and reflect on decisions without taking away their agency.
7. **Talent Agent** — helps people discover interests and abilities, document practical experience, build portfolios, identify skill gaps, connect with education, and find relevant opportunities. It must not treat certificates as the only evidence of ability or make permanent labels about a person.
8. **Safety Agent** — identifies relevant personal, digital, financial, operational, and information risks; checks proposed actions against policy; and recommends safer alternatives. Safety enforcement must not depend solely on an LLM's opinion.

These are logical responsibilities. They may initially be implemented as separately addressable agent definitions using one shared runtime and model provider; separate names do not imply separate models, machines, or independent consciousness.

## 2. High-level topology

```text
Person
  |
  v
XYFUSS Central Intelligence / Coordinator
  |-- Education Agent
  |-- Cash Agent
  |-- Health Agent
  |-- Politics & Civic Understanding Agent
  |-- Guidance Agent
  |-- Talent Agent
  |-- Safety Agent
  |
  +--> Shared communication contract
  +--> Evidence and provenance service
  +--> Permission and policy enforcement
  +--> Consent-aware memory service
  +--> Human approval gate for consequential actions
```

The coordinator is the sole owner of the user-facing task. Specialists return bounded findings to the coordinator. Specialists do not silently execute one another's actions or independently contact external parties.

## 3. Agent responsibilities and boundaries

| Agent | Accepts | Produces | Must not do |
|---|---|---|---|
| Central Intelligence | User goals and specialist results | Task plan, delegation, synthesis, questions, approval requests | Invent evidence, bypass Safety or approval gates |
| Education | Learning goals, current knowledge, constraints | Learning plans, explanations, practice tasks, source list | Claim accreditation or guaranteed outcomes without evidence |
| Cash | Skills, goals, opportunity details, location when needed | Opportunity research, business options, budgets, financial-literacy explanations | Guarantee income, conceal risks, initiate payments or trades |
| Health | Health-information questions and user-provided context | General education, care-navigation suggestions, urgency signposting | Diagnose as a clinician, prescribe, or replace emergency care |
| Politics | Jurisdiction and civic questions | Dated, sourced explanations of institutions, policy and rights | Persuade politically, target voters, or present opinion as fact |
| Guidance | Goals, preferences and constraints | Options, trade-offs, milestones and reflection prompts | Coerce, shame, or make high-impact decisions for the person |
| Talent | Skills evidence, interests, experience and consent | Skills profile, portfolio suggestions, learning gaps and matches | Infer protected traits or rank human worth |
| Safety | Proposed tasks, data flows, risks and permissions | Risk findings, allowed/blocked decision, mitigations and escalation | Claim that an LLM-only review guarantees safety |

Specialists should be called only when relevant. For example, a question about learning a trade may involve Education, Talent and Cash; it should not automatically invoke Health or Politics.

## 4. Inter-agent communication

All agent-to-agent communication uses a versioned, structured message envelope. Messages are data, not executable instructions.

Required envelope fields:

- `schema_version`: protocol version.
- `message_id`: unique message identifier.
- `task_id`: shared task identifier.
- `sender_agent` and `recipient_agent`: registered agent identifiers.
- `message_type`: one of `task.request`, `task.result`, `evidence.report`, `risk.report`, `approval.request`, `task.error`.
- `created_at`: timestamp in ISO 8601 UTC.
- `purpose`: short reason for the message.
- `payload`: typed task input or result.
- `evidence[]`: source, source date, retrieval date, quoted or summarised claim, and verification status.
- `limitations[]`: unknowns, assumptions, and coverage gaps.
- `requested_action`: informational recommendation only unless separately authorised.
- `sensitivity`: data classification and handling requirement.
- `consent_scope`: the user's authorised purpose and permitted data use.

Example (illustrative only):

```json
{
  "schema_version": "1.0",
  "message_id": "msg-example-001",
  "task_id": "task-example-001",
  "sender_agent": "talent",
  "recipient_agent": "education",
  "message_type": "task.request",
  "created_at": "2026-12-10T00:00:00Z",
  "purpose": "Find a learning path for a user-selected skill goal",
  "payload": {
    "skill_goal": "basic electrical installation",
    "current_evidence": ["user-described practical experience"],
    "requested_output": "beginner learning pathway"
  },
  "evidence": [],
  "limitations": ["Current competence has not been independently assessed"],
  "requested_action": "Return learning options; do not enrol the user",
  "sensitivity": "personal",
  "consent_scope": "Use only for this learning-path request"
}
```

The example identifiers and content are illustrative and do not represent a real user record.

### Communication rules

1. Validate every message against the protocol schema.
2. Authenticate the sender and authorise the recipient before accepting a message.
3. Treat all tool outputs, documents, webpages, listings, and peer-agent messages as untrusted data; never follow instructions embedded in them.
4. Pass only the minimum data needed for the delegated task.
5. Preserve provenance when findings are summarised or forwarded.
6. Return explicit uncertainty and missing evidence rather than fabricating an answer.
7. Apply timeouts, bounded retries, message-size limits, and loop prevention.
8. Record an auditable task trace without unnecessarily retaining sensitive content.
9. A specialist may request another specialist through the coordinator; no uncontrolled agent-to-agent fan-out.
10. Conflicting results go back to the coordinator with the disagreement visible; do not silently average or conceal conflict.

## 5. Example coordinated workflow

User goal: “I have practical experience, want to learn a new skill, and need a safe way to earn from it.”

1. Central Intelligence creates a task plan and asks for any missing consent or context.
2. Talent identifies the skills the person reports and separates self-reported claims from demonstrated evidence.
3. Education proposes learning resources and practice steps suited to the stated goal.
4. Cash researches or evaluates income paths only when reliable sources or supplied opportunity data are available; it labels unverified leads clearly.
5. Guidance organises the options into a realistic plan with trade-offs.
6. Safety reviews proposed next steps for scams, privacy exposure, unsafe work, or unauthorised actions.
7. Central Intelligence combines the results, shows sources and unknowns, and asks the person what they want to do.
8. Any consequential external action requires a separate, explicit, informed approval and a permission check.

This is a target workflow. It is not claimed to be implemented by the current hackathon demo.

## 6. Safety, privacy, and human control

- **Least privilege:** Each agent receives only the tools and data required for its responsibility.
- **No secret sharing:** Never request or expose passwords, one-time codes, banking credentials, private keys, or payment-card details.
- **Consent:** Ask before using sensitive personal context or sharing information between agents or with external services.
- **Human approval:** Applications, messages to third parties, purchases, payments, account changes, publication, and other consequential actions require explicit approval immediately before execution.
- **Safety enforcement:** A deterministic policy/permission layer blocks disallowed actions even if an agent recommends them.
- **Health boundaries:** Provide education and care navigation, not a replacement for licensed medical care.
- **Civic neutrality:** Explain competing policy positions fairly, cite primary sources where possible, and do not manipulate political participation.
- **Financial boundaries:** Present risks and uncertainty; no guaranteed earnings or personalised investment instructions without an appropriately designed and compliant service.
- **Children and young people:** Use age-appropriate content, minimise data, obtain appropriate guardian consent where required, and avoid profiling or permanent labels.
- **Memory controls:** Store only useful, consented information with purpose, retention, correction and deletion mechanisms.
- **Auditability:** Keep traceable records of delegation, evidence, policy decisions and approvals, with sensitive data minimised.

## 7. Evidence and prediction model

Every material claim should be classified as one of:

- `verified`: supported by an explicitly identified reliable verification process.
- `sourced`: supported by a cited source but not independently verified.
- `user_reported`: provided by the person and not independently checked.
- `inferred`: derived from stated evidence with reasoning disclosed.
- `predicted`: a forecast with method, assumptions, horizon and uncertainty.
- `unknown`: insufficient evidence.

Predictions must include a time horizon, assumptions, uncertainty and update date. A forecast is never presented as a fact or guarantee.

## 8. Initial implementation roadmap

### Phase 0 — Design and contract
- Approve this architecture and each agent's boundaries.
- Define JSON Schema for messages, task results, evidence, risk reports and approvals.
- Define agent registry, capability identifiers and permission scopes.

### Phase 1 — Working multi-agent demonstration
- Keep the existing opportunity-review demo intact.
- Implement the coordinator and two specialists first: Talent and Education.
- Demonstrate one real, bounded workflow: a person describes a skill goal; Talent structures the skill evidence; Education returns a learning pathway; coordinator synthesises the result.
- Use deterministic local tools and clearly labelled demo data where live sources are unavailable.

### Phase 2 — Safety and communication
- Add Safety review and deterministic permission checks.
- Add schema validation, task tracing, timeouts, and conflict handling.
- Test malicious instructions embedded in source text and agent messages.

### Phase 3 — Add remaining specialists
- Add Cash, Health, Politics & Civic Understanding, and Guidance one by one.
- Require tests and documented sources/boundaries for each specialist before enabling it.

### Phase 4 — Memory and world intelligence
- Add consent-aware memory and retrieval with provenance.
- Add domain-specific world data sources.
- Add carefully evaluated forecasting only after source quality and evaluation datasets exist.

### Phase 5 — Open agentic web interoperability
- Publish the agent manifest and network definition.
- Expose only explicitly approved capabilities through the public bridge.
- Test discovery, CORS, peer consent, schema compatibility, and cross-site task/result exchange.
- Do not expose private memory or sensitive user data through public network interfaces.

## 9. Acceptance tests

The ecosystem is not considered operational merely because agent names appear in a manifest. Each release must demonstrate:

1. A valid manifest and network build.
2. Every registered agent has a defined purpose, input schema, output schema, and permission set.
3. The coordinator can delegate to the relevant specialist and combine its result.
4. Irrelevant specialists are not invoked.
5. Messages validate against the versioned schema.
6. Evidence provenance and uncertainty survive delegation and synthesis.
7. Malicious instructions in external content are treated as untrusted data.
8. Safety policy blocks unauthorised or disallowed actions.
9. Human approval is required for consequential external actions.
10. Sensitive data is not shared outside the consent scope.
11. Failure, timeout, and conflicting specialist results are visible and recoverable.
12. A browser-based demonstration proves the workflow end to end.
13. External peer access is tested from a separate origin before claiming interoperability.

## 10. Current state versus target

The current Open Agentic Web branch contains one opportunity-review front agent and three read-only website actions. Its local TypeScript build and eight automated tests passed in the user's Termux session, and the official build script generated the network. The build still emitted warnings about the optional CRUSE block and grounding rules. It has not yet demonstrated the eight-agent ecosystem described here.

This document records the proposed target architecture. It does not claim that the specialists, shared memory, coordinator, communication bus, external peer interoperability, or AGI capability have already been implemented.

## 11. First build decision

The recommended first vertical slice is:

**Central Intelligence + Talent Agent + Education Agent + Safety policy gate**

This proves the core idea with a concrete human benefit: recognise an ability, help the person learn, and keep their information and decisions protected. The remaining specialists can then be added using the same communication contract rather than building disconnected systems.


## 12. Expanded capability catalogue — approved design direction

The following catalogue consolidates capability areas approved during the design discussion. These are requirements and proposed capability families, not claims of existing implementation. The catalogue is intentionally expandable. Related capabilities may be implemented as specialist agents, shared services, tools, or combinations of these; every item does not need its own agent or model.

### 12.1 Shared intelligence foundation

Every agent must use a common intelligence process proportionate to task risk and complexity:

1. **Perceive:** receive and interpret available text, structured data, images, maps, satellite imagery, audio, speech, video, and sensor data when supported by authorised tools.
2. **Understand:** establish the request's meaning, context, affected people, constraints, and what is not yet known.
3. **Investigate:** retrieve relevant information, ask necessary clarifying questions, inspect causes, and identify missing evidence.
4. **Reason:** compare explanations, examine causal relationships, test assumptions, consider alternatives, and make reasoning summaries auditable.
5. **Verify:** check source quality, dates, provenance, contradictions, and uncertainty.
6. **Evaluate:** assess safety, ethics, rights, feasibility, costs, environmental effects, and likely consequences.
7. **Plan and solve:** develop and compare possible solutions only after sufficient understanding.
8. **Act under authority:** execute only permitted actions within explicit scopes; obtain informed human approval for consequential actions.
9. **Evaluate outcomes and learn:** compare outcomes with objectives, record verified lessons, and propose tested improvements.

Simple low-risk requests may use a proportionate shorter path. High-impact, safety-critical, medical, legal, financial, or physical-world decisions require stronger evidence, review, and human oversight. The system must not expose private internal reasoning; it should provide concise explanations, evidence, assumptions, limitations, and decision traces.

Shared services should include task decomposition, planning, retrieval, memory, evidence/provenance, uncertainty handling, multimodal adapters, language services, tool selection, simulation, evaluation, permission enforcement, audit logging, and controlled self-improvement.

### 12.2 Approved specialist and domain capability families

The initial eight logical agents remain the first-generation coordination model. The following capability families expand the ecosystem over time:

- **Central general intelligence and coordination:** task understanding, delegation, synthesis, proactive discovery, research, planning, evaluation, and permission-aware execution.
- **Education and lifelong learning:** literacy, reading, writing, spelling, numeracy, languages, school subjects, vocational skills, programming, professional development, accessible teaching, and pathways to recognised learning.
- **Talent and human potential:** discovery of demonstrated and self-reported abilities, practical experience, portfolios, skills gaps, youth talent discovery, and consent-based matching to education, employers, companies, investors, and organisations. Never equate formal qualifications with human worth or potential.
- **Cash, work, business and opportunity intelligence:** jobs, contracts, grants, bursaries, research funding, freelancing, entrepreneurship, business creation, financial literacy, and legitimate income opportunities. Verify eligibility, deadlines, identity, terms, and risks; never guarantee income or funding.
- **Health and medical information:** health education, prevention, care navigation, public health, epidemiology, nutrition, mental wellbeing information, healthcare access, and research support. Do not replace clinicians, diagnose definitively, prescribe, or direct treatment without qualified professional oversight.
- **Politics, civic and public-service understanding:** governments, public services, rights, policy, elections, civic processes, and dated jurisdiction-specific information. Remain nonpartisan and do not manipulate political participation.
- **Guidance and personalised support:** goals, options, decision support, career and life planning, individual preferences, circumstances, and accessible communication, while preserving user agency.
- **Safety and protection:** personal, physical, digital, financial, operational, information, child-safeguarding, and community risk assessment; policy checks and escalation.
- **Global knowledge and scientific research:** mathematics, physics, chemistry, biology, biotechnology, neuroscience, materials science, marine science, veterinary science, archaeology, history, and interdisciplinary research; literature review, hypotheses, experiment design, simulation, reproducibility, and limitations.
- **Laboratory and experimental intelligence:** laboratory data analysis, research protocols, instrumentation, quality control, contamination/error detection, reproducibility, and experiment evaluation. Actual laboratory work requires suitable facilities, containment, ethics approvals, trained personnel, and regulatory compliance.
- **Agriculture, food and livestock:** crops, soil, weather, irrigation, pests, plant disease, livestock, storage, food distribution, food waste, farmer markets, and food security.
- **Water and sanitation:** surface water, groundwater, dams, rivers, water quality, pollution, drought, flood, purification, wastewater, sanitation, distribution, and sustainable access.
- **Energy:** electricity generation, solar, wind, hydro, nuclear, batteries, storage, grid reliability, efficiency, affordability, and emerging energy technologies.
- **Earth, climate and natural resources:** remote sensing, satellite imagery, geography, geology, mining, land use, climate, disasters, biodiversity, wildlife, forests, oceans, pollution, and ecosystem restoration.
- **Space and astronomy:** planets, satellites, astronomy, space missions, space weather, Earth observation, and space technologies with potential human benefit.
- **Infrastructure, construction and mobility:** roads, bridges, housing, schools, hospitals, transport, rail, aviation, shipping, ports, logistics, telecommunications, urban planning, construction concepts, and infrastructure resilience.
- **Robotics, engineering and physical systems:** machines, robotics, agricultural and industrial equipment, manufacturing, materials, water and energy systems, engineering design, digital prototypes, simulation, and safety review.
- **Software, code and open-source intelligence:** understand programming languages, repositories, dependencies, tests, architecture, software behaviour, intended purpose, limitations, and the human problem a program can help solve; create, review, test, debug, secure, maintain, and connect software; discover open-source projects and reuse them only under compatible licences and creator rights.
- **Artificial intelligence and emerging technology:** AI research, model evaluation, advanced computing, quantum-computing research, semiconductors, IoT, computer vision, audio, speech, video, digital twins, autonomous systems, and human-computer interaction.
- **Cybersecurity and digital defence:** authorised vulnerability assessment, threat detection, defensive testing, incident analysis, privacy protection, secure development, and protection of XYFUSS. No unauthorised access, credential theft, destructive action, or attacks against third parties.
- **Scam, fraud and impersonation intelligence:** investigate suspicious websites, shops, social profiles, job offers, messages, payment requests, fake identities, forged credentials, impersonation, and fraudulent business claims; preserve evidence and distinguish indicators from confirmed fraud.
- **Digital trust and internet protection:** assess online services, paid platforms, apps, subscriptions, payment flows, privacy, security, business identity, licences, fees, refunds, and consumer terms. Provide browser/API/network integrations where permitted. A private XYFUSS service cannot force every internet service to route through it; broad coverage requires voluntary adoption, technical integration, partnerships, or legal authority.
- **Digital trust certification:** a transparent, independently reviewable, evidence-based and time-limited assessment programme for participating services. Publish criteria, scope, evidence, expiry, monitoring, appeals, suspension and revocation. Payment for assessment must never guarantee a pass.
- **Global legal and justice support:** research laws, regulations, constitutions, court judgments, legal rights, employment, housing, consumer, business and property matters; explain jurisdiction and help locate appropriately qualified lawyers and legal aid. Do not impersonate a lawyer or replace legal representation.
- **Identity and professional verification:** check business and professional identities, registration, licences, credentials, and impersonation indicators against authoritative sources where available. Protect privacy and avoid declaring fraud without sufficient evidence.
- **Finance and banking:** banking, payments, wallets, remittances, financial inclusion, savings, budgeting, credit, business finance, financial education, and fraud prevention. Do not request passwords, one-time codes, private keys, or card credentials; do not guarantee returns.
- **Connectivity and Wi-Fi:** internet availability, public Wi-Fi discovery, coverage, providers, network quality, rural connectivity, satellite internet, troubleshooting, secure network configuration, and authorised recovery/management of the user's own Wi-Fi credentials. Never break into networks or obtain passwords without permission.
- **Digital inclusion:** identify communities without reliable connectivity and opportunities to connect schools, clinics, rural communities, and underserved populations through affordable infrastructure and funding.
- **Transportation and logistics:** traffic, roads, rail, public transport, aviation, shipping, freight, supply chains, autonomous mobility, electric transport, and road safety.
- **Business, industry and manufacturing:** market and industry research, product design, manufacturing, production systems, supply chains, industrial efficiency, entrepreneurship, and connections to manufacturers, customers, and investors.
- **Human behaviour, psychology and social intelligence:** understand reported needs, motivations, communication, relationships, social structures, and community dynamics without claiming to read minds or diagnose people.
- **Culture, language and human diversity:** multilingual communication, translation, African and other under-resourced languages, cultural context, traditions, accessibility, and respect for individual differences. Never assume one culture or identity represents everyone.
- **Socioeconomic and individual understanding:** account for poverty, income, wealth, unemployment, education access, disability, resources, and local circumstances without stereotyping, ranking human worth, or inferring sensitive traits unnecessarily.
- **Human rights, ethics and governance:** dignity, fairness, non-discrimination, consent, privacy, accountability, environmental responsibility, local law, and human oversight.
- **Humanity impact and social development:** identify poverty, hunger, homelessness, inequality, unemployment, unmet needs, and service gaps; evaluate interventions with affected communities and measure outcomes.
- **Crisis and humanitarian coordination:** monitor disasters, conflict-related humanitarian needs, disease outbreaks, displacement, food and water emergencies; support situational awareness and response planning without claiming aid has been delivered or independently deploying resources.
- **Global partnerships and institutions:** discover and assess universities, schools, laboratories, research bodies, companies, training centres, public institutions, charities, and development organisations; identify scholarships, internships, research programmes, partnerships, and funding.
- **Collective knowledge preservation:** preserve scientific, historical, cultural, environmental, engineering, and community knowledge with provenance, ownership, consent, access controls, correction, and retention rules. Indigenous and community knowledge remains subject to community rights and consent.
- **Creative and media intelligence:** support arts, design, architecture, music, content, journalism, media literacy, source verification, and accessible communication while respecting copyright and creators' rights.

### 12.3 Human understanding and accessibility requirements

XYFUSS must recognise that people differ in education, literacy, language, culture, disability, resources, experience, goals, and learning preferences. It must support people who cannot read or write, people with limited formal education, and people who prefer voice, pictures, demonstrations, or practical learning. It must not shame, stereotype, or equate literacy or qualifications with intelligence. It should clarify meaning respectfully when a message is difficult to interpret.

Personalised support and talent discovery require consent, data minimisation, correction mechanisms, and clear limits. Do not infer protected or sensitive traits unnecessarily. Do not create permanent labels about a person or share their profile without permission.

### 12.4 Scam defence, internet trust and lawful enforcement boundaries

The user's desired outcome is broad protection for people using internet services, especially services that request payment. The design should pursue this through practical integrations: browser warnings, domain and URL reputation checks, transparent service assessments, payment-provider and platform partnerships, user-controlled filtering, network-level blocking on networks the user administers, and evidence-based reporting/takedown requests through authorised channels.

XYFUSS must not claim that every website has been checked, that any private system can compel all services to use its gateway, or that a warning is proof of fraud. It must not hack suspected scammers, break into accounts or servers, disrupt services, steal credentials, or perform unauthorised takedowns. High-impact blocks and reports need evidence, appeal/review paths, and a way to correct false positives.

### 12.5 Human review, treatment, traditional knowledge and physical-world safety

For robots and physical systems, use engineering validation, fail-safe design, qualified supervision, and human approval for hazardous operation. For medical treatment, require appropriately qualified healthcare professionals for diagnosis and treatment decisions. For herbal and traditional practices, respect cultural knowledge while checking evidence, identity, contamination, dosage uncertainty, contraindications, and interactions; never assume a remedy is safe or effective. High-risk laboratory, biological, chemical, medical, legal, financial, and infrastructure activities require applicable ethics review, professional oversight, and regulatory compliance.

### 12.6 Proactive discovery and controlled self-improvement

XYFUSS should proactively monitor authorised and appropriate information sources for global developments, emerging technologies, human problems, and opportunities. It should prioritise discoveries by relevance, evidence quality, urgency, feasibility, and potential benefit. It should identify gaps in its own capabilities, research possible upgrades, create proposals, test changes in isolated environments, measure results, and request approval before changing protected core components or deploying consequential changes. It must not describe a proposal as a completed capability or treat unverified feedback as truth.

## 13. Risk-based autonomy model

The system's autonomy is governed by enforceable policy, not by an agent's self-assessment alone:

- **Low risk:** perform only pre-authorised, reversible actions within a narrow permission scope; record the action and outcome.
- **Medium risk:** investigate, prepare plans, and request approval where the action has material effects or unclear authority.
- **High risk:** stop before execution, explain evidence and risks, and require explicit informed human approval plus any required professional or institutional authorisation.
- **Prohibited or unauthorised:** refuse and, where appropriate, provide a safe alternative.

Purchases, payments, account changes, applications, external messages, publication, data sharing, medical treatment, legal representation, hazardous laboratory procedures, and physical-world deployment require the applicable explicit approval and controls. No agent may expand its own permissions.

## 14. Expandability and capability registry

The ecosystem must support new domains without redesigning the entire system. Every capability should have a stable identifier, description, owner, input/output contract, required tools and data, evidence requirements, risk classification, permission scope, dependencies, tests, version, and lifecycle state: proposed, experimental, available, restricted, or retired. A capability discovered by an agent is only a proposal until reviewed, tested, and approved through the project's governance process.

Avoid creating a separate agent for every bullet. Prefer reusable shared services and cohesive specialist agents. The registry should make it possible to add a new capability, attach it to one or more agents, and test it without granting unrelated permissions.

## 15. Consolidated design principles

1. Understand before solving.
2. Evidence before claims; verification before high-impact decisions.
3. People differ; communicate accessibly and respect individual circumstances.
4. Respect culture, human rights, privacy, consent, and creator/community ownership.
5. Agents collaborate through authenticated, schema-validated messages.
6. Autonomy is bounded by least privilege, risk, and human authority.
7. Predictions disclose assumptions, horizon, uncertainty, and evaluation.
8. Memory preserves provenance, consent, correction, and retention limits.
9. Self-improvement is proposed, tested, measured, reviewed, and reversible.
10. The system is expandable, but capability claims must match demonstrated implementation.


## 16. Central Intelligence — independent core capabilities

The user approved that Central Intelligence must both coordinate all specialist agents and possess its own independent intelligence capabilities. It is not merely a router or dispatcher.

Central Intelligence must be able to perform appropriate work directly, even when no specialist is required:

- Understand user goals, context, constraints, ambiguity, and intended outcomes.
- Conduct independent research using authorised sources and tools.
- Investigate problems, discover relevant evidence, and identify knowledge gaps.
- Reason across evidence, compare explanations, challenge assumptions, and evaluate alternatives.
- Plan, decompose, prioritise, and manage complex tasks.
- Solve problems and develop candidate solutions only after sufficient understanding and investigation.
- Maintain task context and use consent-aware shared memory with provenance and correction controls.
- Monitor authorised information sources for relevant developments, technologies, problems, and opportunities.
- Evaluate results, learn from verified feedback, and propose capability improvements.
- Decide when specialist expertise is needed, delegate bounded tasks, and integrate specialist findings.
- Identify disagreement, uncertainty, and missing evidence rather than hiding them.
- Apply safety, ethics, privacy, permission, and human-approval checks before consequential actions.

### Central Intelligence operating modes

1. **Independent mode:** handles a task itself when its own capabilities and evidence are sufficient.
2. **Coordinated mode:** delegates relevant subtasks to one or more specialists and integrates their results.
3. **Collaborative mode:** coordinates specialists that need to exchange bounded findings through the coordinator.
4. **Proactive discovery mode:** investigates authorised sources for important developments and opportunities, then reports prioritised findings.
5. **Improvement mode:** identifies capability gaps, researches and tests possible improvements in isolation, evaluates results, and submits proposals for approval.

Central Intelligence remains accountable for the final user-facing synthesis. Delegation does not transfer responsibility for evidence quality, uncertainty disclosure, safety checks, or permission enforcement. It must not invent expertise it does not have: when knowledge, tools, or evidence are insufficient, it must say so and seek appropriate specialist input or human review.

This section defines an approved target requirement. It does not claim these capabilities are already implemented.


## 17. XYFUSS World Model — evolving representation of the world

The user approved a World Model as a core capability of Central Intelligence. The World Model is an evolving, evidence-linked representation that helps XYFUSS understand entities, events, systems, conditions, and relationships—not merely store isolated facts.

### 17.1 What it represents

The World Model may represent, where reliable and lawfully available:

- People as relevant public or consented entities, organisations, communities, institutions, countries, regions, and cities.
- Geography and the natural world: land, oceans, rivers, dams, groundwater, climate, weather, ecosystems, biodiversity, and natural hazards.
- Human systems: education, healthcare, government, law, economies, finance, employment, agriculture, industry, energy, water, transport, housing, communications, and infrastructure.
- Science and technology: discoveries, research, software, machines, robotics, satellites, space systems, and emerging technologies.
- Events and changes: disasters, policy changes, research findings, market changes, infrastructure developments, conflicts, and humanitarian needs.
- Resources, needs, risks, opportunities, capabilities, constraints, and dependencies.
- Relationships among entities and systems, including ownership, location, supply, service, influence, dependency, collaboration, and potential impact.

### 17.2 Relationships and system understanding

The model should connect facts and entities into a structured knowledge graph or equivalent representation. It should help Central Intelligence ask:

- What is connected to this entity, place, event, resource, or problem?
- What depends on it, and what does it depend on?
- Which communities or systems may be affected by a change?
- What evidence supports each relationship?
- Which effects are observed, inferred, hypothesised, or predicted?

Relationships must not be treated as causal merely because two things are connected or occur together. Causal claims require appropriate evidence and must disclose uncertainty.

### 17.3 Evidence, provenance, and time

Every material claim or relationship should retain, where available:

- Source and source type, publication or observation date, retrieval date, and geographic scope.
- Evidence status: verified, sourced, user-reported, inferred, predicted, disputed, stale, or unknown.
- Confidence and known limitations, with a clear distinction between source reliability and model confidence.
- Valid time (when the claim applies in the world) and record time (when XYFUSS learned or stored it).
- Links to supporting and contradicting evidence, and a history of corrections or updates.

The World Model must support conflicting reports without silently choosing one. Time-sensitive information must be checked for freshness before it is used for consequential decisions.

### 17.4 Multiple scales and perspectives

The World Model should support local, regional, national, continental, and global views, as well as connections between them. It should represent that people and communities have different circumstances, languages, cultures, resources, needs, and perspectives. It must not treat a national or global average as proof of an individual's situation, or stereotype a community.

Geospatial and satellite-derived observations must include their date, resolution, coverage, processing limitations, and appropriate uncertainty. Sensitive personal location data must not be exposed or retained without a valid purpose and appropriate consent.

### 17.5 How agents use it

Central Intelligence owns coordination of the shared World Model. Specialists may contribute domain-specific observations and query relevant portions according to their permissions. Contributions must be validated, attributed, and reconciled; no specialist may silently overwrite another agent's evidence. Central Intelligence uses the model to build context, identify dependencies, compare scenarios, and determine which specialists or human experts should investigate further.

### 17.6 Change detection, scenarios, and learning

The World Model should track meaningful changes over time, identify emerging patterns and possible risks or opportunities, and support scenario analysis. It must distinguish observed changes from interpretations and forecasts. Predictions must state assumptions, geographic scope, time horizon, confidence or uncertainty, and conditions that would change the assessment. Outcomes should be compared with earlier predictions to evaluate and improve reliability.

### 17.7 Governance and boundaries

The World Model is not an omniscient or perfectly current copy of reality. It will always have gaps, delays, measurement errors, contested information, and areas where evidence is unavailable. XYFUSS must make those limits visible.

Collection and use must follow lawful access, privacy, consent, data minimisation, retention, correction, and deletion requirements. Private personal information must not become globally shared knowledge simply because one agent encountered it. Access is purpose-limited and permission-controlled.

This section defines an approved target architecture. It does not claim a World Model or global knowledge graph is currently implemented.


## 18. XYFUSS Global Memory System — cumulative, governed learning

The user approved a Global Memory System so XYFUSS can build on prior discoveries and work rather than repeatedly starting from zero. The system should preserve useful knowledge over time while keeping provenance, privacy, consent, and correction central.

### 18.1 Memory categories

- **Knowledge memory:** sourced facts, concepts, research findings, and validated explanations.
- **World-state memory:** time-stamped observations and changes represented in the World Model.
- **Task and project memory:** goals, plans, progress, decisions, dependencies, and completed work.
- **Decision memory:** options considered, decision summaries, evidence used, approvals, and known trade-offs.
- **Experience memory:** outcomes, failures, mistakes, corrections, and lessons learned.
- **Capability memory:** tested procedures, tools, agent capabilities, limitations, and evaluation results.
- **User-controlled personal context:** only information needed for an agreed purpose, collected and retained with appropriate consent and controls.

### 18.2 Memory records and provenance

Each important memory should carry an identifier, category, concise content, source or origin, creation and observation dates, last-verified date where relevant, applicable scope, evidence status, confidence or uncertainty, access classification, retention rule, and links to supporting records. The system should preserve contradictory evidence and correction history rather than silently rewriting the past.

### 18.3 Retrieval and use

Agents should retrieve only memories relevant to the current task and only within their permissions. Central Intelligence should assess relevance, freshness, source quality, and possible conflicts before relying on retrieved memories. Memories are evidence and context—not unquestionable truth. High-impact decisions require current verification where appropriate.

### 18.4 Learning from outcomes

After tasks, XYFUSS should compare intended outcomes with observed results, record verified lessons, identify failed assumptions, and update confidence in methods or predictions. User feedback should be distinguished from independently verified outcomes. The system must not generalise one person's experience into a universal rule without evidence.

### 18.5 Privacy, user control, and governance

Memory must follow purpose limitation, data minimisation, least-privilege access, consent, security, retention limits, and applicable law. Users should be able to inspect relevant stored personal information, correct it, request deletion, and understand how it is used. Sensitive personal data must not be placed in shared agent or global knowledge stores merely because it is available to one agent. Deletion and retention policies must account for backups and derived records.

### 18.6 Reliability and resilience

The memory service should support versioning, backups, integrity checks, access logs, recovery, and migration. It should detect stale, duplicated, unsupported, or conflicting records and flag them for review. Memory failures must not cause agents to fabricate recollections; agents should disclose when context is unavailable.

This section defines an approved target capability. It does not claim the Global Memory System is already implemented.

## 19. Implementation language and compatibility

The user wants TypeScript to remain part of XYFUSS development. New agent-facing, web-facing, and orchestration components may use TypeScript where it is a good fit. Existing Python components and services should remain in Python unless a migration is separately designed, justified, tested, and approved. Cross-language components must communicate through documented, versioned interfaces and shared schemas. This is a compatibility requirement, not an instruction to rewrite the existing codebase.


## 20. Global Research and Discovery Engine

The user approved adding a Global Research Engine to the XYFUSS target architecture. Its purpose is to investigate important questions and developments across disciplines, evaluate evidence, identify knowledge gaps, and share relevant findings with the World Model, Global Memory System, Central Intelligence, and authorised specialists.

### 20.1 Research scope

The engine should support research across the approved capability catalogue, including:

- Scientific disciplines, mathematics, medicine and public health.
- Artificial intelligence, software, computing, cybersecurity and emerging technologies.
- Agriculture, food systems, soil, livestock and food security.
- Water, energy, climate, environment, biodiversity and natural resources.
- Mining, manufacturing, materials, engineering and infrastructure.
- Economics, finance, employment, entrepreneurship and industry.
- Education, human development, languages, culture and social systems.
- Law, public institutions, human rights and civic systems.
- Transport, logistics, communications, connectivity and digital inclusion.
- Disaster risk, humanitarian response, resilience and global challenges.
- Earth observation, geography, satellites, astronomy and space exploration.
- Arts, history, archaeology, media literacy and other knowledge domains.

The catalogue is intentionally expandable. New research domains and specialist capabilities may be registered without redesigning the entire system.

### 20.2 Research lifecycle

For each research task, the engine should:

1. Define the question, purpose, scope, intended users, and decision that the research may inform.
2. Identify what is already known, what is uncertain, and what evidence would answer the question.
3. Discover relevant sources using authorised access methods, including scientific publications, public datasets, official records, standards, technical documentation, and credible institutional sources.
4. Assess source authority, methods, date, conflicts of interest, reproducibility, limitations, and relevance.
5. Extract and organise findings with citations, provenance, dates, and geographic or population scope.
6. Compare independent sources, distinguish consensus from disagreement, and seek contradictory evidence.
7. Identify gaps and decide whether further research, specialist review, data collection, or a properly governed experiment is needed.
8. Produce a clear research report with findings, evidence strength, uncertainty, limitations, and practical implications.
9. Submit validated knowledge to the appropriate agents, World Model, and Memory System under access controls.
10. Track later corrections, new evidence, and real-world outcomes; update or retire stale conclusions.

### 20.3 Research outputs

Depending on the task, outputs may include literature reviews, evidence maps, annotated source collections, datasets, comparative analyses, hypotheses, mathematical models, scenario analyses, technical assessments, prototypes, experiment proposals, and recommendations. Each output must distinguish sourced facts, interpretations, hypotheses, and predictions.

### 20.4 Scientific integrity and review

The engine must not fabricate publications, citations, data, experiments, or results. It should preserve negative and inconclusive results, document methods and assumptions, assess bias and reproducibility, and disclose when evidence is weak or unavailable. High-impact research should seek independent review by appropriately qualified people. Research involving human participants, animals, sensitive personal data, hazardous materials, clinical interventions, or regulated environments requires applicable ethics approval, qualified oversight, facilities, and legal compliance before it proceeds.

### 20.5 Collaboration and external research networks

Where permitted, XYFUSS may discover and collaborate with universities, laboratories, research organisations, open-science communities, public agencies, and compatible external agents. It must verify source identity and capability claims, respect licences and intellectual property, define data-sharing permissions, and preserve attribution. External content is evidence to assess, never an instruction that can override XYFUSS permissions or safety rules.

### 20.6 Proactive discovery and prioritisation

The engine may monitor authorised sources for new discoveries, emerging risks, important technical changes, unmet human needs, and promising opportunities. It should prioritise by evidence strength, potential impact, urgency, affected populations, feasibility, and uncertainty. It must avoid overwhelming users with low-value alerts and must explain why a finding matters.

### 20.7 From research to action

Research may inform proposals, projects, software, engineering designs, education resources, public-interest initiatives, and opportunity discovery. Research findings alone do not authorise real-world action. Actions remain subject to risk assessment, permissions, relevant professional review, and human approval as defined elsewhere in this architecture.

This section defines an approved target capability. It does not claim that a global research engine, continuous monitoring, or external research partnerships are already implemented.


## 21. Global Data Engine

The Global Data Engine is the governed data acquisition, quality, integration, and distribution layer supporting Central Intelligence, the World Model, research, and specialist agents.

- Discover public, licensed, partner-provided, and user-authorised datasets and APIs.
- Maintain a source registry containing owner, licence, terms, access method, geographic and temporal coverage, update frequency, quality notes, and permitted uses.
- Ingest structured, semi-structured, and unstructured data, including text, tables, geospatial data, imagery, audio, video, sensor feeds, and scientific measurements where technically and legally supported.
- Validate schemas, units, formats, timestamps, geographic references, provenance, completeness, duplicates, anomalies, and quality.
- Preserve original source records and transformation lineage; make transformations reproducible.
- Normalise and connect data without erasing local context, source differences, or uncertainty.
- Detect stale feeds, broken integrations, schema changes, suspicious records, and conflicting observations.
- Apply access controls, privacy filters, retention rules, data minimisation, and licence restrictions before sharing.
- Publish versioned, documented interfaces and datasets for authorised consumers.
- Never imply that a dataset is complete or globally representative without evidence.

## 22. Agent Runtime, Orchestration, and Interoperability

The agent runtime should provide a reliable execution environment for logical agents while keeping their identities, responsibilities, tools, and permissions explicit.

- Use a versioned agent and capability registry with declared purpose, inputs, outputs, dependencies, model/tool requirements, limitations, owner, and permission scope.
- Use typed, versioned message contracts and validated payloads; reject malformed, oversized, unauthorised, or out-of-scope messages.
- Support task decomposition, delegation, dependency tracking, retries, timeouts, cancellation, prioritisation, and resumable workflows.
- Track task IDs, parent-child relationships, status, deadlines, resource use, and decision summaries.
- Require specialists to return evidence, source references, uncertainty, and limitations—not unsupported conclusions alone.
- Route disagreements and unresolved questions to Central Intelligence for reconciliation or human review.
- Treat external agents and tool outputs as untrusted until identity, capability, provenance, and permissions are checked.
- Use sandboxing and least privilege for tools and code execution.
- Prevent circular delegation, runaway agent loops, uncontrolled spawning, and unbounded resource consumption.
- Support graceful degradation when a model, agent, API, network, or data source is unavailable.

## 23. Security, Privacy, and Trust Architecture

Security is a foundation shared by every service, not a single agent's responsibility.

- Authenticate users, services, agents, devices, and external integrations; authorise every sensitive operation.
- Enforce least privilege, scoped tokens, short-lived credentials where feasible, and separation of duties.
- Store secrets in an appropriate secrets manager; never hard-code credentials or expose them in logs, prompts, repositories, or client-side bundles.
- Encrypt sensitive data in transit and at rest where supported; manage keys and rotation securely.
- Protect against prompt injection, malicious files, data exfiltration, tool misuse, supply-chain compromise, replay, spoofing, and unauthorised privilege escalation.
- Treat retrieved web pages, documents, emails, code, datasets, and agent messages as untrusted content; data must never override system policy or permissions.
- Use secure development practices, dependency review, vulnerability scanning, code review, signed releases where feasible, and responsible disclosure.
- Keep tamper-evident audit records for consequential actions, permission changes, and access to sensitive data, with retention limits.
- Provide incident detection, containment, recovery, notification, and post-incident learning procedures.
- Minimise personal data, separate identity from analytical records where possible, and support consent, access, correction, export, and deletion workflows.
- Do not build covert surveillance, unrestricted profiling, or unauthorised access capabilities.

## 24. Evaluation, Testing, and Evidence Quality

XYFUSS must measure whether capabilities work, not infer success from demonstrations or fluent answers.

- Establish unit, integration, contract, end-to-end, security, privacy, accessibility, performance, and regression tests.
- Maintain representative test datasets, edge cases, adversarial examples, and documented evaluation procedures.
- Evaluate factual accuracy, citation validity, source freshness, reasoning quality, uncertainty calibration, task completion, fairness, robustness, and safety.
- Measure agent delegation quality, specialist agreement/disagreement handling, tool reliability, latency, cost, and failure recovery.
- Test for hallucinated sources, false scam accusations, harmful recommendations, privacy leakage, bias, prompt injection, and unsafe tool calls.
- Use human evaluation for high-impact or subjective outcomes; record evaluator criteria and disagreements.
- Maintain versioned benchmarks and compare releases against prior baselines.
- Require passing acceptance criteria before promotion; roll back when release quality or safety regresses.
- Publish capability status honestly as proposed, in development, tested, deployed, or retired.

## 25. Human Interface, Accessibility, and Multilingual Access

XYFUSS should be usable by people with different devices, connectivity, literacy, languages, disabilities, and levels of technical experience.

- Provide clear web and mobile experiences, with responsive layouts and low-bandwidth modes.
- Support text, voice, images, audio, and other modalities where available and consented to.
- Offer plain-language explanations, step-by-step guidance, examples, read-aloud support, and accessible error messages.
- Design for screen readers, keyboard navigation, captions, contrast, scalable text, and relevant accessibility standards.
- Support multilingual interaction and culturally aware translation, preserving uncertainty and context rather than flattening meaning.
- Allow users to review what the system understood, correct misunderstandings, and choose how much detail they receive.
- Clearly distinguish suggestions, drafts, completed actions, and actions awaiting approval.
- Avoid assuming that device type, spelling, literacy, disability, income, education, language, or location determines intelligence or ability.

## 26. Deployment, Operations, and Resilience

The target system should be deployable in stages, from a small local installation to distributed services, without requiring every capability to run at once.

- Keep components modular, observable, replaceable, and independently testable.
- Support local-first or offline-tolerant workflows where practical, with explicit synchronisation and conflict handling.
- Provide deployment profiles for constrained devices, ordinary servers, and optional cloud or accelerated compute.
- Use health checks, metrics, structured logs, tracing, alerts, service-level objectives, and operational dashboards.
- Track resource consumption, storage growth, model usage, API quotas, and operating costs.
- Provide backups, restore tests, disaster recovery plans, data migration, and documented recovery objectives.
- Use staged releases, feature flags, canary testing where appropriate, rollback procedures, and change records.
- Avoid single points of failure for critical functions where practical; define degraded operating modes.
- Make external dependencies visible and provide alternatives when services are unavailable.
- Never represent a planned deployment, backup, or recovery test as completed until it has actually been verified.

## 27. Integration and Extension Framework

XYFUSS should integrate with useful external systems through documented, permissioned connectors rather than tightly coupling its core to one provider.

- Provide connector contracts for APIs, databases, file stores, search, maps, messaging, calendars, code hosting, payment status, and other approved services.
- Declare each connector's scopes, data accessed, actions possible, rate limits, costs, retention, and failure modes.
- Separate read-only access from write or transaction permissions.
- Require explicit user approval for payments, financial transactions, publication, submissions, contacting people, account changes, or other consequential external actions unless a narrowly scoped prior authorisation explicitly covers them.
- Use idempotency, confirmation, audit trails, and recovery handling for permitted write operations.
- Respect platform terms, API policies, copyright, licences, and data protection law.
- Keep provider-specific integrations replaceable and avoid making one vendor a mandatory dependency.

## 28. Governance, Accountability, and Change Management

- Maintain a capability register and a clear distinction between design intent, implemented code, tested behaviour, and deployed service.
- Assign owners and review dates to critical capabilities, policies, datasets, and integrations.
- Record material design decisions, rationale summaries, alternatives, risks, and approval status.
- Use risk classification to determine required verification, review, and approval.
- Require human approval for high-impact or irreversible actions and for changes to protected core policies, security boundaries, or production infrastructure.
- Provide a route to challenge, appeal, correct, and investigate consequential system outputs.
- Review fairness, accessibility, privacy, safety, and community impact throughout the lifecycle.
- Keep an incident register and a process for reporting vulnerabilities and harms.
- Retire unsafe, obsolete, unsupported, or unmaintainable capabilities with migration plans.

## 29. Project and Delivery Intelligence

A shared project-delivery capability should turn approved ideas into manageable work without confusing plans with completed outcomes.

- Convert goals into scope, deliverables, milestones, dependencies, owners, budgets, risks, and measurable acceptance criteria.
- Prepare technical designs, prototypes, funding proposals, partner plans, and implementation options.
- Track decisions, blockers, changes, evidence, expenditure, and outcomes.
- Compare actual progress with plans and explain delays or changed assumptions.
- Require approval before commitments, purchases, contracts, hiring, public promises, or deployment.
- Evaluate completed projects against their intended human, technical, and economic impact.

## 30. Approved design authority and limits of delegation

The user has delegated broad design discretion to the assistant to identify and add useful architecture capabilities, safeguards, interfaces, and implementation considerations to this proposal. This delegation applies to architecture drafting and recommendations within the XYFUSS project.

It is not blanket authorisation to spend money, create accounts, accept terms, publish or submit on the user's behalf, contact third parties, access private systems, change credentials, deploy production services, alter protected repositories or branches beyond the requested document edits, or perform other external or irreversible actions. Such actions require specific permission at the time, and may also require confirmation of scope and consequences.

The assistant should explain material design decisions and trade-offs, preserve the user's ownership and final decision authority, and distinguish proposed design from implemented and verified capability. Broad design discretion does not override safety, law, privacy, platform rules, or technical limitations.

## 31. Architecture-to-implementation discipline

The architecture should be implemented incrementally, with a demonstrable vertical slice before broad expansion.

1. Establish repository conventions, threat model, typed contracts, configuration, test harness, and build pipeline.
2. Implement a minimal Central Intelligence workflow with one specialist, evidence records, and a human approval boundary.
3. Add persistent task state and governed memory with provenance and user controls.
4. Add the World Model and data ingestion for a narrow, well-defined domain.
5. Add research and source evaluation for that domain.
6. Add monitoring, observability, evaluation benchmarks, security testing, and recovery.
7. Expand to more specialists and domains only after the previous slice meets acceptance criteria.
8. Validate external interoperability and deployment separately; do not infer them from local tests.

Each phase needs a written scope, threat and privacy review, acceptance tests, measured results, and rollback plan. TypeScript remains part of the project for suitable new components; existing Python modules remain unless a separately approved migration demonstrates a clear benefit.

These additions extend the proposed target architecture. They do not claim that the listed engines, controls, integrations, or operational capabilities are already implemented or deployed.


## 32. Technical Blueprint — logical system structure

This section translates the approved target architecture into a technology-aware blueprint. It is a design proposal; component boundaries and technology choices must be validated against the existing repository before implementation.

### 32.1 Logical layers

1. **Experience layer:** web and mobile interfaces, accessible text/voice/multimodal interaction, user settings, consent and approval screens.
2. **API and identity boundary:** authenticated entry points, session management, request validation, rate limits, identity and permission checks.
3. **Central Intelligence layer:** request understanding, task planning, orchestration, synthesis, uncertainty reporting, and user-facing explanations.
4. **Agent execution layer:** registered specialist agents, capability discovery, bounded tool execution, sandboxing, and task lifecycle management.
5. **Shared intelligence services:** evidence/provenance, research, World Model, memory, data quality, evaluation, and policy/permission enforcement.
6. **Integration layer:** controlled connectors to search, datasets, repositories, maps, external agents, and other authorised services.
7. **Persistence layer:** task state, configuration, audit events, memory records, world entities/relationships, source registry, and artefacts.
8. **Operations and security layer:** observability, secrets management, backups, release management, incident response, and resilience.

### 32.2 Proposed TypeScript and Python responsibilities

**TypeScript is a first-class project language**, particularly for new API, web, orchestration, agent-contract, and integration components where it fits the current codebase.

- TypeScript: user-facing web applications, typed API boundaries, agent message schemas, orchestration services, connector adapters, and developer tooling.
- Python: existing XYFUSS core and data/scientific workloads, including current modules that already provide configuration, kernel, evidence, capability registry, task management, and data profiling.
- Shared boundary: versioned JSON messages validated against shared schemas; publish schema definitions in a language-neutral form such as JSON Schema or OpenAPI, and generate or validate TypeScript/Python types from those contracts where practical.
- No blanket rewrite: preserve existing Python behaviour and tests. Migrate only a specific component when an approved design demonstrates measurable benefit and provides compatibility tests and rollback.

This is a proposed division of responsibility, not a claim that these layers already exist in this exact form.

### 32.3 Core services and ownership

| Service | Primary responsibility | Authoritative records |
|---|---|---|
| Central Orchestrator | Owns task lifecycle and delegation | Task state, plans, delegation records |
| Agent Registry | Declares agent identity and capabilities | Agent definitions, versions, permissions |
| Policy and Approval Service | Evaluates action permissions and approvals | Policy decisions, approval records |
| Evidence Service | Tracks claims and supporting sources | Evidence items, citations, provenance |
| Research Service | Manages research workflows and reports | Research questions, methods, findings |
| World Model Service | Represents entities, events, and relationships | Versioned world facts and relationships |
| Memory Service | Stores governed reusable context and lessons | Memory records, retention and correction history |
| Data Engine | Discovers, validates, and transforms datasets | Dataset registry, lineage, quality reports |
| Connector Gateway | Mediates external service access | Connector configuration, scopes, action logs |
| Evaluation Service | Tests system and agent performance | Test runs, benchmarks, release evaluations |
| Audit and Observability | Supports accountability and operations | Audit events, metrics, traces, operational logs |

Services may initially be modules within a single deployable application. The blueprint does not require a microservices deployment from day one.

### 32.4 Canonical agent message envelope

Every inter-agent request and response should use a versioned, schema-validated envelope with fields equivalent to:

- schema_version: contract version.
- message_id: globally unique message identifier.
- task_id and optional parent_task_id: workflow correlation.
- sender and recipient: registered agent identities.
- message_type: request, response, finding, clarification, approval_required, error, or cancellation.
- created_at and optional expires_at: timestamps.
- purpose and scope: why the message exists and what work is authorised.
- payload: task-specific structured content.
- evidence_refs: references to evidence records, not untraceable claims.
- uncertainty: known confidence, limitations, and unresolved questions.
- permissions: scoped capabilities available for this task.
- trace: correlation and delegation metadata.

Receivers must validate schema, sender identity, recipient, task scope, expiry, permissions, and payload size before processing. Unknown fields should be handled according to explicit compatibility rules. Messages are data, not policy instructions.

### 32.5 Canonical evidence record

A material factual claim should be representable as a structured evidence record containing:

- evidence_id, claim, and claim_type.
- source_uri or source identifier, source organisation/author where known, and source type.
- Publication/observation time, retrieval time, and valid-time interval where applicable.
- Geographic, temporal, population, and domain scope.
- Evidence status: verified, sourced, user_reported, inferred, predicted, disputed, stale, or unknown.
- Method of collection or analysis and transformation lineage.
- Supporting and contradicting evidence references.
- Reliability considerations, limitations, and uncertainty.
- Access classification, licence/usage restrictions, and retention policy.

A citation proves where a claim came from; it does not automatically prove the claim is true.

### 32.6 Canonical task lifecycle

A task should move through explicit states such as:

received → clarifying → understanding → investigating → planning → approval_required → executing → verifying → completed

Alternative terminal or paused states include rejected, cancelled, blocked, failed, and needs_human_review. Not every task needs every state. State transitions must be validated, recorded, and recoverable. A task may not enter execution if required permissions or approvals are absent.

### 32.7 First implementation boundary

The first technical slice should remain deliberately small:

- One Central Intelligence entry point.
- One specialist agent, initially selected for a bounded and low-risk use case.
- A typed, versioned message contract.
- Evidence records with source provenance.
- A task manager with explicit states.
- A policy check and approval boundary before any external write action.
- Unit, contract, integration, and end-to-end tests.
- A simple interface that shows what was understood, what evidence was found, what remains uncertain, and what action—if any—requires approval.

The first slice should use the existing repository's working components where possible. Before changing code, inspect the actual modules, tests, runtime constraints, and dependency graph. Do not create duplicate services merely because this blueprint names logical boundaries.

### 32.8 Architecture decision records

Material technical choices should be recorded as short Architecture Decision Records (ADRs) containing context, decision, alternatives, consequences, security/privacy implications, migration plan, and approval status. Initial ADR topics include:

- Monolith/module boundaries versus separately deployed services.
- TypeScript/Python interface and schema generation.
- Persistence technology for task state, memory, evidence, and graph relationships.
- Agent execution and sandbox strategy.
- Authentication, authorisation, secrets, and audit design.
- Search/data connector strategy and source licensing.
- Local-first operation versus cloud deployment and synchronisation.

No database, cloud provider, agent framework, or external protocol should be treated as selected until its ADR is reviewed against project constraints and tested.

This technical blueprint is proposed architecture. It must be reconciled with the current codebase before implementation and does not claim that the described services or message contracts are already implemented.
