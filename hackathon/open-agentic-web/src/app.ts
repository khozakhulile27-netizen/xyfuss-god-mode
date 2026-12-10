type DemoOpportunity = {
  id: string;
  title: string;
  category: string;
  summary: string;
  source: string;
  status: string;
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

const grid = document.querySelector<HTMLElement>("#opportunity-grid");
if (grid) examples.forEach(item => grid.append(makeCard(item)));
