import test from "node:test";
import assert from "node:assert/strict";
import { actionDefinitions } from "../actions-core.js";
import { runCentralIntelligence, specialistAgentDefinitions } from "../specialist-agents.js";

test("all 13 specialist agents are registered as executable read-only actions", () => {
  const specialists = specialistAgentDefinitions();
  assert.equal(specialists.length, 13);
  assert.equal(new Set(specialists.map(agent => agent.name)).size, 13);
  for (const agent of specialists) {
    assert.equal(agent.effect, "read");
    const result = agent.execute({ task: "Create a practical plan for this request." });
    assert.equal(result.ok, true, agent.name);
    assert.equal(result.agent_id, agent.name.replace("xyfuss_agent_", ""));
    assert.ok(result.work_plan.length > 0);
    assert.ok(result.safety_boundaries.length > 0);
    assert.match(result.limitations, /does not independently browse/i);
  }
});

test("central intelligence routes tasks to relevant specialist handlers", () => {
  const education = runCentralIntelligence("Help me plan my matric study subjects");
  assert.ok(education.delegated_agents.includes("xyfuss_agent_education"));
  const engineering = runCentralIntelligence("Debug my Python API and create tests");
  assert.ok(engineering.delegated_agents.includes("xyfuss_agent_coding_engineering"));
  const mixed = runCentralIntelligence("Review this job opportunity and check scam risk and payment terms");
  assert.ok(mixed.delegated_agents.includes("xyfuss_agent_opportunity_verification"));
  assert.ok(mixed.delegated_agents.includes("xyfuss_agent_safety"));
  assert.ok(mixed.delegated_agents.includes("xyfuss_agent_payment_revenue"));
});

test("specialist handlers reject undersized and oversized requests", () => {
  const [agent] = specialistAgentDefinitions();
  assert.equal(agent.execute({ task: "short" }).ok, false);
  assert.equal(agent.execute({ task: "A".repeat(4001) }).ok, false);
  assert.equal(agent.execute({ task: "A sufficiently long task", context: "C".repeat(6001) }).ok, false);
});

test("all specialist actions are included in the public website action registry", () => {
  const names = actionDefinitions().map(action => action.name);
  for (const agent of specialistAgentDefinitions()) assert.ok(names.includes(agent.name));
});
