import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const readJson = async name => JSON.parse(await readFile(new URL("../" + name, import.meta.url), "utf8"));

test("manifest points to the published front agent and network", async () => {
  const manifest = await readJson("agent-manifest.json");
  const network = await readJson("xyfuss_opportunity_network.network.json");
  assert.equal(manifest.networks[0].name, "xyfuss_opportunity_network");
  assert.equal(manifest.networks[0].front_man, "xyfuss_opportunity_assistant");
  assert.ok(network.tools.some(agent => agent.name === "xyfuss_opportunity_assistant"));
  assert.equal(manifest.actions.bridge, "./bridge/action-bridge.html");
});

test("manifest tools are registered by the action module", async () => {
  const manifest = await readJson("agent-manifest.json");
  const { actionDefinitions } = await import("../actions-core.js");
  const registered = actionDefinitions().map(action => action.name);
  assert.deepEqual([...manifest.actions.agentTools].sort(), [...registered].sort());
});

test("network instructions disclose the demo limitations", async () => {
  const network = await readJson("xyfuss_opportunity_network.network.json");
  const instructions = network.tools.find(agent => agent.name === "xyfuss_opportunity_assistant").instructions;
  assert.match(instructions, /synthetic and not live paid work/i);
  assert.match(instructions, /Never take an external action/i);
});

test("canonical HOCON preserves the evidence engine's grounding and safety contract", async () => {
  const hocon = await readFile(new URL("../xyfuss_opportunity_network.hocon", import.meta.url), "utf8");
  const network = await readJson("xyfuss_opportunity_network.network.json");
  const instructions = network.tools.find(agent => agent.name === "xyfuss_opportunity_assistant").instructions;
  for (const phrase of [
    "listing_claim",
    "user_supplied",
    "verified_facts array must remain empty",
    "not a fraud verdict",
    "Never submit an application"
  ]) {
    assert.ok(hocon.includes(phrase), `canonical HOCON is missing: ${phrase}`);
    assert.ok(instructions.includes(phrase), `generated network is missing: ${phrase}`);
  }
});

test("front agent invokes the registered website action names", async () => {
  const network = await readJson("xyfuss_opportunity_network.network.json");
  const instructions = network.tools.find(agent => agent.name === "xyfuss_opportunity_assistant").instructions;
  for (const name of [
    "website_xyfuss_discover_opportunities",
    "website_xyfuss_evaluate_opportunity_evidence",
    "website_xyfuss_generate_verification_plan"
  ]) assert.ok(instructions.includes(name), `missing action reference: ${name}`);
});

test("manifest sample queries exactly match the canonical HOCON metadata", async () => {
  const manifest = await readJson("agent-manifest.json");
  const canonical = JSON.parse(await readFile(new URL("../xyfuss_opportunity_network.hocon", import.meta.url), "utf8"));
  assert.deepEqual(manifest.networks[0].sample_queries, canonical.metadata.sample_queries);
});
