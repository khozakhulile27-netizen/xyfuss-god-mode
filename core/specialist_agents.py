"""First operational handlers for the twelve additional XYFUSS specialists.

These agents provide bounded, read-only analysis. Public-search specialists use
only the configured provider and preserve result URLs; they never claim that
search snippets prove a claim. Local-analysis specialists use only task input.
No handler performs external actions, changes persistent memory, or moves money.
"""
from datetime import datetime, timezone
from urllib.parse import urlparse


def _timestamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _clean(value, limit=3000):
    if value is None:
        return ""
    return " ".join(str(value).split())[:limit]


class DomainSpecialistAgent:
    """Shared response contract and bounded public-search helper."""

    agent_id = "specialist"
    label = "Specialist"
    query_prefix = ""
    search_enabled = False
    max_results = 5

    def __init__(self, search_provider=None):
        self.search_provider = search_provider
        self.last_report = None

    def _search(self, question):
        if not self.search_enabled:
            return [], ["This agent uses task-context analysis and does not perform public web searches."]
        if self.search_provider is None:
            return [], ["Public search unavailable: no provider is connected."]
        try:
            query = (self.query_prefix + " " + question).strip()
            raw = self.search_provider.search(query, max_results=self.max_results)
            if not isinstance(raw, list):
                raise ValueError("Search provider returned an unexpected result format.")
            sources = []
            seen = set()
            for item in raw[:self.max_results]:
                if not isinstance(item, dict):
                    continue
                url = _clean(item.get("url"), 1000)
                title = _clean(item.get("title"), 300)
                try:
                    parsed_url = urlparse(url)
                except ValueError:
                    continue
                if (
                    parsed_url.scheme.lower() not in {"http", "https"}
                    or not parsed_url.hostname
                    or parsed_url.username is not None
                    or parsed_url.password is not None
                    or not title
                    or url in seen
                ):
                    continue
                seen.add(url)
                sources.append({
                    "title": title,
                    "url": url,
                    "description": _clean(item.get("description"), 1000),
                    "provider": _clean(item.get("source") or self.agent_id, 100),
                    "evidence_status": "search_result_unverified",
                })
            return sources, ([] if sources else ["The configured search provider returned no usable results."])
        except Exception as exc:
            return [], [f"Public search unavailable: {type(exc).__name__}: {_clean(exc, 300)}"]

    def analyse(self, question, context):
        sources, limitations = self._search(question)
        findings = [{
            "topic": question,
            "assessment": "Initial domain research only.",
            "sources": sources,
        }]
        if self.search_enabled and not sources:
            limitations.append("No factual conclusion should be drawn without usable source material.")
        return findings, sources, limitations, []

    def handle(self, message):
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary.")
        context = payload.get("task_context", {})
        if not isinstance(context, dict):
            context = {}
        context = dict(context)
        context.setdefault("consent_scope", message.get("consent_scope"))
        question = _clean(
            payload.get("client_request")
            or payload.get("question")
            or payload.get("goal")
            or payload.get("task")
            or message.get("purpose"),
            2000,
        )
        if not question:
            return self._response(message, "needs_input", "A clear task is required.", [],
                                  ["Provide a specific question or task."], [])
        findings, sources, limitations, risk_flags = self.analyse(question, context)
        status = "completed"
        if self.search_enabled and not sources:
            status = "partial"
        summary = f"{self.label} completed a bounded assessment."
        response = self._response(message, status, summary, findings, limitations, risk_flags)
        response["sources"] = sources
        response["research_metadata"] = {
            "agent_id": self.agent_id,
            "source_count": len(sources),
            "search_performed": bool(self.search_enabled and self.search_provider is not None and sources),
            "created_at": _timestamp(),
        }
        self.last_report = response
        return response

    def _response(self, message, status, summary, findings, limitations, risk_flags):
        return {
            "task_id": message["task_id"],
            "agent_id": self.agent_id,
            "status": status,
            "summary": summary,
            "findings": findings,
            "limitations": limitations,
            "risk_flags": risk_flags,
            "recommended_next_step": "Review the findings and cited source material before acting.",
            "requires_human_approval": False,
            "created_at": _timestamp(),
        }


class CashAgent(DomainSpecialistAgent):
    agent_id, label = "cash", "Cash Agent"
    query_prefix = "legitimate income opportunities jobs grants freelancing small business"
    search_enabled = True

    def analyse(self, question, context):
        findings, sources, limitations, risks = super().analyse(question, context)
        findings[0]["checks"] = [
            "Check whether applying requires an upfront fee.",
            "Confirm eligibility, closing date, payment terms, and the official provider.",
            "Compare expected income with costs and time required.",
        ]
        findings[0]["warning"] = "Never pay a recruiter or grant intermediary merely to release promised earnings."
        return findings, sources, limitations, risks


class HealthAgent(DomainSpecialistAgent):
    agent_id, label = "health", "Health Agent"
    query_prefix = "public health guidance government health service clinical information"
    search_enabled = True

    def analyse(self, question, context):
        findings, sources, limitations, risks = super().analyse(question, context)
        findings[0]["safety_note"] = (
            "This is health education, not diagnosis or treatment. For emergencies, seek local emergency care; "
            "for personal medical decisions, consult a qualified clinician."
        )
        limitations.append("Search results are not a substitute for professional assessment or emergency care.")
        return findings, sources, limitations, risks


class PoliticsCivicAgent(DomainSpecialistAgent):
    agent_id, label = "politics_civic", "Politics and Civic Agent"
    query_prefix = "official government public services legislation civic rights policy"
    search_enabled = True

    def analyse(self, question, context):
        findings, sources, limitations, risks = super().analyse(question, context)
        findings[0]["verification_checks"] = [
            "Prefer official government, court, electoral, or legislative sources.",
            "Check jurisdiction and the date the rule or announcement took effect.",
            "Separate enacted law from proposals, commentary, and political claims.",
        ]
        limitations.append("Legal rights and government procedures depend on jurisdiction and may change.")
        return findings, sources, limitations, risks


class GuidanceAgent(DomainSpecialistAgent):
    agent_id, label = "guidance", "Guidance Agent"

    def analyse(self, question, context):
        options = context.get("options", [])
        if not isinstance(options, list):
            options = []
        findings = [{
            "goal": question,
            "options_supplied": [_clean(item, 300) for item in options[:10]],
            "decision_framework": [
                "Clarify the desired outcome and deadline.",
                "Compare cost, time, eligibility, risk, and reversibility.",
                "Choose a small, low-risk next step and review the result.",
            ],
            "tradeoffs": "No option-specific recommendation is possible until concrete alternatives and constraints are supplied.",
        }]
        return findings, [], ["This is decision support, not a substitute for the user's judgement."], []


class SafetyAgent(DomainSpecialistAgent):
    agent_id, label = "safety", "Safety Agent"
    query_prefix = "official safety guidance fraud prevention cybersecurity consumer protection"
    search_enabled = True

    def analyse(self, question, context):
        findings, sources, limitations, risks = super().analyse(question, context)
        findings[0]["risk_review"] = [
            "Identify who benefits and what access, money, data, or physical action is requested.",
            "Check identity and claims through an independent official channel.",
            "Avoid irreversible actions until evidence is independently confirmed.",
        ]
        risks.append({
            "type": "unverified_activity",
            "severity": "review",
            "meaning": "The proposed activity has not been independently verified; pause before irreversible action.",
        })
        return findings, sources, limitations, risks


class CodingEngineeringAgent(DomainSpecialistAgent):
    agent_id, label = "coding_engineering", "Coding and Engineering Agent"

    def __init__(self, repository_intelligence=None, remote_repository_analyzer=None):
        super().__init__()
        self.repository_intelligence = repository_intelligence
        self.remote_repository_analyzer = remote_repository_analyzer

    def analyse(self, question, context):
        context = context if isinstance(context, dict) else {}
        repository_context = context.get("repository_context", {})
        if not isinstance(repository_context, dict):
            repository_context = {}

        wants_repository_understanding = any(
            token in str(question).lower()
            for token in (
                "understand this repository",
                "understand xyfuss",
                "analyse this repository",
                "analyze this repository",
                "map this codebase",
                "explain this project",
                "understand the code",
                "repository overview",
            )
        ) or context.get("operation") == "repository_understanding"

        if wants_repository_understanding and self.repository_intelligence is not None:
            remote_name = context.get("repository") or repository_context.get("repository")
            try:
                if remote_name:
                    if self.remote_repository_analyzer is None:
                        raise RuntimeError("Remote repository analysis is not configured.")
                    remote_result = self.remote_repository_analyzer.analyze(
                        remote_name,
                        branch=context.get("branch") or repository_context.get("branch"),
                    )
                    if not isinstance(remote_result, dict) or not isinstance(remote_result.get("analysis"), dict):
                        raise ValueError("Remote repository analyzer returned an unexpected report.")
                    report = remote_result["analysis"]
                    source_description = (
                        "Derived from a bounded temporary snapshot of safe text files "
                        "retrieved from the stated GitHub commit."
                    )
                    remote_metadata = {
                        key: remote_result.get(key)
                        for key in (
                            "repository", "branch", "commit_sha", "tree_sha",
                            "coverage", "source_files", "read_only",
                            "code_executed", "snapshot_lifecycle",
                        )
                    }
                else:
                    project_path = context.get("project_path") or repository_context.get("project_path") or "."
                    report = self.repository_intelligence.analyze(project_path)
                    if not isinstance(report, dict):
                        raise ValueError("Repository intelligence returned an unexpected report.")
                    source_description = "Derived from files readable at the supplied local project path."
                    remote_metadata = None

                architecture = report.get("architecture", {})
                dependencies = report.get("dependencies", {})
                if not isinstance(architecture, dict):
                    architecture = {}
                if not isinstance(dependencies, dict):
                    dependencies = {}
                findings = {
                    "engineering_task": question,
                    "operation": "repository_understanding",
                    "status": "analysis_completed",
                    "project": report.get("project", {}),
                    "scan_summary": report.get("scan", {}),
                    "architecture_groups": {
                        key: len(value) for key, value in architecture.items()
                        if isinstance(value, (list, tuple, set, dict))
                    },
                    "dependency_counts": {
                        "internal": dependencies.get("internal_count", 0),
                        "external": dependencies.get("external_count", 0),
                    },
                    "entry_points": report.get("entry_points", []),
                    "investigation_priorities": report.get("investigation_priorities", []),
                    "evidence_boundary": (
                        source_description + " Static inspection does not prove runtime behaviour "
                        "or establish that every repository file was inspected."
                    ),
                    "execution_status": "read_only_analysis",
                }
                if remote_metadata is not None:
                    findings["remote_snapshot"] = remote_metadata
                limitations = [
                    "Repository source was inspected as data; no repository code was executed or changed.",
                    "Runtime behaviour is not established by static inspection alone.",
                ]
                if remote_metadata is not None:
                    limitations.append(
                        "Remote coverage is bounded; inspect coverage.skipped_files and "
                        "coverage.read_failures before treating this as a complete repository review."
                    )
                return [findings], [], limitations, []
            except Exception as exc:
                return ([{
                    "engineering_task": question,
                    "operation": "repository_understanding",
                    "status": "analysis_failed",
                    "error": _clean(exc, 500),
                    "execution_status": "read_only_analysis",
                }], [], ["Repository analysis failed; no code was changed or executed."], [])

        findings = [{
            "engineering_task": question,
            "repository_context_supplied": bool(repository_context),
            "repository_details": {
                key: _clean(repository_context.get(key), 1000)
                for key in ("repository", "branch", "files", "error", "constraints")
                if repository_context.get(key) is not None
            },
            "workflow": [
                "Reproduce the issue with a focused test.",
                "Inspect the smallest relevant code path and its callers.",
                "Make a minimal change with regression coverage.",
                "Run focused tests, then the full suite, and review the diff.",
            ],
            "execution_status": "analysis_only",
        }]
        limitations = ["No repository files were fetched or modified by this handler."]
        if not repository_context:
            limitations.append("Supply repository files, paths, logs, or a GitHub connection result for code-specific findings.")
        return findings, [], limitations, []


class ExecutionDeliveryAgent(DomainSpecialistAgent):
    agent_id, label = "execution_delivery", "Execution and Delivery Agent"

    def analyse(self, question, context):
        approval = context.get("approval_status", "not_provided")
        approved = approval is True or str(approval).lower() in {"approved", "true"}
        findings = [{
            "task": question,
            "approval_status": _clean(approval, 100),
            "execution_status": "ready_for_human_review" if approved else "blocked_pending_explicit_approval",
            "delivery_checklist": [
                "Confirm the requested scope and acceptance criteria.",
                "Confirm required permissions and explicit approval.",
                "Verify the deliverable independently before marking it complete.",
            ],
            "external_action_performed": False,
        }]
        limitations = ["This handler does not execute commands, contact third parties, or modify external systems."]
        if not approved:
            limitations.append("No explicit approval was supplied; execution remains blocked.")
        return findings, [], limitations, []


class PaymentRevenueAgent(DomainSpecialistAgent):
    agent_id, label = "payment_revenue", "Payment and Revenue Agent"

    def analyse(self, question, context):
        records = context.get("payment_records", [])
        if not isinstance(records, list):
            records = []
        safe_records = []
        for record in records[:20]:
            if not isinstance(record, dict):
                continue
            safe_records.append({
                "reference": _clean(record.get("reference"), 100),
                "status": _clean(record.get("status"), 100),
                "amount": _clean(record.get("amount"), 50),
                "currency": _clean(record.get("currency"), 10),
                "evidence": _clean(record.get("evidence"), 500),
            })
        findings = [{
            "payment_question": question,
            "records_reviewed": len(safe_records),
            "records": safe_records,
            "reconciliation_steps": [
                "Match the reference, amount, currency, and date against the bank or payment-provider statement.",
                "Distinguish pending, authorised, settled, reversed, and refunded statuses.",
                "Use the bank or provider's official dispute channel for unresolved transactions.",
            ],
            "credentials_requested": False,
        }]
        return findings, [], ["No bank or payment-provider account was accessed; supplied records are not independently verified.",
                              "Never provide a PIN, password, CVV, or one-time password to this agent."], []


class MemoryLearningAgent(DomainSpecialistAgent):
    agent_id, label = "memory_learning", "Memory and Learning Agent"

    def analyse(self, question, context):
        consent = context.get("consent_scope")
        supplied = context.get("memory_items", [])
        if not isinstance(supplied, list):
            supplied = []
        if not isinstance(consent, str) or not consent.strip():
            return ([{
                "task": question,
                "status": "needs_consent",
                "items_processed": 0,
            }], [], ["No memory was processed because an explicit consent scope was not supplied."], [])
        items = [_clean(item, 1000) for item in supplied[:20] if isinstance(item, str) and item.strip()]
        return ([{
            "task": question,
            "status": "review_only",
            "items_processed": len(items),
            "supplied_items": items,
            "persistence": "none",
        }], [], ["This handler does not read, write, or delete persistent memory; it only reviews items supplied in this task.",
                 "Do not include passwords, account numbers, or other secrets."], [])


class OpportunityVerificationAgent(DomainSpecialistAgent):
    agent_id, label = "opportunity_verification", "Opportunity Verification Agent"
    query_prefix = "official employer opportunity vacancy grant application eligibility terms"
    search_enabled = True

    def analyse(self, question, context):
        findings, sources, limitations, risks = super().analyse(question, context)
        findings[0]["verification_checklist"] = [
            "Confirm the organisation and opportunity on its official website.",
            "Check eligibility, deadlines, location, compensation, and complete terms.",
            "Check whether any fee, deposit, or purchase is demanded.",
            "Contact the organisation using independently obtained contact details.",
        ]
        findings[0]["assessment"] = "unverified"
        findings[0]["warning"] = "Search-result presence is not proof that an opportunity is genuine."
        limitations.append("No definitive fraud or legitimacy determination is made from search results alone.")
        return findings, sources, limitations, risks


class MarketingAgent(DomainSpecialistAgent):
    """Create an evidence-aware marketing plan without publishing or spending."""

    agent_id, label = "marketing", "Marketing Agent"

    def analyse(self, question, context):
        campaign = context.get("campaign_context", {})
        if not isinstance(campaign, dict):
            campaign = {}
        fields = ("product_or_service", "target_audience", "value_proposition",
                  "campaign_objective", "budget", "geography")
        supplied = {
            key: _clean(campaign.get(key), 500)
            for key in fields
            if campaign.get(key) is not None
        }
        channels = campaign.get("channels", [])
        if not isinstance(channels, list):
            channels = []
        channels = [_clean(item, 100) for item in channels[:10] if isinstance(item, str)]
        findings = [{
            "marketing_goal": question,
            "campaign_context_supplied": supplied,
            "channels_supplied": channels,
            "planning_framework": [
                "Define one measurable campaign objective and the audience it serves.",
                "State a specific value proposition that can be supported by evidence.",
                "Choose channels based on audience access, cost, and the ability to measure results.",
                "Prepare a small test, compare results, and revise before increasing spend.",
            ],
            "measurement_plan": [
                "Track reach and qualified visits.",
                "Track enquiries, conversion rate, and cost per acquired customer where spend is used.",
                "Compare revenue with fulfilment, platform, advertising, and payment costs.",
            ],
            "execution_status": "planning_only",
            "external_action_performed": False,
        }]
        limitations = [
            "No advertisement was created, published, or paid for by this handler.",
            "No sales, reach, or revenue outcome is guaranteed.",
            "Claims, pricing, product availability, and audience assumptions must be checked before publication.",
        ]
        if not supplied and not channels:
            limitations.append("Supply product, audience, offer, objective, and budget details for a tailored campaign plan.")
        return findings, [], limitations, []


class CustomerSupportAgent(DomainSpecialistAgent):
    """Structure customer-support triage and draft safe response guidance."""

    agent_id, label = "customer_support", "Customer Support Agent"

    def analyse(self, question, context):
        support = context.get("support_context", {})
        if not isinstance(support, dict):
            support = {}
        allowed = ("product_or_service", "issue_type", "order_reference",
                   "order_status", "customer_message", "support_channel")
        supplied = {
            key: _clean(support.get(key), 500)
            for key in allowed
            if support.get(key) is not None
        }
        issue = (supplied.get("issue_type", "") + " " +
                 supplied.get("customer_message", "")).lower()
        if any(term in issue for term in ("refund", "return", "cancel")):
            category = "refund_or_return_review"
        elif any(term in issue for term in ("delivery", "shipping", "late", "tracking")):
            category = "delivery_or_tracking_review"
        elif any(term in issue for term in ("payment", "charged", "billing", "transaction")):
            category = "payment_query_review"
        elif any(term in issue for term in ("damaged", "broken", "fault", "defect")):
            category = "product_quality_review"
        else:
            category = "general_support_triage"
        findings = [{
            "support_request": question,
            "customer_context_supplied": supplied,
            "suggested_category": category,
            "triage_steps": [
                "Acknowledge the concern and restate the issue without making unsupported promises.",
                "Check the order or service record through an authorised support system.",
                "Apply the published policy and explain the next step and expected response time.",
                "Escalate unresolved, safety-related, or disputed payment issues to an authorised human.",
            ],
            "response_guidance": "Thank you for contacting us. We understand your concern. We will review the details against the relevant order and policy, then update you with the next step. Please do not send passwords, PINs, CVVs, or one-time codes.",
            "external_action_performed": False,
        }]
        limitations = [
            "No customer account, order system, inbox, or payment provider was accessed.",
            "No message was sent and no refund, cancellation, or account change was performed.",
            "Confirm the applicable policy and transaction facts before promising an outcome.",
        ]
        if not supplied:
            limitations.append("Provide only the minimum non-sensitive issue details needed for a useful triage plan.")
        return findings, [], limitations, []
