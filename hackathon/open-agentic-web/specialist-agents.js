import SPECIALIST_MANIFEST from "./specialist-manifest.json" with { type: "json" };

const AGENTS = SPECIALIST_MANIFEST.specialists
  .filter(agent => agent.browser?.enabled === true)
  .map(agent => ({
    id: agent.browser.agent_id,
    name: agent.name,
    domain: agent.domain,
    purpose: agent.purpose,
    steps: agent.steps,
    cautions: agent.cautions
  }));

function buildSpecialistOutput(agent, task, context) {
  const base = {
    task_summary: task,
    context_status: context ? "User-supplied context received; not independently verified." : "No additional context supplied.",
    recommended_actions: agent.steps,
    questions_to_resolve: ["What outcome would count as success?", "What deadline, budget, or other constraints apply?", "Which facts or requirements still need confirmation?"]
  };
  const outputs = {
    education: { deliverable: "study_pathway", sections: ["Target qualification or skill", "Entry requirements to confirm", "Subjects or competencies", "Weekly study routine", "Milestones and funding questions"] },
    cash: { deliverable: "income_options_comparison", comparison_factors: ["Startup cost", "Time to first possible payment", "Skills required", "Payment method and timing", "Scam and non-payment exposure"], first_rule: "Prefer options with no upfront payment and independently check the payer." },
    health: { deliverable: "health_information_brief", sections: ["Question to clarify", "User-reported details", "General information to discuss with a professional", "Questions for clinician or pharmacist", "Urgency and care pathway"] },
    politics: { deliverable: "civic_policy_brief", sections: ["Jurisdiction and institution", "Policy or service claim", "Primary sources to consult", "Different viewpoints", "Date and uncertainty checks"] },
    guidance: { deliverable: "decision_plan", sections: ["Goal", "Constraints", "Options", "Trade-offs and risks", "Smallest safe next step"] },
    talent: { deliverable: "skills_to_opportunity_map", sections: ["Skills explicitly provided", "Evidence or work samples", "Role requirements", "Gaps to close", "Portfolio next steps"] },
    safety: { deliverable: "risk_reduction_plan", sections: ["Potential harm", "Known facts versus assumptions", "Immediate protective steps", "Evidence to preserve safely", "Trusted support or escalation"] },
    research_evidence: { deliverable: "evidence_ledger", sections: ["Research question", "Claims to test", "Source and provenance", "Evidence strength and recency", "Unknowns and next checks"] },
    coding_engineering: { deliverable: "engineering_work_plan", sections: ["Expected behavior", "Reproduction steps", "Likely components", "Implementation proposal", "Regression tests and rollback"] },
    execution_delivery: { deliverable: "delivery_plan", sections: ["Acceptance criteria", "Ordered tasks", "Dependencies and owners", "Risks and review gates", "Completion evidence"] },
    marketing: { deliverable: "marketing_growth_plan", sections: ["Target audience and offer", "Channels matched to budget", "Campaign and content plan", "Conversion tracking", "Experiments and success metrics"] },
    customer_support: { deliverable: "customer_support_workflow", sections: ["Contact channels", "Request categories and triage", "Response standards and templates", "Escalation and resolution", "Feedback and service metrics"] },
    payment_revenue: { deliverable: "payment_terms_review", sections: ["Payer and payee", "Amount and currency", "Payment trigger and date", "Deductions and payment method", "Proof still required"] },
    memory_learning: { deliverable: "project_knowledge_note", sections: ["Confirmed decisions", "User-provided facts", "Assumptions to avoid", "Open questions", "Review milestones"] },
    opportunity_verification: { deliverable: "opportunity_review_plan", sections: ["Listing claims", "Evidence supplied and provenance", "Warning signs", "Missing employer, scope, and payment details", "Independent verification steps"] }
  };
  return { ...base, ...(outputs[agent.id] || { deliverable: "specialist_action_plan" }) };
}

function executeAgent(agent, args = {}) {
  const task = String(args.task ?? "").trim();
  const context = String(args.context ?? "").trim();
  if (task.length < 8) return { ok: false, agent_id: agent.id, error: "Describe the task in at least 8 characters." };
  if (task.length > 4000 || context.length > 6000) return { ok: false, agent_id: agent.id, error: "Task must be 4,000 characters or fewer and context 6,000 characters or fewer." };
  return {
    ok: true,
    agent_id: agent.id,
    agent_name: agent.name,
    domain: agent.domain,
    execution_mode: "deterministic_specialist_handler",
    status: "plan_generated",
    output: buildSpecialistOutput(agent, task, context),
    safety_boundaries: agent.cautions,
    limitations: "This specialist handler creates a domain-specific structured work product from the supplied request. It does not independently browse the web, access private accounts, contact people, spend money, persist memory, or perform external side effects. Facts in supplied context remain unverified."
  };
}

export function specialistAgentDefinitions(bridge = false) {
  const shared = bridge ? { availability: "bridge", callerOrigins: ["*"] } : {};
  return AGENTS.map(agent => ({
    ...shared,
    name: "xyfuss_agent_" + agent.id,
    description: agent.name + ": " + agent.purpose + " Returns a structured specialist work plan with explicit safety boundaries; it does not perform external side effects.",
    effect: "read",
    inputSchema: {
      type: "object",
      properties: {
        task: { type: "string", minLength: 8, maxLength: 4000, description: "The task this specialist should work on." },
        context: { type: "string", maxLength: 6000, description: "Optional user-supplied context. Do not include passwords, OTPs, or banking credentials." }
      },
      required: ["task"],
      additionalProperties: false
    },
    execute: args => executeAgent(agent, args)
  }));
}

export function runCentralIntelligence(task, context = "") {
  const normalized = (String(task ?? "") + "\n" + String(context ?? "")).toLowerCase();
  const routing = [
    { id: "education", terms: ["study", "school", "matric", "university", "learn", "course", "nsfas", "education"] },
    { id: "cash", terms: ["income", "earn", "money", "cash", "budget", "job", "work", "funding"] },
    { id: "health", terms: ["health", "symptom", "doctor", "medicine", "wellbeing"] },
    { id: "politics", terms: ["government", "policy", "election", "politic", "civic", "municipality"] },
    { id: "guidance", terms: ["decide", "decision", "advice", "plan", "goal", "next step"] },
    { id: "talent", terms: ["skill", "career", "cv", "resume", "portfolio", "talent", "experience"] },
    { id: "safety", terms: ["scam", "fraud", "unsafe", "risk", "safety", "threat", "protect"] },
    { id: "research_evidence", terms: ["research", "evidence", "source", "fact", "verify", "investigate"] },
    { id: "coding_engineering", terms: ["code", "coding", "software", "bug", "debug", "api", "test", "build", "engineering"] },
    { id: "execution_delivery", terms: ["execute", "deliver", "milestone", "project", "task", "workflow", "implementation"] },
    { id: "marketing", terms: ["marketing", "advertising", "advertisement", "campaign", "customer acquisition", "promotion", "social media", "brand awareness"] },
    { id: "customer_support", terms: ["customer support", "customer service", "support workflow", "helpdesk", "complaint", "ticket", "customer query"] },
    { id: "payment_revenue", terms: ["payment", "paid", "payout", "revenue", "salary", "invoice", "bank transfer", "payment monitoring", "checkout"] },
    { id: "memory_learning", terms: ["remember", "memory", "notes", "previous", "knowledge", "learning log"] },
    { id: "opportunity_verification", terms: ["opportunity", "vacancy", "employer", "listing", "recruiter", "application", "contract"] }
  ];
  const selected = routing.filter(agent => agent.terms.some(term => normalized.includes(term))).map(agent => agent.id);
  const ids = selected.length ? [...new Set(selected)] : ["guidance", "research_evidence", "execution_delivery"];
  return {
    coordinator: "Central Intelligence",
    coordinator_id: "xyfuss_central_intelligence",
    task: String(task ?? ""),
    delegated_agents: ids.map(id => "xyfuss_agent_" + id),
    delegation_reason: "Specialists selected by transparent keyword routing. The visitor can request a different specialist if the routing is incomplete.",
    execution_note: "The coordinator identifies specialist handlers to invoke. Each handler returns a bounded plan; this release does not claim autonomous multi-agent debate, persistent shared memory, or external execution.",
    human_control: "Review the specialist plans and approve any real-world action separately."
  };
}
