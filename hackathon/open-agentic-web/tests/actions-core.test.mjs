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
  assert.match(result.limitations, /does not verify the employer/i);
});

test("listing assessment refuses insufficient input", () => {
  const action = actionDefinitions().find(item => item.name === "xyfuss_evaluate_opportunity_evidence");
  assert.equal(action.execute({ listing_text: "too short" }).ok, false);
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
    "xyfuss_generate_verification_plan"
  ]);
});

test("bridge shares only read-only capabilities", () => {
  const actions = actionDefinitions(true);
  assert.equal(actions.length, 3);
  assert.ok(actions.every(item => item.effect === "read" && item.availability === "bridge"));
  assert.ok(actions.every(item => item.callerOrigins.includes("*")));
});
