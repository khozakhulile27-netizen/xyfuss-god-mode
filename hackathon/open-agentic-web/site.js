async function startAgent() {
  const status = document.querySelector("#assistant-status");
  const siteBase = new URL("./", import.meta.url).href;
  try {
    const { boot } = await import("./runtime/index.js");
    const result = await boot("#agent-app", {
      originUrl: siteBase,
      sandboxWorkerUrl: new URL("runtime/sandbox-worker.js", siteBase).href
    });
    if (status) {
      status.textContent = "Browser agent runtime loaded. Choose an AI provider and key in AI model settings to start a conversation.";
    }
    window.__xyfussAgent = result.engine;
  } catch (error) {
    console.error("XYFUSS agent runtime failed to start", error);
    if (status) status.textContent = "The agent runtime could not load. The opportunity explorer remains available; please try again later.";
  }
}

startAgent();

import { runCentralIntelligence, specialistAgentDefinitions } from "./specialist-agents.js";
import { runAutonomousChallenge } from "./autonomous-challenge.js";

function startSpecialistPlayground() {
  const form = document.querySelector("#specialist-form");
  const selector = document.querySelector("#specialist-select");
  const taskInput = document.querySelector("#specialist-task");
  const contextInput = document.querySelector("#specialist-context");
  const state = document.querySelector("#playground-state");
  const title = document.querySelector("#playground-result-title");
  const summary = document.querySelector("#playground-summary");
  const output = document.querySelector("#playground-output");
  if (!form || !selector || !taskInput || !contextInput || !state || !title || !summary || !output) return;

  const definitions = specialistAgentDefinitions();
  const byName = new Map(definitions.map(definition => [definition.name, definition]));
  for (const definition of definitions) {
    const option = document.createElement("option");
    option.value = definition.name;
    option.textContent = definition.description.split(":")[0];
    selector.append(option);
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    const task = taskInput.value.trim();
    const context = contextInput.value.trim();
    if (task.length < 8) {
      state.textContent = "INPUT REQUIRED";
      summary.textContent = "Please enter at least 8 characters describing the task.";
      return;
    }
    if (task.length > 4000 || context.length > 6000) {
      state.textContent = "INPUT TOO LONG";
      summary.textContent = "Task limit: 4,000 characters. Context limit: 6,000 characters.";
      return;
    }

    try {
      let results;
      let heading;
      if (selector.value === "central") {
        const challenge = runAutonomousChallenge(task, context);
        if (!challenge.ok) throw new Error(challenge.error || "The challenge could not be completed.");
        results = challenge.orchestration.delegated_specialists.map(name => {
          const definition = byName.get(name);
          if (!definition) throw new Error("A routed specialist is not registered: " + name);
          return definition.execute({ task, context });
        });
        heading = "Autonomous Challenge Intelligence completed local analysis";
        output.textContent = JSON.stringify({ challenge, specialist_results: results }, null, 2);
      } else {
        const definition = byName.get(selector.value);
        if (!definition) throw new Error("The selected specialist is not registered.");
        results = [definition.execute({ task, context })];
        heading = results[0].agent_name + " completed a read-only handler run";
        output.textContent = JSON.stringify(results[0], null, 2);
      }
      const failed = results.some(result => !result.ok);
      state.textContent = failed ? "CHECK INPUT" : "HANDLER COMPLETED";
      title.textContent = heading;
      summary.textContent = selector.value === "central" ? "XYFUSS analysed the input, routed specialist handlers, and generated a solution plan. External actions remain approval-gated and are not connected in this release." : "Structured specialist output generated locally. Supplied context is not independently verified; no external action was performed.";
    } catch (error) {
      state.textContent = "EXECUTION ERROR";
      title.textContent = "The handler could not complete";
      summary.textContent = error instanceof Error ? error.message : "Unexpected handler error.";
      output.textContent = "No result was produced.";
    }
  });
}

startSpecialistPlayground();
