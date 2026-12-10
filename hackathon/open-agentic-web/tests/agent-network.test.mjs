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
