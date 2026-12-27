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

import { specialistAgentDefinitions } from "./specialist-agents.js";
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
        results = challenge.solution.workstreams;
        heading = "Autonomous Challenge Intelligence completed local analysis";
        output.textContent = JSON.stringify({ challenge, specialist_results: results }, null, 2);
      } else {
        const definition = byName.get(selector.value);
        if (!definition) throw new Error("The selected specialist is not registered.");
        results = [definition.execute({ task, context })];
        heading = results[0].agent_name + " completed a read-only handler run";
        output.textContent = JSON.stringify(results[0], null, 2);
      }
      const failed = selector.value === "central" ? results.length === 0 : results.some(result => !result.ok);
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


async function loadMyChallenges() {
  const state = document.querySelector("#challenge-register-state");
  const title = document.querySelector("#challenge-register-title");
  const summary = document.querySelector("#challenge-register-summary");
  const list = document.querySelector("#challenge-register-list");
  if (!state || !summary || !list) return;
  const session = sessionStorage.getItem("xyfuss_session");
  if (!session) {
    state.textContent = "SIGN IN REQUIRED";
    summary.textContent = "Sign in with your existing XYFUSS owner account to view private challenge records.";
    list.replaceChildren();
    return;
  }
  state.textContent = "LOADING";
  summary.textContent = "Loading saved challenge records…";
  list.replaceChildren();
  try {
    const response = await fetch("/api/challenges", {
      headers: {"X-Xyfuss-Session": session}
    });
    const data = await response.json();
    if (!response.ok) {
      state.textContent = response.status === 401 ? "SESSION EXPIRED" : "UNAVAILABLE";
      summary.textContent = data.error || "Challenge records could not be loaded.";
      return;
    }
    state.textContent = "OWNER ACCESS";
    title.textContent = "Saved challenges (" + data.total + ")";
    summary.textContent = data.total
      ? "These are the challenge records currently saved in the XYFUSS register."
      : "No challenge records have been saved yet.";
    for (const item of data.challenges || []) {
      const card = document.createElement("article");
      card.className = "metric";
      card.style.marginTop = "12px";
      const heading = document.createElement("h3");
      heading.textContent = item.title;
      card.appendChild(heading);
      const status = document.createElement("p");
      status.className = "small";
      status.textContent = "Status: " + item.status.replaceAll("_", " ");
      card.appendChild(status);
      if (item.organiser) {
        const organiser = document.createElement("p");
        organiser.textContent = "Organiser: " + item.organiser;
        card.appendChild(organiser);
      }
      if (item.deadline) {
        const deadline = document.createElement("p");
        deadline.textContent = "Deadline: " + item.deadline;
        card.appendChild(deadline);
      }
      if (item.source_url) {
        try {
          const url = new URL(item.source_url);
          if (url.protocol === "https:" || url.protocol === "http:") {
            const link = document.createElement("a");
            link.href = url.href;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "Open official challenge page";
            card.appendChild(link);
          }
        } catch (_) {}
      }
      const materials = document.createElement("p");
      materials.textContent = "Requirements: " + item.requirements.length +
        " · Deliverables: " + item.deliverables.length +
        " · Evidence items: " + item.evidence.length;
      card.appendChild(materials);
      list.appendChild(card);
    }
  } catch (_) {
    state.textContent = "CONNECTION ERROR";
    summary.textContent = "Unable to connect to the XYFUSS challenge register.";
  }
}

function setupChallengeRegister() {
  const loginButton = document.querySelector("#challenge-owner-login");
  const refreshButton = document.querySelector("#challenge-refresh");
  const addButton = document.querySelector("#challenge-add");
  if (addButton) addButton.addEventListener("click", async () => {
    const session = sessionStorage.getItem("xyfuss_session");
    const title = document.querySelector("#challenge-new-title").value.trim();
    const source_url = document.querySelector("#challenge-new-url").value.trim();
    const organiser = document.querySelector("#challenge-new-organiser").value.trim();
    const deadline = document.querySelector("#challenge-new-deadline").value.trim();
    const summary = document.querySelector("#challenge-register-summary");
    if (!session) {
      summary.textContent = "Sign in as owner before saving a challenge.";
      return;
    }
    if (!title) {
      summary.textContent = "Enter the challenge name first.";
      return;
    }
    if (source_url) {
      try {
        const parsed = new URL(source_url);
        if (parsed.protocol !== "https:" && parsed.protocol !== "http:") throw new Error();
      } catch (_) {
        summary.textContent = "Enter a valid http or https official challenge URL.";
        return;
      }
    }
    summary.textContent = "Saving joined challenge…";
    try {
      const response = await fetch("/api/challenges", {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-Xyfuss-Session": session},
        body: JSON.stringify({title, source_url, organiser, deadline})
      });
      const data = await response.json();
      if (!response.ok) {
        summary.textContent = data.error || "Challenge could not be saved.";
        return;
      }
      document.querySelector("#challenge-new-title").value = "";
      document.querySelector("#challenge-new-url").value = "";
      document.querySelector("#challenge-new-organiser").value = "";
      document.querySelector("#challenge-new-deadline").value = "";
      await loadMyChallenges();
    } catch (_) {
      summary.textContent = "Unable to save challenge because the server could not be reached.";
    }
  });
  if (loginButton) loginButton.addEventListener("click", async () => {
    const username = document.querySelector("#challenge-owner-username").value.trim();
    const password = document.querySelector("#challenge-owner-password").value;
    const summary = document.querySelector("#challenge-register-summary");
    if (!username || !password) {
      summary.textContent = "Enter your existing XYFUSS owner username and password.";
      return;
    }
    summary.textContent = "Authenticating…";
    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({username, password})
      });
      const data = await response.json();
      if (!response.ok) {
        summary.textContent = data.error || "Owner sign-in failed.";
        return;
      }
      sessionStorage.setItem("xyfuss_session", data.session_id);
      document.querySelector("#challenge-owner-password").value = "";
      await loadMyChallenges();
    } catch (_) {
      summary.textContent = "Unable to connect to XYFUSS authentication.";
    }
  });
  if (refreshButton) refreshButton.addEventListener("click", loadMyChallenges);
  loadMyChallenges();
}
setupChallengeRegister();


async function loadSystemIntegrationStatus() {
  const state = document.querySelector("#system-health-state");
  const title = document.querySelector("#system-health-title");
  const summary = document.querySelector("#system-health-summary");
  const details = document.querySelector("#system-health-details");
  if (!state || !title || !summary || !details) return;

  try {
    const response = await fetch("/api/system/status", {headers: {"Accept": "application/json"}});
    const report = await response.json();
    if (!response.ok) throw new Error(report.error || "System status is unavailable.");

    const agents = report.agents || {};
    const communication = report.communication || {};
    const components = report.components || {};
    state.textContent = String(report.status || "unknown").toUpperCase();
    title.textContent = report.status === "connected"
      ? "Shared-kernel integration checks passed"
      : "Some integration checks need attention";
    summary.textContent =
      (report.services?.registered ?? 0) + " shared services · " +
      (agents.handlers_active ?? 0) + "/" + (agents.registered ?? 0) +
      " registered specialist handlers active · " +
      (communication.event_types ?? 0) + " event types observed.";

    const list = document.createElement("ul");
    for (const [name, available] of Object.entries(components)) {
      const item = document.createElement("li");
      item.textContent = name.replaceAll("_", " ") + ": " + (available ? "available" : "missing");
      list.append(item);
    }
    details.replaceChildren(list);

    if (Array.isArray(report.limitations) && report.limitations.length) {
      const note = document.createElement("p");
      note.className = "playground-hint";
      note.textContent = report.limitations.join(" ");
      details.append(note);
    }
  } catch (error) {
    state.textContent = "UNAVAILABLE";
    title.textContent = "Live integration status could not be loaded";
    summary.textContent = error instanceof Error ? error.message : "Unexpected status error.";
    details.replaceChildren();
  }
}

loadSystemIntegrationStatus();


function setupAgentCollaboration() {
  const form = document.querySelector("#agent-collaboration-form");
  const state = document.querySelector("#agent-collaboration-state");
  const resultState = document.querySelector("#agent-collaboration-result-state");
  const title = document.querySelector("#agent-collaboration-result-title");
  const summary = document.querySelector("#agent-collaboration-result-summary");
  const output = document.querySelector("#agent-collaboration-result-output");
  const submit = document.querySelector("#agent-collaboration-run");
  if (!form || !state || !resultState || !title || !summary || !output || !submit) return;

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const session = sessionStorage.getItem("xyfuss_session");
    if (!session) {
      state.textContent = "Sign in with your owner account in the Challenge Centre first.";
      resultState.textContent = "OWNER SIGN-IN REQUIRED";
      return;
    }
    const client_request = document.querySelector("#agent-collaboration-task").value.trim();
    const agent_ids = document.querySelector("#agent-collaboration-agents").value
      .split(",").map(value => value.trim()).filter(Boolean);
    if (!client_request) {
      state.textContent = "Describe the task first.";
      return;
    }
    if (!agent_ids.length || agent_ids.length > 8) {
      state.textContent = "Select between 1 and 8 registered specialist IDs.";
      return;
    }

    submit.disabled = true;
    state.textContent = "Central Intelligence is coordinating the selected specialists…";
    resultState.textContent = "RUNNING";
    title.textContent = "Specialists are reviewing the task";
    summary.textContent = "Structured handoffs are being recorded.";
    output.textContent = "Waiting for the coordinated report…";
    try {
      const response = await fetch("/api/agents/collaborate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Xyfuss-Session": session
        },
        body: JSON.stringify({client_request, agent_ids})
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Collaboration could not be completed.");
      const report = data.collaboration || {};
      resultState.textContent = String(report.status || data.status || "unknown").toUpperCase();
      title.textContent = "Central Intelligence returned a coordinated report";
      summary.textContent =
        (report.agents_completed_or_partial ?? 0) + " of " +
        (report.agent_count ?? agent_ids.length) +
        " selected specialists completed or partially completed their handoff. " +
        "External actions and submissions were not performed.";
      output.textContent = JSON.stringify(report, null, 2);
      state.textContent = "Collaboration finished. Review every finding and limitation before acting.";
    } catch (error) {
      resultState.textContent = "FAILED";
      title.textContent = "The collaboration could not complete";
      summary.textContent = error instanceof Error ? error.message : "Unexpected collaboration error.";
      output.textContent = "No successful coordinated report was returned.";
      state.textContent = "Check owner sign-in, selected agent IDs, and server availability.";
    } finally {
      submit.disabled = false;
    }
  });
}

setupAgentCollaboration();
