type DemoOpportunity = {
  id: string;
  title: string;
  category: string;
  summary: string;
  source: string;
  status: string;
};

type AgentDirectory = {
  coordinator: { name: string; role: string };
  agent_count: number;
  specialist_count: number;
  execution_notice: string;
  specialists: Array<{
    id: string;
    name: string;
    role: string;
    generation: string;
    status: string;
  }>;
};

const examples: DemoOpportunity[] = [
  { id: "demo-data-review", title: "CSV data quality review", category: "Software · Data", summary: "A sample project brief asking for duplicate detection, validation rules, and a concise findings report.", source: "Synthetic demonstration record", status: "Example only" },
  { id: "demo-api-fix", title: "Python API debugging", category: "Software · Backend", summary: "A sample brief requesting investigation of a failing endpoint, reproducible tests, and a proposed fix.", source: "Synthetic demonstration record", status: "Example only" },
  { id: "demo-workflow", title: "Small business workflow audit", category: "Automation · Operations", summary: "A sample brief asking for a workflow map, bottleneck analysis, and a safe automation proposal.", source: "Synthetic demonstration record", status: "Example only" }
];

function makeCard(item: DemoOpportunity): HTMLElement {
  const article = document.createElement("article");
  article.className = "opportunity-card";
  const top = document.createElement("div");
  top.className = "card-top";
  const tag = document.createElement("span");
  tag.className = "demo-tag";
  tag.textContent = "SYNTHETIC DEMO";
  const category = document.createElement("span");
  category.className = "category";
  category.textContent = item.category;
  top.append(tag, category);
  const title = document.createElement("h3");
  title.textContent = item.title;
  const summary = document.createElement("p");
  summary.textContent = item.summary;
  const source = document.createElement("p");
  source.className = "category";
  source.textContent = item.source + " · " + item.status;
  const button = document.createElement("button");
  button.className = "card-button";
  button.type = "button";
  button.textContent = "Review this example";
  button.addEventListener("click", () => {
    const prompt = document.querySelector<HTMLTextAreaElement>("#agent-app textarea, #agent-app input[type='text']");
    if (prompt) {
      prompt.value = "Please review this synthetic example opportunity: " + item.title + ". " + item.summary + " Identify missing evidence and create a verification checklist. Make clear this is demonstration data.";
      prompt.dispatchEvent(new Event("input", { bubbles: true }));
      prompt.focus();
      document.querySelector("#assistant")?.scrollIntoView({ behavior: "smooth" });
    } else {
      document.querySelector("#assistant")?.scrollIntoView({ behavior: "smooth" });
    }
  });
  article.append(top, title, summary, source, button);
  return article;
}

function makeAgentCard(agent: AgentDirectory["specialists"][number]): HTMLElement {
  const article = document.createElement("article");
  article.className = "agent-card";
  const top = document.createElement("div");
  top.className = "agent-card-top";
  const title = document.createElement("h3");
  title.textContent = agent.name;
  const number = document.createElement("span");
  number.className = "agent-number";
  number.textContent = String(agent.id === "education" ? 1 :
    agent.id === "cash" ? 2 : agent.id === "health" ? 3 :
    agent.id === "politics" ? 4 : agent.id === "guidance" ? 5 :
    agent.id === "talent" ? 6 : agent.id === "safety" ? 7 :
    agent.id === "research_evidence" ? 8 : agent.id === "coding_engineering" ? 9 :
    agent.id === "execution_delivery" ? 10 : agent.id === "payment_revenue" ? 11 :
    agent.id === "memory_learning" ? 12 : 13).padStart(2, "0");
  top.append(number, title);
  const role = document.createElement("p");
  role.textContent = agent.role;
  const status = document.createElement("span");
  status.className = agent.status === "executable_read_only_handler" ? "agent-badge agent-badge-executable" : "agent-badge";
  status.textContent = agent.status === "executable_read_only_handler" ? "EXECUTABLE · READ-ONLY HANDLER" : "IN DEVELOPMENT";
  article.append(top, role, status);
  return article;
}

const grid = document.querySelector<HTMLElement>("#opportunity-grid");
if (grid) examples.forEach(item => grid.append(makeCard(item)));

async function loadAgentDirectory(): Promise<void> {
  const agentGrid = document.querySelector<HTMLElement>("#agent-grid");
  const coordinatorName = document.querySelector<HTMLElement>("#coordinator-name");
  const coordinatorRole = document.querySelector<HTMLElement>("#coordinator-role");
  const total = document.querySelector<HTMLElement>("#agent-total");
  const notice = document.querySelector<HTMLElement>("#ecosystem-notice");
  if (!agentGrid) return;
  try {
    const response = await fetch("./xyfuss-agent-ecosystem.json", { cache: "no-cache" });
    if (!response.ok) throw new Error("Agent directory request failed: " + response.status);
    const directory = await response.json() as AgentDirectory;
    if (directory.specialists.length !== 13 || directory.agent_count !== 14) {
      throw new Error("Agent directory count does not match the 14-agent architecture.");
    }
    if (coordinatorName) coordinatorName.textContent = directory.coordinator.name;
    if (coordinatorRole) coordinatorRole.textContent = directory.coordinator.role;
    if (total) total.textContent = String(directory.agent_count);
    if (notice) notice.textContent = directory.execution_notice;
    agentGrid.replaceChildren(...directory.specialists.map(makeAgentCard));
  } catch (error) {
    console.error("XYFUSS agent directory failed to load", error);
    agentGrid.textContent = "The agent directory could not load. Please refresh the page.";
  }
}

void loadAgentDirectory();