let sessionId = null;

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

async function sendCustomerRequest() {
    const input = document.getElementById("customerRequest");
    const result = document.getElementById("assistantResult");

    if (!input.value.trim()) {
        result.textContent = "Please tell Xyfuss what you need help with.";
        return;
    }

    result.textContent = "Xyfuss is processing your request...";

    try {
        const response = await fetch("/customer/assist", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({request: input.value.trim()})
        });

        const data = await response.json();

        if (!response.ok) {
            result.textContent = data.error || "Xyfuss could not process the request.";
            return;
        }

        if (data.result && Array.isArray(data.result)) {
            result.textContent =
                data.message + "\\n\\nQualified opportunities: " +
                data.result.length;
        } else {
            result.textContent = data.message || "Request received by Xyfuss.";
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
