import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { actionDefinitions } from "../actions-core.js";
import { runCentralIntelligence, specialistAgentDefinitions } from "../specialist-agents.js";

test("all 15 specialist agents are registered as executable read-only actions", () => {
  const specialists = specialistAgentDefinitions();
  assert.equal(specialists.length, 15);
  assert.equal(new Set(specialists.map(agent => agent.name)).size, 15);
  for (const agent of specialists) {
    assert.equal(agent.effect, "read");
    const result = agent.execute({ task: "Create a practical plan for this request." });
    assert.equal(result.ok, true, agent.name);
    assert.equal(result.agent_id, agent.name.replace("xyfuss_agent_", ""));
    assert.ok(result.output.recommended_actions.length > 0);
    assert.ok(result.output.deliverable);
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

test("specialists return distinct domain-specific work products", () => {
  const byName = Object.fromEntries(specialistAgentDefinitions().map(agent => [agent.name, agent]));
  const education = byName.xyfuss_agent_education.execute({ task: "Create my matric study pathway" });
  const payment = byName.xyfuss_agent_payment_revenue.execute({ task: "Review these payment terms" });
  const engineering = byName.xyfuss_agent_coding_engineering.execute({ task: "Plan debugging for this API" });
  assert.equal(education.output.deliverable, "study_pathway");
  assert.equal(payment.output.deliverable, "payment_terms_review");
  assert.equal(engineering.output.deliverable, "engineering_work_plan");
  assert.notDeepEqual(education.output.sections, payment.output.sections);
});


test("each of the 15 specialist handlers produces its own domain-specific deliverable", () => {
  const cases = [
    ["education", "Plan my matric study subjects", "study_pathway"],
    ["cash", "Compare safe ways to earn income", "income_options_comparison"],
    ["health", "Prepare questions about a health concern", "health_information_brief"],
    ["politics", "Explain this government policy", "civic_policy_brief"],
    ["guidance", "Help me decide my next step", "decision_plan"],
    ["talent", "Map my skills to career opportunities", "skills_to_opportunity_map"],
    ["safety", "Assess this safety risk and protective steps", "risk_reduction_plan"],
    ["research_evidence", "Review the evidence for this research question", "evidence_ledger"],
    ["coding_engineering", "Debug this software API and plan tests", "engineering_work_plan"],
    ["execution_delivery", "Create a project delivery milestone plan", "delivery_plan"],
    ["marketing", "Create an advertising campaign and marketing plan", "marketing_growth_plan"],
    ["customer_support", "Design a customer support workflow", "customer_support_workflow"],
    ["payment_revenue", "Review the payment terms and revenue model", "payment_terms_review"],
    ["memory_learning", "Organize these project notes and learning decisions", "project_knowledge_note"],
    ["opportunity_verification", "Verify the claims in this work opportunity listing", "opportunity_review_plan"]
  ];
  const agents = Object.fromEntries(specialistAgentDefinitions().map(agent => [agent.name, agent]));
  for (const [id, task, deliverable] of cases) {
    const name = "xyfuss_agent_" + id;
    assert.ok(agents[name], name + " must be registered");
    const result = agents[name].execute({ task, context: "User-supplied example context for a focused handler check." });
    assert.equal(result.ok, true, name);
    assert.equal(result.agent_id, id, name);
    assert.equal(result.output.deliverable, deliverable, name);
    assert.ok(result.output.recommended_actions.length >= 3, name);
    assert.ok(result.safety_boundaries.length >= 1, name);
    assert.match(result.limitations, /does not independently browse/i);
  }
});

test("central intelligence can route a representative request to each specialist", () => {
  const cases = [
    ["matric study subjects", "education"],
    ["earn income", "cash"],
    ["health symptoms", "health"],
    ["government policy", "politics"],
    ["help me decide", "guidance"],
    ["career skills and CV", "talent"],
    ["scam safety risk", "safety"],
    ["research evidence and sources", "research_evidence"],
    ["debug software API code", "coding_engineering"],
    ["project delivery milestones", "execution_delivery"],
    ["advertising campaign and marketing strategy", "marketing"],
    ["customer support workflow and helpdesk", "customer_support"],
    ["payment terms and revenue payout", "payment_revenue"],
    ["remember project notes", "memory_learning"],
    ["verify this job opportunity listing", "opportunity_verification"]
  ];
  for (const [task, id] of cases) {
    const result = runCentralIntelligence(task);
    assert.ok(result.delegated_agents.includes("xyfuss_agent_" + id), task);
  }
});

test("central intelligence uses task context to route relevant specialists", () => {
  const result = runCentralIntelligence("Create a practical plan for an online store", "Budget: R500. Required: advertising strategy. Required: customer support workflow. Required: payment monitoring.");
  for (const id of ["cash", "marketing", "customer_support", "payment_revenue"]) assert.ok(result.delegated_agents.includes("xyfuss_agent_" + id), id);
});


import SPECIALIST_MANIFEST from "../specialist-manifest.json" with { type: "json" };

test("the browser specialist handlers are generated from the shared versioned manifest", () => {
  assert.equal(SPECIALIST_MANIFEST.manifest_id, "xyfuss-specialist-contract");
  assert.equal(SPECIALIST_MANIFEST.manifest_version, "1.0.0");
  assert.equal(SPECIALIST_MANIFEST.counts.python_agents, 16);
  assert.equal(SPECIALIST_MANIFEST.counts.browser_agents, 15);

  const browserIds = SPECIALIST_MANIFEST.specialists
    .filter(item => item.browser.enabled)
    .map(item => item.browser.agent_id);
  const runtimeIds = specialistAgentDefinitions().map(item => item.name.replace("xyfuss_agent_", ""));
  assert.deepEqual(runtimeIds, browserIds);
  assert.equal(new Set(browserIds).size, browserIds.length);

  const worldInformation = SPECIALIST_MANIFEST.specialists.find(item => item.id === "world_information");
  assert.equal(worldInformation.python.agent_id, "world_information");
  assert.equal(worldInformation.browser.enabled, false);

  const politics = SPECIALIST_MANIFEST.specialists.find(item => item.browser.agent_id === "politics");
  assert.equal(politics.python.agent_id, "politics_civic");
  assert.equal(politics.browser.effect, "read");
});

test("the shared manifest declares a structured output schema for every browser handler", () => {
  for (const agent of SPECIALIST_MANIFEST.specialists.filter(item => item.browser.enabled)) {
    assert.equal(agent.browser.output_schema.type, "object", agent.id);
    const success = agent.browser.output_schema.oneOf.find(branch => branch.properties.ok.const === true);
    const failure = agent.browser.output_schema.oneOf.find(branch => branch.properties.ok.const === false);
    for (const key of ["ok", "agent_id", "status", "output", "safety_boundaries", "limitations"]) assert.ok(success.required.includes(key), agent.id + ": " + key);
    for (const key of ["ok", "agent_id", "error"]) assert.ok(failure.required.includes(key), agent.id + ": " + key);
  }
});

test("public agent directory matches all 15 browser specialist handlers", () => {
  const directoryPath = resolve(dirname(fileURLToPath(import.meta.url)), "../xyfuss-agent-ecosystem.json");
  const directory = JSON.parse(readFileSync(directoryPath, "utf8"));
  const handlerIds = specialistAgentDefinitions().map(agent => agent.name.replace("xyfuss_agent_", "")).sort();
  const directoryIds = directory.specialists.map(agent => agent.id).sort();

  assert.equal(directory.specialist_count, 15);
  assert.equal(directory.agent_count, 16);
  assert.equal(directory.specialists.length, 15);
  assert.equal(directory.agent_count, directory.specialist_count + 1);
  assert.deepEqual(directoryIds, handlerIds);
});
