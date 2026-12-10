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
