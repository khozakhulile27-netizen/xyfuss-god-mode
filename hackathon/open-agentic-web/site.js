const RUNTIME_BASE = "https://cdn.jsdelivr.net/gh/cognizant-ai-labs/agentic-web@7d99d6361743812963d071c65705a151e1e09293/skills/agentify-website/runtime/";

async function startAgent() {
  const status = document.querySelector("#assistant-status");
  const siteBase = new URL("./", import.meta.url).href;
  try {
    const { boot } = await import(RUNTIME_BASE + "index.js");
    const result = await boot("#agent-app", {
      originUrl: siteBase,
      sandboxWorkerUrl: RUNTIME_BASE + "sandbox-worker.js"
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
