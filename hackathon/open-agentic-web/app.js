const examples = [
  {id:"demo-data-review",title:"CSV data quality review",category:"Software · Data",summary:"A sample project brief asking for duplicate detection, validation rules, and a concise findings report.",source:"Synthetic demonstration record",status:"Example only"},
  {id:"demo-api-fix",title:"Python API debugging",category:"Software · Backend",summary:"A sample brief requesting investigation of a failing endpoint, reproducible tests, and a proposed fix.",source:"Synthetic demonstration record",status:"Example only"},
  {id:"demo-workflow",title:"Small business workflow audit",category:"Automation · Operations",summary:"A sample brief asking for a workflow map, bottleneck analysis, and a safe automation proposal.",source:"Synthetic demonstration record",status:"Example only"}
];
function card(item){
 const article=document.createElement("article");article.className="opportunity-card";
 const top=document.createElement("div");top.className="card-top";
 const tag=document.createElement("span");tag.className="demo-tag";tag.textContent="SYNTHETIC DEMO";
 const cat=document.createElement("span");cat.className="category";cat.textContent=item.category;top.append(tag,cat);
 const h=document.createElement("h3");h.textContent=item.title;
 const p=document.createElement("p");p.textContent=item.summary;
 const source=document.createElement("p");source.className="category";source.textContent=item.source+" · "+item.status;
 const btn=document.createElement("button");btn.className="card-button";btn.type="button";btn.textContent="Review this example";
 btn.addEventListener("click",()=>{const prompt=document.querySelector("#agent-app textarea, #agent-app input[type='text']");if(prompt){prompt.value="Please review this synthetic example opportunity: "+item.title+". "+item.summary+" Identify missing evidence and create a verification checklist. Make clear this is demonstration data.";prompt.dispatchEvent(new Event("input",{bubbles:true}));prompt.focus();}document.querySelector("#assistant")?.scrollIntoView({behavior:"smooth"});});
 article.append(top,h,p,source,btn);return article;
}
const grid=document.querySelector("#opportunity-grid");if(grid)examples.forEach(item=>grid.append(card(item)));
