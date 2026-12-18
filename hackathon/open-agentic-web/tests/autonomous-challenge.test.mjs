import test from "node:test";
import assert from "node:assert/strict";
import { runAutonomousChallenge } from "../autonomous-challenge.js";

test("autonomous challenge analyses arbitrary tasks and coordinates specialists", () => {
  const result = runAutonomousChallenge("Investigate this API error, propose a fix, and create a test plan.");
  assert.equal(result.ok, true);
  assert.equal(result.orchestration.coordinator, "Central Intelligence");
  assert.ok(result.orchestration.delegated_specialists.includes("xyfuss_agent_coding_engineering"));
  assert.ok(result.solution.workstreams.length > 0);
  assert.ok(result.solution.execution_plan.length > 0);
  assert.ok(result.autonomy_status.completed_automatically.includes("Specialist selection"));
});

test("document-style context is scanned for requirements and constraints", () => {
  const result = runAutonomousChallenge(
    "Solve this project challenge and propose an implementation.",
    "Requirements:\n- Must work offline\n- Deadline: Friday\nAcceptance criteria: include automated tests."
  );
  assert.equal(result.input_analysis.input_type, "written_brief_or_document");
  assert.ok(result.input_analysis.requirements_and_constraints_found.some(item => /offline/i.test(item)));
  assert.ok(result.input_analysis.requirements_and_constraints_found.some(item => /Deadline/i.test(item)));
});

test("consequential actions are identified as approval gates, never silently executed", () => {
  const result = runAutonomousChallenge("Build the solution, deploy it to production, and email the client.");
  assert.ok(result.safety.approval_gates.some(item => /communication|publishing/i.test(item)));
  assert.ok(result.safety.approval_gates.some(item => /production|destructive/i.test(item)));
  assert.equal(result.autonomy_status.external_execution_status, "Not executed: this static browser release has no authorised external execution connector.");
});

test("sensitive values are redacted and never reported as verified", () => {
  const result = runAutonomousChallenge("Review this configuration safely.", "password: secret-value-123");
  assert.equal(result.safety.sensitive_value_redaction_applied, true);
  assert.deepEqual(result.evidence_and_limits.verified_facts, []);
});

test("autonomous challenge enforces input bounds", () => {
  assert.equal(runAutonomousChallenge("short").ok, false);
  assert.equal(runAutonomousChallenge("x".repeat(4001)).ok, false);
  assert.equal(runAutonomousChallenge("A sufficiently long task", "x".repeat(6001)).ok, false);
});

test("project requirements become matched specialist workstreams and tailored actions", () => {
  const result = runAutonomousChallenge("Create a plan for an online store that needs more customers and reliable payments.", `Project brief:\n- Must work on mobile and desktop.\n- Required: advertising strategy.\n- Required: payment monitoring.\n- Required: customer support workflow.\n- Budget: R500.\n- Deadline: 30 days.\n- Acceptance criteria: produce a practical implementation plan.`);
  const expected = { marketing: "Marketing Agent", customer_support: "Customer Support Agent", payment_revenue: "Payment & Revenue Agent", cash: "Cash Agent", coding_engineering: "Coding & Engineering Agent", execution_delivery: "Execution & Delivery Agent" };
  for (const [id, name] of Object.entries(expected)) {
    const workstream = result.solution.workstreams.find(item => item.specialist === name);
    assert.ok(workstream, id + " workstream should be present");
    assert.ok(workstream.matched_requirements.length > 0, id + " should match a requirement");
  }
  assert.ok(result.solution.execution_plan.some(step => /advertising strategy/i.test(step.description)));
  assert.ok(result.solution.execution_plan.some(step => /customer support workflow/i.test(step.description)));
  assert.ok(result.solution.execution_plan.some(step => /payment monitoring/i.test(step.description)));
});
