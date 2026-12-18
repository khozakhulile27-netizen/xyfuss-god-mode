import { specialistAgentDefinitions } from "./specialist-agents.js";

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

const RISK_CHECKS = [
  {
    code: "upfront_fee",
    severity: "high",
    pattern: /\b(upfront|registration|training|application|processing|activation) fee\b|pay (to|for) (apply|register|start|unlock)\b|\bpay\b.{0,30}\bupfront\b/i,
    message: "The listing mentions an upfront or application-related fee. Do not pay to access a job; verify the organisation independently."
  },
  {
    code: "credential_request",
    severity: "critical",
    pattern: /\b(password|one-time pin|otp|verification code|banking login|card number)\b/i,
    message: "The listing mentions passwords, OTPs, verification codes, or financial credentials. Never share these with a recruiter or supposed employer."
  },
  {
    code: "crypto_or_gift_card",
    severity: "high",
    pattern: /\b(crypto(?:currency)?|bitcoin|wallet address|gift card)\b/i,
    message: "The listing mentions cryptocurrency, wallet transfers, or gift cards. Do not transfer funds; require a clear, independently verified business reason."
  },
  {
    code: "guaranteed_earnings",
    severity: "medium",
    pattern: /\b(guaranteed|instant|risk[- ]free) (income|earnings|profit|salary)\b/i,
    message: "The listing promises guaranteed or instant earnings. Treat this as an unverified claim and request written, realistic payment terms."
  },
  {
    code: "unrealistic_pay_claim",
    severity: "medium",
    pattern: /\b(no experience required|earn.{0,35}per day|easy money|work only \d+ hours.{0,30}earn)\b/i,
    message: "The listing makes broad earning or eligibility claims. Ask for a specific scope, selection criteria, and written compensation terms."
  },
  {
    code: "pressure_tactic",
    severity: "medium",
    pattern: /\b(act now|limited time|immediate payment required|offer expires today|only \d+ spots left)\b/i,
    message: "The listing uses urgency or pressure language. Pause and verify independently before sharing information or making a decision."
  }
];

function extractClaims(text) {
  return text
    .split(/\n+|(?<=[.!?])\s+(?=[A-Z0-9])/i)
    .map(part => part.replace(/^\s*[-*•\d.)]+\s*/, "").trim())
    .filter(part => part.length >= 12)
    .slice(0, 20)
    .map((claim, index) => ({
      id: "claim-" + (index + 1),
      text: claim.slice(0, 500),
      classification: "listing_claim",
      source: "visitor_supplied_listing",
      verified: false
    }));
}

function assessListing(args = {}) {
  const text = String(args?.listing_text ?? "").trim();
  if (text.length < 40) {
    return { ok: false, reason: "Provide at least 40 characters of listing text so the review has enough context." };
  }
  if (text.length > 12000) {
    return { ok: false, reason: "The listing text is too long. Please provide no more than 12,000 characters." };
  }

  const claims = extractClaims(text);
  const riskDetails = RISK_CHECKS
    .filter(check => check.pattern.test(text))
    .map(check => ({
      code: check.code,
      severity: check.severity,
      explanation: check.message,
      source: "visitor_supplied_listing"
    }));

  const missing = [];
  if (!/https?:\/\/\S+/i.test(text)) missing.push("Original listing URL. A URL supplied in the text must still be checked independently.");
  if (!/\b(company|employer|client|organisation|organization|business)\b/i.test(text)) missing.push("The legal name of the employer or client.");
  if (!/\b(pay|payment|paid|rate|salary|budget|compensation|wage)\b/i.test(text)) missing.push("Written compensation, payment timing, currency, and payment method.");
  if (!/\b(deadline|due|hours|week|month|date|schedule|shift)\b/i.test(text)) missing.push("A clear deadline, schedule, or expected time commitment.");
  if (!/\b(scope|deliverable|responsibilit|task|role|work includes)\b/i.test(text)) missing.push("Specific duties, deliverables, and acceptance criteria.");
  if (!/\b(contract|agreement|terms|conditions)\b/i.test(text)) missing.push("Written contract or platform terms.");

  const evidenceRecords = [{
    id: "evidence-1",
    classification: "user_supplied",
    description: "The visitor supplied listing text for analysis.",
    source: "visitor_supplied_listing",
    verified: false,
    verification_note: "The text has not been independently authenticated."
  }];
  const urlMatch = text.match(/https?:\/\/\S+/i);
  if (urlMatch) {
    evidenceRecords.push({
      id: "evidence-2",
      classification: "user_supplied",
      description: "A URL appears in the supplied listing: " + urlMatch[0].replace(/[),.;]+$/, ""),
      source: "visitor_supplied_listing",
      verified: false,
      verification_note: "The destination, ownership, and safety of this URL have not been checked."
    });
  }

  const criticalOrHighRisk = riskDetails.some(item => item.severity === "critical" || item.severity === "high");
  const decision = {
    status: "investigate_before_proceeding",
    label: criticalOrHighRisk ? "Pause: resolve serious warning signs first" : "Investigate: important facts remain unverified",
    rationale: criticalOrHighRisk
      ? "The supplied wording contains high-priority warning signs. Do not pay or disclose sensitive information. This is a warning for further checks, not a definitive fraud finding."
      : "Text screening cannot authenticate an employer, vacancy, or payment promise. Independently verify the missing information before deciding."
  };

  const safeNextSteps = [
    "Find the organisation's official website independently; do not rely only on links in the listing.",
    "Check the organisation's legal name and contact details using independent, authoritative sources.",
    "Contact the organisation through contact details published independently, not through details supplied only in the listing.",
    "Ask for a written scope, deliverables, selection process, compensation, payment date, and contract terms.",
    "Do not pay an application, registration, training, or equipment fee without independently establishing a legitimate basis.",
    "Never share passwords, OTPs, banking credentials, or payment-card details.",
    "Keep the original listing and written communications, and make the final decision yourself."
  ];

  return {
    ok: true,
    assessment_type: "Evidence-led preliminary text screening",
    evidence_status: "No independent source verification performed",
    claims,
    unverified_claims: claims,
    evidence_records: evidenceRecords,
    verified_facts: [],
    risk_indicators: riskDetails.map(item => item.explanation),
    risk_details: riskDetails,
    missing_information: missing,
    evidence_still_needed: missing,
    decision,
    safe_next_steps: safeNextSteps,
    limitations: "This tool analyses only the text supplied by the visitor. Listing statements are claims, not verified facts. It does not visit URLs or verify an employer, company registration, website ownership, vacancy availability, identity, contract, or payment. Risk indicators are not a fraud verdict; no risk indicators does not mean an offer is safe."
  };
}

function buildChecklist(args = {}) {
  const goal = String(args?.goal ?? "").trim();
  if (goal.length < 8) return { ok: false, reason: "Describe the work or outcome you want to check." };
  return {
    goal,
    checklist: [
      "Confirm the employer or client's legal name and official website using independent sources.",
      "Verify the contact person using contact details published independently by the organisation.",
      "Confirm the exact deliverables, scope, deadline, and required skills in writing.",
      "Confirm the amount, currency, payment date, payment method, and any deductions.",
      "Check whether the work is available to a person living in South Africa.",
      "Read the contract or platform terms before accepting.",
      "Keep copies of the original listing and all written agreements.",
      "Do not pay to unlock a job and never disclose passwords, OTPs, or banking credentials."
    ],
    status: "Preparation checklist only; no application has been submitted and no employer has been contacted."
  };
}

function reviewSuppliedSources(args = {}) {
  const question = String(args?.question ?? "").trim();
  const sources = Array.isArray(args?.sources) ? args.sources : [];
  if (question.length < 8 || question.length > 2000) return { ok: false, reason: "Provide a research question between 8 and 2,000 characters." };
  if (sources.length < 1 || sources.length > 10) return { ok: false, reason: "Provide between 1 and 10 source records." };
  const records = [];
  for (let index = 0; index < sources.length; index++) {
    const source = sources[index] || {};
    const title = String(source.title ?? "").trim().slice(0, 300);
    const publisher = String(source.publisher ?? "").trim().slice(0, 200);
    const excerpt = String(source.excerpt ?? "").trim().slice(0, 4000);
    const publishedAt = String(source.published_at ?? "").trim().slice(0, 80);
    let url;
    try {
      url = new URL(String(source.url ?? "").trim());
      if (url.protocol !== "https:" || url.username || url.password) throw new Error("invalid");
    } catch {
      return { ok: false, reason: "Each source must have a valid HTTPS URL without embedded credentials. Source " + (index + 1) + " was rejected." };
    }
    if (!title || excerpt.length < 20) return { ok: false, reason: "Each source needs a title and an excerpt of at least 20 characters. Source " + (index + 1) + " is incomplete." };
    records.push({ id: "source-" + (index + 1), title, publisher: publisher || "Not supplied", url: url.href, published_at: publishedAt || "Not supplied", excerpt, provenance: "visitor_supplied_excerpt", independently_retrieved: false, independently_authenticated: false });
  }
  return {
    ok: true,
    assessment_type: "Visitor-supplied source evidence review",
    research_question: question,
    sources: records,
    evidence_ledger: records.map((source, index) => ({ id: "source-claim-" + (index + 1), source_id: source.id, claim_text: source.excerpt, classification: "source_excerpt_claim", verified: false, note: "Visitor-supplied excerpt; original page and context have not been fetched or authenticated." })),
    cross_source_checks: ["Check whether sources independently support the same specific claim rather than repeating one another.", "Compare publication dates and confirm whether newer official information supersedes older material.", "Check author identity, publisher authority, methodology, and links to primary evidence.", "Read the full original source to confirm the excerpt has not been taken out of context."],
    findings_status: "No claims independently verified; no live pages fetched.",
    limitations: "XYFUSS records source details and excerpts supplied by the visitor. It does not visit URLs, authenticate publishers, confirm publication dates, or independently verify claims. A valid HTTPS URL is not proof that a source is trustworthy."
  };
}

export function actionDefinitions(bridge = false) {
  const shared = bridge ? { availability: "bridge", callerOrigins: ["*"] } : {};
  const definitions = [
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
      description: "Produce a structured preliminary evidence report from visitor-supplied listing text: extracted listing claims, unverified evidence, wording-based risk indicators, missing information, and a human-led verification recommendation. It does not authenticate the listing or employer.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: { listing_text: { type: "string", minLength: 40, maxLength: 12000, description: "The listing text supplied by the visitor; do not include passwords, OTPs, or banking credentials." } },
        required: ["listing_text"],
        additionalProperties: false
      },
      execute: assessListing
    },
    {
      ...shared,
      name: "xyfuss_review_supplied_sources",
      description: "Review up to ten visitor-supplied HTTPS source records and excerpts, create a traceable evidence ledger, and identify cross-source checks. It does not fetch or authenticate URLs.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: {
          question: { type: "string", minLength: 8, maxLength: 2000 },
          sources: { type: "array", minItems: 1, maxItems: 10, items: { type: "object", properties: {
            title: { type: "string", maxLength: 300 }, publisher: { type: "string", maxLength: 200 },
            url: { type: "string", maxLength: 2000 }, published_at: { type: "string", maxLength: 80 },
            excerpt: { type: "string", minLength: 20, maxLength: 4000 }
          }, required: ["title", "url", "excerpt"], additionalProperties: false } }
        },
        required: ["question", "sources"], additionalProperties: false
      },
      execute: reviewSuppliedSources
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
  return [...definitions, ...specialistAgentDefinitions(bridge)];
}
