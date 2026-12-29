let sessionId = sessionStorage.getItem("xyfuss_session");
let conversationId = sessionStorage.getItem("xyfuss_conversation_id");

function showAssistant() {
    document.getElementById("assistant").style.display = "block";
    document.getElementById("login").style.display = "none";
    document.getElementById("dashboard").style.display = "none";
    document.getElementById("assistant").scrollIntoView({behavior:"smooth"});
}

function showLogin() {
    document.getElementById("assistant").style.display = "none";
    document.getElementById("login").style.display = "block";
    document.getElementById("dashboard").style.display = "none";
    document.getElementById("login").scrollIntoView({behavior:"smooth"});
}

function hideLogin() {
    document.getElementById("login").style.display = "none";
    showAssistant();
}

function toggleCustomerDetails() {
    const requestType = document.getElementById("requestType");
    const details = document.getElementById("customerDetails");

    if (requestType && details) {
        details.style.display =
            requestType.value === "customer_work" ? "block" : "none";
    }
}

async function discoverClientServices() {
    const queryInput = document.getElementById("clientDiscoveryQuery");
    const categoryInput = document.getElementById("clientDiscoveryCategory");
    const results = document.getElementById("clientDiscoveryResults");
    if (!queryInput || !categoryInput || !results) return;

    const query = queryInput.value.trim();
    if (!query) {
        results.textContent = "Enter what you are looking for.";
        return;
    }
    if (query.length > 240) {
        results.textContent = "Keep your search under 240 characters.";
        return;
    }

    results.textContent = "Searching Xyfuss's public catalogue...";
    try {
        const response = await fetch("/customer/discover", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                query,
                category: categoryInput.value || null
            })
        });
        const data = await response.json();
        if (!response.ok) {
            results.textContent = data.error || "Discovery is unavailable.";
            return;
        }

        const currentCategory = categoryInput.value;
        const categories = Array.isArray(data.catalogue_categories)
            ? data.catalogue_categories : [];
        categoryInput.replaceChildren();
        const all = document.createElement("option");
        all.value = "";
        all.textContent = "All categories";
        categoryInput.appendChild(all);
        for (const category of categories) {
            const option = document.createElement("option");
            option.value = category;
            option.textContent = String(category).replaceAll("_", " ");
            categoryInput.appendChild(option);
        }
        categoryInput.value = categories.includes(currentCategory) ? currentCategory : "";

        const heading = document.createElement("p");
        heading.textContent = String(data.result_count || 0) + " matching catalogue item(s).";
        results.replaceChildren(heading);

        const items = Array.isArray(data.results) ? data.results : [];
        for (const item of items) {
            if (!item || typeof item !== "object") continue;
            const card = document.createElement("article");
            card.className = "metric";
            card.style.marginTop = "10px";

            const title = document.createElement("h4");
            title.textContent = String(item.name || "Registered service");
            const detail = document.createElement("p");
            detail.textContent = String(item.description || "No public description is available.");
            const meta = document.createElement("p");
            meta.className = "small";
            const score = Number(item.match_score);
            meta.textContent = "Category: " + String(item.category || "general") +
                " · Match: " + (Number.isFinite(score) ? Math.round(score * 100) : 0) + "%" +
                " · Status: " + String(item.availability || "not verified").replaceAll("_", " ");
            const next = document.createElement("p");
            next.textContent = String(item.next_step || "Ask Xyfuss to confirm availability.");
            card.append(title, detail, meta, next);
            results.appendChild(card);
        }

        if (items.length === 0) {
            const empty = document.createElement("p");
            empty.textContent = "No catalogue matches yet. Try another phrase or ask Xyfuss directly below.";
            results.appendChild(empty);
        }

        const note = document.createElement("p");
        note.className = "small";
        note.textContent = Array.isArray(data.limitations) ? data.limitations.join(" ") : "";
        results.appendChild(note);
    } catch (error) {
        results.textContent = "Unable to connect to Xyfuss discovery.";
    }
}

async function sendCustomerRequest() {
    const input = document.getElementById("customerRequest");
    const result = document.getElementById("assistantResult");
    const requestType = document.getElementById("requestType");

    if (!input.value.trim()) {
        result.textContent = "Please tell Xyfuss what you need help with.";
        return;
    }

    const payload = {
        request: input.value.trim()
    };

    if (requestType && requestType.value === "conversation") {
        result.textContent = "XYFUSS is listening and consulting its connected specialists...";
        try {
            const response = await fetch("/api/assistant/chat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({
                    message: input.value.trim(),
                    conversation_id: conversationId
                })
            });
            const data = await response.json();
            if (!response.ok) {
                result.textContent = data.error || "XYFUSS could not answer right now.";
                return;
            }
            if (data.conversation_id) {
                conversationId = data.conversation_id;
                sessionStorage.setItem("xyfuss_conversation_id", conversationId);
            }
            result.textContent = data.answer || "XYFUSS received your message.";
            result.textContent += "\n\nSpecialists consulted: " +
                (data.specialists_consulted ?? 0) +
                " · Active handlers: " + (data.specialists_with_handlers ?? 0);
            return;
        } catch (error) {
            result.textContent = "Unable to connect to XYFUSS right now.";
            return;
        }
    }

    if (requestType && requestType.value === "customer_work") {
        payload.customer_name =
            document.getElementById("customerName").value.trim();
        payload.email =
            document.getElementById("customerEmail").value.trim();
        payload.phone =
            document.getElementById("customerPhone").value.trim();
        payload.company =
            document.getElementById("customerCompany").value.trim();
        payload.authorize_email_delivery = Boolean(
            document.getElementById("authorizeEmailDelivery")?.checked
        );

        if (!payload.customer_name) {
            result.textContent = "Please enter your name for a work request.";
            return;
        }
    }

    result.textContent = "Xyfuss is processing your request...";

    try {
        const response = await fetch("/customer/assist", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (!response.ok) {
            result.textContent =
                data.error || "Xyfuss could not process the request.";
            return;
        }

        if (data.result && Array.isArray(data.result)) {
            result.textContent =
                data.message + "\n\nQualified opportunities: " +
                data.result.length;
        } else {
            result.textContent =
                data.message || "Request received by Xyfuss.";
        }
    } catch (error) {
        result.textContent = "Unable to connect to Xyfuss right now.";
    }
}

async function login() {
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;
    const result = document.getElementById("loginResult");

    if (!username || !password) {
        result.textContent = "Username and password are required.";
        return;
    }

    result.textContent = "Signing in...";

    try {
        const response = await fetch("/auth/login", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                username: username,
                password: password
            })
        });

        const data = await response.json();

        if (!response.ok) {
            result.textContent = data.error || "Login failed.";
            return;
        }

        sessionId = data.session_id;
        sessionStorage.setItem("xyfuss_session", sessionId);

        result.textContent = "Authentication successful.";
        await loadDashboard();
    } catch (error) {
        result.textContent = "Unable to connect to Xyfuss.";
    }
}

async function loadDashboard() {
    if (!sessionId) {
        showLogin();
        return;
    }

    document.getElementById("assistant").style.display = "none";
    document.getElementById("login").style.display = "none";
    document.getElementById("dashboard").style.display = "block";

    const result = document.getElementById("dashboardStatus");
    result.textContent = "Loading Xyfuss dashboard...";

    try {
        const response = await fetch("/api/dashboard", {
            headers: {
                "X-Xyfuss-Session": sessionId
            }
        });

        const data = await response.json();

        if (response.status === 401) {
            sessionStorage.removeItem("xyfuss_session");
            sessionId = null;
            result.textContent = "Your session has expired. Please sign in again.";
            showLogin();
            return;
        }

        if (!response.ok) {
            result.textContent = data.error || "Dashboard could not be loaded.";
            return;
        }

        document.getElementById("metricCustomers").textContent =
            data.customers?.customers ?? "0";

        document.getElementById("metricOpportunities").textContent =
            data.opportunities?.total ?? "0";

        document.getElementById("metricProjects").textContent =
            data.projects?.total ?? "0";

        const revenue = data.revenue || {};
        const revenueParts = Object.entries(revenue).map(
            ([currency, amount]) => `${currency} ${amount}`
        );

        document.getElementById("metricRevenue").textContent =
            revenueParts.length ? revenueParts.join(" · ") : "ZAR 0";

        document.getElementById("dashboardStatus").textContent =
            "Xyfuss is online and authenticated.\n\n" +
            "Commerce: " + (
                data.commerce ? "Connected" : "Unavailable"
            ) + "\n" +
            "Customer intelligence: " + (
                data.customers?.available ? "Connected" : "Unavailable"
            ) + "\n" +
            "Opportunity intelligence: " + (
                data.opportunities?.available ? "Connected" : "Unavailable"
            ) + "\n" +
            "Project management: " + (
                data.projects ? "Connected" : "Unavailable"
            );
    } catch (error) {
        result.textContent = "Unable to load the Xyfuss dashboard.";
    }
}

async function discoverProjectProspects() {
    const queryInput = document.getElementById("promotionQuery");
    const summary = document.getElementById("promotionSummary");
    const results = document.getElementById("promotionResults");

    if (!sessionId) {
        summary.textContent = "Please sign in again to use project promotion.";
        showLogin();
        return;
    }

    const query = queryInput.value.trim();
    if (!query) {
        summary.textContent = "Enter a search description first.";
        return;
    }
    if (query.length > 300) {
        summary.textContent = "Keep the search description under 300 characters.";
        return;
    }

    summary.textContent = "Searching public pages and assessing relevance...";
    results.replaceChildren();

    try {
        const response = await fetch("/api/project-promotion/discover", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Xyfuss-Session": sessionId
            },
            body: JSON.stringify({query})
        });
        const data = await response.json();

        if (response.status === 401) {
            sessionStorage.removeItem("xyfuss_session");
            sessionId = null;
            summary.textContent = "Your session expired. Please sign in again.";
            showLogin();
            return;
        }
        if (!response.ok) {
            summary.textContent = data.error ||
                "Prospect discovery is unavailable. Check the SearXNG configuration.";
            return;
        }

        summary.textContent =
            "Search " + data.status + " · " +
            data.candidate_count + " candidates · " +
            data.review_count + " for review · " +
            data.draft_count + " draft(s).\n" +
            "No messages sent. No posts published. No work or lead records changed.";

        for (const item of (data.assessments || [])) {
            const candidate = item.candidate || {};
            const assessment = item.assessment || {};
            const outreach = item.outreach || {};
            const card = document.createElement("article");
            card.className = "metric";
            card.style.marginTop = "12px";

            const heading = document.createElement("h4");
            heading.textContent = candidate.title || "Untitled public page";
            card.appendChild(heading);

            const score = document.createElement("p");
            score.className = "small";
            score.textContent =
                "Match: " + (assessment.score ?? 0) + "/100 · " +
                (assessment.status || "unassessed") +
                " · Source: " + (candidate.source || "unknown");
            card.appendChild(score);

            const description = document.createElement("p");
            description.textContent = candidate.description || "No description supplied by the search source.";
            card.appendChild(description);

            const candidateUrl = assessment.candidate_url || candidate.url || "";
            try {
                const parsed = new URL(candidateUrl);
                if (parsed.protocol === "http:" || parsed.protocol === "https:") {
                    const link = document.createElement("a");
                    link.href = parsed.href;
                    link.target = "_blank";
                    link.rel = "noopener noreferrer";
                    link.textContent = "Open public source";
                    card.appendChild(link);
                }
            } catch (error) {
                // Invalid links are not rendered as clickable elements.
            }

            if (outreach.status === "draft" && outreach.draft) {
                const draftTitle = document.createElement("h5");
                draftTitle.textContent = "Outreach draft — review before use";
                card.appendChild(draftTitle);

                const draft = document.createElement("pre");
                draft.textContent = outreach.draft;
                draft.style.whiteSpace = "pre-wrap";
                draft.style.overflowWrap = "anywhere";
                card.appendChild(draft);
            }

            results.appendChild(card);
        }

        if (!(data.assessments || []).length) {
            const empty = document.createElement("p");
            empty.textContent = "No candidates were returned. Try a more specific query or check the search provider.";
            results.appendChild(empty);
        }
    } catch (error) {
        summary.textContent = "Unable to connect to Xyfuss project promotion.";
    }
}

let activeChangeProposal = null;

async function understandRepository() {
    const repository = document.getElementById("repositoryName").value.trim();
    const branch = document.getElementById("repositoryBranch").value.trim();
    const result = document.getElementById("repositoryUnderstandingResult");
    if (!sessionId) {
        result.textContent = "Owner sign-in is required for repository inspection.";
        showLogin();
        return;
    }
    if (!repository || repository.split("/").length !== 2) {
        result.textContent = "Enter a repository in owner/name format.";
        return;
    }
    result.textContent = "Central Intelligence is inspecting a bounded, read-only repository snapshot...";
    try {
        const response = await fetch("/api/owner/repository/understand", {
            method: "POST",
            headers: {"Content-Type": "application/json", "X-Xyfuss-Session": sessionId},
            body: JSON.stringify({repository, branch})
        });
        const data = await response.json();
        if (response.status === 401) {
            sessionStorage.removeItem("xyfuss_session");
            sessionId = null;
            result.textContent = "Your owner session expired. Please sign in again.";
            showLogin();
            return;
        }
        if (!response.ok) {
            result.textContent = data.error || "Repository inspection failed.";
            return;
        }
        document.getElementById("proposalBaseCommit").value = data.local_repository_commit || "";
        const coverage = data.coverage || {};
        result.textContent =
            "Read-only analysis completed\n" +
            "Repository: " + data.repository + "\n" +
            "Branch: " + data.branch + "\n" +
            "Commit: " + data.commit_sha + "\n" +
            "Files inspected: " + (coverage.downloaded_files ?? 0) + "\n" +
            "Bytes inspected: " + (coverage.downloaded_bytes ?? 0) + "\n" +
            "Architecture groups: " + JSON.stringify(data.architecture || {}) + "\n" +
            "Entry points: " + ((data.entry_points || []).length) + "\n" +
            "Investigation priorities: " + ((data.investigation_priorities || []).length) + "\n" +
            "Skipped files: " + ((coverage.skipped_files || []).length) + "\n" +
            "Read failures: " + ((coverage.read_failures || []).length) + "\n" +
            "Code executed: " + Boolean(data.code_executed) + "\n" +
            "Read only: " + Boolean(data.read_only) + "\n\n" +
            (data.notice || "");
    } catch (_) {
        result.textContent = "Unable to connect to repository analysis.";
    }
}

async function ownerProposalRequest(action, payload) {
    if (!sessionId) {
        showLogin();
        throw new Error("Owner sign-in is required.");
    }
    const response = await fetch("/api/owner/change-proposals/" + action, {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-Xyfuss-Session": sessionId},
        body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (response.status === 401) {
        sessionStorage.removeItem("xyfuss_session");
        sessionId = null;
        showLogin();
        throw new Error("Owner session expired. Please sign in again.");
    }
    if (!response.ok) throw new Error(data.error || "Proposal operation failed.");
    return data.proposal;
}

function renderChangeProposal(proposal, message) {
    const result = document.getElementById("changeProposalResult");
    result.replaceChildren();
    const status = document.createElement("p");
    status.textContent = message + "\nStatus: " + proposal.status +
        "\nProposal ID: " + proposal.proposal_id +
        "\nProposal SHA-256: " + proposal.proposal_hash +
        "\nBase commit: " + proposal.base_commit;
    result.appendChild(status);
    for (const change of (proposal.changes || [])) {
        const heading = document.createElement("h4");
        heading.textContent = change.path;
        const diff = document.createElement("pre");
        diff.textContent = change.diff || "No textual difference.";
        diff.style.whiteSpace = "pre-wrap";
        diff.style.overflowWrap = "anywhere";
        result.append(heading, diff);
    }
    document.getElementById("approveProposalButton").disabled = proposal.status !== "prepared";
    document.getElementById("applyProposalButton").disabled = proposal.status !== "approved";
}

async function prepareChangeProposal() {
    const result = document.getElementById("changeProposalResult");
    const base_commit = document.getElementById("proposalBaseCommit").value.trim();
    const reason = document.getElementById("proposalReason").value.trim();
    const path = document.getElementById("proposalFilePath").value.trim();
    const new_content = document.getElementById("proposalNewContent").value;
    if (!base_commit || !reason || !path || !new_content) {
        result.textContent = "Enter the base commit, reason, file path and complete proposed file content.";
        return;
    }
    result.textContent = "Preparing a diff. Source files will not be changed...";
    try {
        activeChangeProposal = await ownerProposalRequest("prepare", {
            base_commit, reason, changes: [{path, new_content}],
            evidence: ["Owner supplied a proposed change for review."],
            risks: ["Review compatibility and regression risk before approval."],
            tests: ["Run relevant unit and integration tests after the build is complete."],
            rollback: "Restore the private pre-change backup created before local application."
        });
        renderChangeProposal(activeChangeProposal, "Proposal prepared only. No source file was changed.");
    } catch (error) {
        result.textContent = error.message;
    }
}

async function approveChangeProposal() {
    const result = document.getElementById("changeProposalResult");
    if (!activeChangeProposal) {
        result.textContent = "Prepare a proposal before approving.";
        return;
    }
    result.textContent = "Recording your approval for this exact proposal hash...";
    try {
        activeChangeProposal = await ownerProposalRequest("approve", {
            proposal_id: activeChangeProposal.proposal_id,
            proposal_hash: activeChangeProposal.proposal_hash
        });
        renderChangeProposal(activeChangeProposal, "Exact proposal approved by the authenticated owner. Files are still unchanged.");
    } catch (error) {
        result.textContent = error.message;
    }
}

async function applyChangeProposal() {
    const result = document.getElementById("changeProposalResult");
    if (!activeChangeProposal || activeChangeProposal.status !== "approved") {
        result.textContent = "Only an explicitly approved proposal can be applied.";
        return;
    }
    if (!window.confirm("Apply this approved change to the local repository now? This does not commit or push to GitHub.")) return;
    result.textContent = "Revalidating the checked-out commit and file hashes before local application...";
    try {
        activeChangeProposal = await ownerProposalRequest("apply", {
            proposal_id: activeChangeProposal.proposal_id,
            proposal_hash: activeChangeProposal.proposal_hash
        });
        renderChangeProposal(activeChangeProposal, "Change applied locally. It has not been committed or pushed.");
    } catch (error) {
        result.textContent = error.message;
    }
}

function setDashboardView(view) {
    const views = {
        overview: document.getElementById("overviewView"),
        funding: document.getElementById("fundingView"),
        challenges: document.getElementById("challengesView"),
        development: document.getElementById("developmentView"),
        operations: document.getElementById("operationsView"),
        improvement: document.getElementById("improvementView")
    };
    for (const [name, element] of Object.entries(views)) {
        if (element) element.style.display = name === view ? "block" : "none";
    }
    document.querySelectorAll(".dashboard-nav [data-view]").forEach(button => {
        if (button.dataset.view === view) {
            button.setAttribute("aria-current", "page");
        } else {
            button.removeAttribute("aria-current");
        }
    });
    if (view === "funding") loadFunding();
    if (view === "challenges") loadChallenges();
    if (view === "operations") {
        refreshOperations();
        startOperationsPolling();
    } else {
        stopOperationsPolling();
    }
}

function loadFunding() {
    const status = document.getElementById("fundingStatus");
    status.textContent = "Three funding pathways are tracked: the existing TIA application, TIA–TuksNovation and DELTAS Africa. Eligibility and application progress must be verified individually; no award or approval is assumed.";
}

async function loadChallenges() {
    const status = document.getElementById("challengeStatus");
    const results = document.getElementById("challengeResults");
    if (!sessionId) {
        status.textContent = "Sign in to inspect private challenge records.";
        showLogin();
        return;
    }
    status.textContent = "Reading registered challenge records…";
    results.replaceChildren();
    try {
        const response = await fetch("/api/challenges", {
            headers: {"X-Xyfuss-Session": sessionId}
        });
        const data = await response.json();
        if (response.status === 401) {
            sessionStorage.removeItem("xyfuss_session");
            sessionId = null;
            showLogin();
            return;
        }
        if (!response.ok) {
            status.textContent = data.error || "Challenge records are unavailable.";
            return;
        }
        const challenges = Array.isArray(data.challenges) ? data.challenges : [];
        document.getElementById("challengeTotal").textContent = challenges.length;
        status.textContent = challenges.length
            ? "Registered challenge records loaded. The three project briefs above remain separate; review evidence before changing any status."
            : "No challenge records are registered yet. The three project workspaces and future challenge slot are ready.";
        for (const challenge of challenges) {
            const card = document.createElement("article");
            card.className = "operation-item";
            const heading = document.createElement("strong");
            heading.textContent = challenge.title || challenge.name || challenge.challenge_id || "Untitled challenge";
            card.appendChild(heading);
            const detail = document.createElement("p");
            detail.className = "small";
            detail.textContent = [
                challenge.status ? "Status: " + challenge.status : "",
                challenge.deadline ? "Deadline: " + challenge.deadline : "",
                challenge.organiser ? "Organiser: " + challenge.organiser : ""
            ].filter(Boolean).join(" · ") || "No additional challenge metadata supplied.";
            card.appendChild(detail);
            if (challenge.source_url) {
                try {
                    const url = new URL(challenge.source_url);
                    if (url.protocol === "https:" || url.protocol === "http:") {
                        const link = document.createElement("a");
                        link.href = url.href;
                        link.target = "_blank";
                        link.rel = "noopener noreferrer";
                        link.textContent = "Open official challenge source";
                        card.appendChild(link);
                    }
                } catch (_) {}
            }
            const readinessButton = document.createElement("button");
            readinessButton.className = "secondary";
            readinessButton.textContent = "Inspect ODI evidence readiness";
            readinessButton.addEventListener("click", () => loadOdiReadiness(
                challenge.challenge_id, card
            ));
            card.appendChild(readinessButton);
            results.appendChild(card);
        }
    } catch (error) {
        status.textContent = "Unable to load registered challenge records.";
    }
}

async function loadOdiReadiness(challengeId, container) {
    const panel = document.createElement("div");
    panel.className = "operation-item";
    panel.textContent = "Checking ODI evidence gates…";
    container.appendChild(panel);
    try {
        const response = await fetch(
            "/api/odi/challenges/" + encodeURIComponent(challengeId) + "/readiness",
            {headers: {"X-Xyfuss-Session": sessionId}}
        );
        const report = await response.json();
        if (response.status === 401) {
            sessionStorage.removeItem("xyfuss_session");
            sessionId = null;
            showLogin();
            return;
        }
        if (!response.ok) {
            panel.textContent = report.error || "ODI readiness report unavailable.";
            return;
        }
        const heading = document.createElement("strong");
        heading.textContent = "ODI status: " + report.status.replaceAll("_", " ");
        panel.replaceChildren(heading);
        const counts = document.createElement("p");
        counts.className = "small";
        counts.textContent = Object.entries(report.counts || {})
            .map(([name, value]) => name.replaceAll("_", " ") + ": " + value)
            .join(" · ");
        panel.appendChild(counts);
        const blockers = document.createElement("ul");
        for (const blocker of (report.blockers || [])) {
            const item = document.createElement("li");
            item.textContent = blocker;
            blockers.appendChild(item);
        }
        if ((report.blockers || []).length) {
            panel.appendChild(blockers);
        } else {
            const ready = document.createElement("p");
            ready.textContent = "Minimum evidence gates passed. Owner review and approval are still required.";
            panel.appendChild(ready);
        }
        const limitation = document.createElement("p");
        limitation.className = "small";
        limitation.textContent = (report.limitations || []).join(" ");
        panel.appendChild(limitation);
    } catch (error) {
        panel.textContent = "Unable to connect to the ODI readiness service.";
    }
}

let operationsTimer = null;

function startOperationsPolling() {
    if (operationsTimer !== null) return;
    operationsTimer = window.setInterval(refreshOperations, 3000);
}

function stopOperationsPolling() {
    if (operationsTimer !== null) {
        window.clearInterval(operationsTimer);
        operationsTimer = null;
    }
}

function operationLabel(event) {
    const labels = {
        "collaboration.started": "Specialist collaboration started",
        "agent.collaboration.message_sent": "Task handed to specialist",
        "agent.collaboration.response_received": "Specialist returned a report",
        "agent.collaboration.unavailable": "Specialist handler unavailable",
        "agent.collaboration.failed": "Specialist handoff failed",
        "collaboration.evidence_reviewed": "Evidence review recorded",
        "conversation.received": "New request received",
        "conversation.responded": "Response prepared"
    };
    return labels[event] || String(event || "Kernel event").replaceAll(".", " ");
}

async function refreshOperations() {
    const status = document.getElementById("operationStatus");
    const list = document.getElementById("operationEvents");
    if (!status || !list) return;
    if (!sessionId) {
        status.textContent = "Sign in to view authenticated kernel activity.";
        return;
    }
    try {
        const response = await fetch("/api/operations/activity", {
            headers: {"X-Xyfuss-Session": sessionId}
        });
        const data = await response.json();
        if (response.status === 401) {
            sessionStorage.removeItem("xyfuss_session");
            sessionId = null;
            showLogin();
            return;
        }
        if (!response.ok) {
            status.textContent = data.error || "The kernel activity stream is unavailable.";
            return;
        }
        const events = Array.isArray(data.events) ? data.events.slice().reverse() : [];
        document.getElementById("operationEventTotal").textContent = events.length;
        document.getElementById("operationStreamStatus").textContent = "Connected";
        status.textContent = events.length
            ? "Showing recent events emitted by the running kernel. Refreshes every 3 seconds while this screen is open."
            : "Connected. Waiting for the kernel to emit an activity event.";
        list.replaceChildren();
        for (const event of events) {
            const card = document.createElement("article");
            card.className = "operation-item";
            const heading = document.createElement("strong");
            heading.textContent = operationLabel(event.event);
            card.appendChild(heading);
            const detail = document.createElement("p");
            detail.className = "small";
            const parts = [];
            if (event.agent_id) parts.push("Agent: " + event.agent_id);
            if (event.step !== null && event.step !== undefined) parts.push("Step: " + event.step);
            if (event.status) parts.push("Status: " + event.status);
            if (event.task_id) parts.push("Task: " + event.task_id);
            parts.push(event.timestamp || "Time unavailable");
            detail.textContent = parts.join(" · ");
            card.appendChild(detail);
            list.appendChild(card);
        }
    } catch (error) {
        document.getElementById("operationStreamStatus").textContent = "Reconnecting";
        status.textContent = "Unable to read kernel activity. The screen will retry automatically.";
    }
}

async function logout() {
    try {
        if (sessionId) {
            await fetch("/auth/logout", {
                method: "POST",
                headers: {
                    "X-Xyfuss-Session": sessionId
                }
            });
        }
    } finally {
        sessionStorage.removeItem("xyfuss_session");
        sessionId = null;
        showAssistant();
    }
}

if (sessionId) {
    loadDashboard();
}
