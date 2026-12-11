const EXAMPLES = [
  { id: "demo-data-review", title: "CSV data quality review", category: "Software · Data", description: "Sample brief: detect duplicate rows, define validation rules, and produce a concise findings report.", source: "synthetic_demo", live: false },
  { id: "demo-api-fix", title: "Python API debugging", category: "Software · Backend", description: "Sample brief: investigate a failing endpoint, create a reproducible test, and propose a fix.", source: "synthetic_demo", live: false },
  { id: "demo-workflow", title: "Small business workflow audit", category: "Automation · Operations", description: "Sample brief: map a workflow, identify bottlenecks, and propose a reversible automation.", source: "synthetic_demo", live: false }
];

function getExamples() {
  return {
    records: EXAMPLES,
    data_notice: "All records are synthetic demonstrations. They are not live vacancies, verified clients, or offers of paid work.",
    source_status: "No live opportunity provider is connected in this demo."
  };
}

function assessListing(args) {
  const text = String(args.listing_text || "").trim();
  if (text.length < 40) return { ok: false, reason: "Provide at least 40 characters of listing text so the review has enough context." };
  const lower = text.toLowerCase();
  const flags = [];
  const checks = [
    [/\b(upfront|registration|training|application) fee\b|pay (to|for) (apply|register|start)/, "The text mentions an upfront or application-related fee. Verify independently and do not pay to access a job."],
    [/\b(guaranteed|instant) (income|earnings|profit)\b/, "The text promises guaranteed or instant earnings. Treat this as an unverified claim."],
    [/\b(crypto|bitcoin|wallet address|gift card)\b/, "The text mentions cryptocurrency or gift cards. Confirm why this is required; do not transfer funds."],
    [/\b(password|one-time pin|otp|verification code)\b/, "The text requests or mentions account credentials or verification codes. Never share passwords or OTPs."],
    [/\b(no experience required|earn.{0,20}per day)\b/, "The listing uses broad earning or eligibility claims. Ask for a written scope, employer identity, and payment terms."]
  ];
  for (const [pattern, message] of checks) if (pattern.test(lower)) flags.push(message);
  const missing = [];
  if (!/https?:\/\//.test(text)) missing.push("A source URL that leads to the original listing.");
  if (!/\b(company|employer|client|organisation|organization)\b/i.test(text)) missing.push("A verifiable employer or client name.");
  if (!/\b(pay|payment|paid|rate|salary|budget|fee)\b/i.test(text)) missing.push("Written compensation, payment timing, and payment method.");
  if (!/\b(deadline|due|hours|week|month|date)\b/i.test(text)) missing.push("A clear deadline, schedule, or expected time commitment.");
  return {
    ok: true,
    assessment_type: "Preliminary text screening only",
    risk_indicators: flags,
    evidence_still_needed: missing,
    safe_next_steps: [
      "Find the organisation's official website independently; do not rely only on links in the message.",
      "Contact the organisation through contact details published on its official website.",
      "Ask for a written scope, deliverables, payment amount, payment date, and contract terms.",
      "Do not pay an application fee or share passwords, OTPs, or banking credentials.",
      "Keep the final decision and any application submission under human control."
    ],
    limitations: "This tool checks wording and missing information only. It does not verify the employer, website, vacancy, identity, or payment. No risk flags does not mean an offer is safe."
  };
}

function buildChecklist(args) {
  const goal = String(args.goal || "").trim();
  if (goal.length < 8) return { ok: false, reason: "Describe the work or outcome you want to check." };
  return {
    goal,
    checklist: [
      "Confirm the employer or client's legal name and official website.",
      "Verify the contact person using independently published contact details.",
      "Confirm the exact deliverables, scope, deadline, and required skills in writing.",
      "Confirm the amount, currency, payment date, payment method, and any deductions.",
      "Check whether the work is available to a person living in South Africa.",
      "Read the contract or platform terms before accepting.",
      "Keep copies of the original listing and all written agreements.",
      "Do not pay to unlock a job and never disclose passwords or OTPs."
    ],
    status: "Preparation checklist only; no application has been submitted and no employer has been contacted."
  };
}

export function actionDefinitions(bridge = false) {
  const shared = bridge ? { availability: "bridge", callerOrigins: ["*"] } : {};
  return [
    {
      ...shared,
      name: "xyfuss_discover_opportunities",
      description: "Return the clearly labelled synthetic example opportunities and explain that no live job source is connected.",
      effect: "read",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: getExamples
    },
    {
      ...shared,
      name: "xyfuss_evaluate_opportunity_evidence",
      description: "Screen user-provided listing text for wording-based risk indicators and missing evidence. This is not a legitimacy verification.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: { listing_text: { type: "string", minLength: 40, maxLength: 12000, description: "The listing text supplied by the visitor." } },
        required: ["listing_text"],
        additionalProperties: false
      },
      execute: assessListing
    },
    {
      ...shared,
      name: "xyfuss_generate_verification_plan",
      description: "Create a practical human-led verification checklist for a work opportunity or project brief.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: { goal: { type: "string", minLength: 8, maxLength: 2000, description: "The work opportunity or project the visitor wants to review." } },
        required: ["goal"],
        additionalProperties: false
      },
      execute: buildChecklist
    }
  ];
}
