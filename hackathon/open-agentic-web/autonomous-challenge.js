import { runCentralIntelligence, specialistAgentDefinitions } from "./specialist-agents.js";

const SENSITIVE_PATTERNS = [
  /\b(?:password|passcode|otp|one[- ]time pin|verification code)\s*[:=]\s*\S+/gi,
  /\b(?:sk|api)[-_ ]?key\s*[:=]\s*\S+/gi,
  /\b\d{13,19}\b/g
];

function redactSensitiveText(value) {
  return SENSITIVE_PATTERNS.reduce((text, pattern) => text.replace(pattern, "[REDACTED SENSITIVE VALUE]"), value);
}

function extractRequirements(text) {
  const lines = text.split(/\n+/).map(line => line.trim()).filter(Boolean);
  const requirementLines = lines.filter(line =>
    /^(?:[-*•]|\d+[.)])\s+/.test(line) ||
    /\b(?:must|required|requirement|deadline|budget|constraint|acceptance criteria|deliverable)\b/i.test(line)
  );
  return [...new Set(requirementLines)].slice(0, 20);
}

function identifyInputType(task, context) {
  const text = task + "\n" + context;
  if (/\b(?:document|brief|proposal|report|essay|contract|policy|instructions|requirements)\b/i.test(text) || context.length > 500) return "written_brief_or_document";
  if (/\b(?:bug|error|code|api|software|build|test|deploy)\b/i.test(text)) return "engineering_challenge";
  if (/\b(?:compare|research|investigate|evidence|source|verify)\b/i.test(text)) return "research_or_evidence_question";
  return "general_problem_or_task";
}

function identifyApprovalGates(text) {
  const gates = [];
  if (/\b(?:pay|payment|purchase|buy|transfer|refund|bank)\b/i.test(text)) gates.push("Financial actions require explicit user approval and a trusted payment tool.");
  if (/\b(?:send|email|message|contact|call|publish|post)\b/i.test(text)) gates.push("External communication or publishing requires explicit user approval and an authorised connector.");
  if (/\b(?:submit|apply|register|sign|accept|agree|contract)\b/i.test(text)) gates.push("Submissions, applications, signatures, and commitments require explicit user approval.");
  if (/\b(?:delete|remove|overwrite|deploy|production|database|server)\b/i.test(text)) gates.push("Destructive, production, or infrastructure changes require explicit approval, backups, and a suitable execution tool.");
  return gates;
}

export function runAutonomousChallenge(taskInput, contextInput = "") {
  const task = String(taskInput ?? "").trim();
  const context = String(contextInput ?? "").trim();
  if (task.length < 8) return { ok: false, error: "Describe the challenge in at least 8 characters." };
  if (task.length > 4000 || context.length > 6000) return { ok: false, error: "Challenge limit: 4,000 characters. Context limit: 6,000 characters." };

  const safeTask = redactSensitiveText(task);
  const safeContext = redactSensitiveText(context);
  const combined = safeTask + "\n" + safeContext;
  const routing = runCentralIntelligence(safeTask, safeContext);
  const definitions = new Map(specialistAgentDefinitions().map(agent => [agent.name, agent]));
  const specialistRuns = routing.delegated_agents.map(name => {
    const specialist = definitions.get(name);
    if (!specialist) return { ok: false, specialist: name, error: "Routed specialist is not registered." };
    return specialist.execute({ task: safeTask, context: safeContext });
  });
  const requirements = extractRequirements(combined);
  const approvalGates = identifyApprovalGates(combined);
  const localSteps = [...new Set(specialistRuns.flatMap(run => run.ok ? run.output.recommended_actions : []))];
  const executionPlan = localSteps.map((description, index) => ({
    step: index + 1,
    description,
    status: "planned",
    execution_scope: "local_analysis_only"
  }));

  return {
    ok: specialistRuns.every(run => run.ok),
    challenge_name: "XYFUSS Autonomous Challenge Intelligence",
    input_analysis: {
      input_type: identifyInputType(safeTask, safeContext),
      objective: safeTask,
      context_received: Boolean(safeContext),
      requirements_and_constraints_found: requirements,
      requirement_extraction_note: "Extracted from visitor-supplied text; these are not independently verified."
    },
    orchestration: {
      coordinator: "Central Intelligence",
      mode: "autonomous_local_analysis_and_specialist_orchestration",
      delegated_specialists: routing.delegated_agents,
      specialist_runs: specialistRuns.length,
      routing_reason: routing.delegation_reason
    },
    solution: {
      workstreams: specialistRuns.filter(run => run.ok).map(run => ({
        specialist: run.agent_name,
        deliverable: run.output.deliverable,
        recommended_actions: run.output.recommended_actions
      })),
      execution_plan: executionPlan,
      next_decision: "Review the plan, connect any required authorised tools, and approve consequential external actions before execution."
    },
    autonomy_status: {
      completed_automatically: ["Input screening", "Objective and requirement extraction", "Specialist selection", "Local specialist handler execution", "Structured solution planning"],
      not_performed: ["Independent web research", "External file or account changes", "Messages or submissions", "Payments or purchases", "Deployment or destructive operations"],
      approval_gates: approvalGates,
      external_execution_status: "Not executed: this static browser release has no authorised external execution connector."
    },
    evidence_and_limits: {
      visitor_input_is_unverified: true,
      verified_facts: [],
      source_fetching_performed: false,
      note: "This console analyses only the text supplied by the visitor. It does not fetch URLs, independently verify claims, or prove that a proposed solution works. Specialist outputs are structured plans, not proof of external completion."
    },
    safety: {
      sensitive_value_redaction_applied: safeTask !== task || safeContext !== context,
      human_approval_required_for_consequential_actions: true,
      approval_gates: approvalGates
    }
  };
}
