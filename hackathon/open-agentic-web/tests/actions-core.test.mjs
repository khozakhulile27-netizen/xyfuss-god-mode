import test from "node:test";
import assert from "node:assert/strict";
import { actionDefinitions } from "../actions-core.js";

test("example catalogue is explicitly synthetic, not live", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_discover_opportunities");
  const result = action.execute();
  assert.equal(result.records.length, 3);
  assert.ok(result.records.every(item => item.source === "synthetic_demo" && item.live === false));
  assert.match(result.data_notice, /not live vacancies/i);
});

test("listing assessment flags upfront-fee language and states its limits", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_evaluate_opportunity_evidence");
  const result = action.execute({ listing_text: "Employer Example Company asks for a registration fee to apply. Pay R200 upfront. Deadline next week. https://example.invalid/job" });
  assert.equal(result.ok, true);
  assert.ok(result.risk_indicators.some(item => /upfront|application-related fee/i.test(item)));
  assert.match(result.limitations, /does not visit URLs or verify an employer/i);
});

test("listing assessment refuses insufficient and oversized input", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_evaluate_opportunity_evidence");
  assert.equal(action.execute({ listing_text: "too short" }).ok, false);
  assert.equal(action.execute({ listing_text: "x".repeat(12001) }).ok, false);
});

test("assessment separates listing claims from verified facts", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_evaluate_opportunity_evidence");
  const result = action.execute({
    listing_text: "Example Company is hiring a remote assistant. The role pays R500 per day. Deadline is Friday. Apply at https://example.invalid/jobs. Duties include customer support. A written contract is available."
  });
  assert.equal(result.ok, true);
  assert.ok(result.claims.length >= 4);
  assert.ok(result.claims.some(item => item.text.includes("https://example.invalid/jobs")));
  assert.ok(result.claims.every(item => item.classification === "listing_claim" && item.verified === false));
  assert.deepEqual(result.verified_facts, []);
  assert.ok(result.evidence_records.some(item => item.classification === "user_supplied" && item.verified === false));
  assert.equal(result.evidence_status, "No independent source verification performed");
});

test("assessment returns structured risk severity and a cautious decision", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_evaluate_opportunity_evidence");
  const result = action.execute({
    listing_text: "The employer requests a registration fee to apply. Send your OTP and password now. Guaranteed income every day. Act now. https://example.invalid/job"
  });
  assert.ok(result.risk_details.some(item => item.code === "upfront_fee" && item.severity === "high"));
  assert.ok(result.risk_details.some(item => item.code === "credential_request" && item.severity === "critical"));
  assert.equal(result.decision.status, "investigate_before_proceeding");
  assert.match(result.decision.label, /Pause/);
  assert.ok(result.safe_next_steps.some(item => /never share passwords/i.test(item)));
});

test("assessment identifies missing information without treating absence as proof of fraud", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_evaluate_opportunity_evidence");
  const result = action.execute({ listing_text: "A company is looking for a remote worker to complete tasks. Apply today for this opportunity." });
  assert.ok(result.missing_information.length >= 4);
  assert.match(result.limitations, /not a fraud verdict/i);
  assert.equal(result.decision.status, "investigate_before_proceeding");
});

test("an application fee does not count as proof of compensation terms", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_evaluate_opportunity_evidence");
  const result = action.execute({ listing_text: "Example Company requests a registration fee to apply. The work starts next week and includes data entry tasks. https://example.invalid/work" });
  assert.ok(result.missing_information.some(item => /compensation|payment timing/i.test(item)));
});

test("source review preserves provenance and never claims to fetch or verify URLs", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_review_supplied_sources");
  const result = action.execute({ question: "Does this policy claim have reliable support?", sources: [{
    title: "Official policy page", publisher: "Example Department", url: "https://example.gov/policy",
    published_at: "2026-12-01", excerpt: "The policy applies to eligible applicants from the stated effective date."
  }] });
  assert.equal(result.ok, true);
  assert.equal(result.sources[0].independently_retrieved, false);
  assert.equal(result.evidence_ledger[0].verified, false);
  assert.match(result.findings_status, /No claims independently verified/);
  assert.equal(action.execute({ question: "Check this source", sources: [{ title: "Bad URL", url: "http://example.com", excerpt: "This excerpt is long enough to pass the minimum." }] }).ok, false);
});

test("checklist is preparation only and has no external side effects", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_generate_verification_plan");
  const result = action.execute({ goal: "Review a remote software testing project" });
  assert.equal(result.checklist.length, 8);
  assert.match(result.status, /no application has been submitted/i);
});

test("registered action names use the XYFUSS public naming convention", () => {
  const names = actionDefinitions().map(item => item.name);
  assert.deepEqual(names, [
    "xyfuss_discover_opportunities",
    "xyfuss_evaluate_opportunity_evidence",
    "xyfuss_review_supplied_sources",
    "xyfuss_generate_verification_plan",
    "xyfuss_agent_education",
    "xyfuss_agent_cash",
    "xyfuss_agent_health",
    "xyfuss_agent_politics",
    "xyfuss_agent_guidance",
    "xyfuss_agent_talent",
    "xyfuss_agent_safety",
    "xyfuss_agent_research_evidence",
    "xyfuss_agent_coding_engineering",
    "xyfuss_agent_execution_delivery",
    "xyfuss_agent_marketing",
    "xyfuss_agent_customer_support",
    "xyfuss_agent_payment_revenue",
    "xyfuss_agent_memory_learning",
    "xyfuss_agent_opportunity_verification"
  ]);
});

test("bridge shares only read-only capabilities", () => {
  const actions = actionDefinitions(true);
  assert.equal(actions.length, 19);
  assert.ok(actions.every(item => item.effect === "read" && item.availability === "bridge"));
  assert.ok(actions.every(item => item.callerOrigins.includes("*")));
});
