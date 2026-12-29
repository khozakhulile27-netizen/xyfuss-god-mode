from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
import re
from html import escape
import sys
import time
from datetime import datetime, timezone
from collections import defaultdict, deque
from threading import Lock
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
import mimetypes

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.public_showcase import resolve_showcase_asset
from core.kernel import XyfussKernel

# One persistent Kernel for the lifetime of the web server.
# This preserves authentication sessions and keeps all existing services connected.
WEB_KERNEL = XyfussKernel()


HOST = os.environ.get("XYFUSS_HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", 8080))

# Bounded, process-local activity stream for the authenticated Operations screen.
_OPERATION_ACTIVITY = deque(maxlen=250)


def _record_operation_event(event_name, data=None):
    safe = data if isinstance(data, dict) else {}
    _OPERATION_ACTIVITY.append({
        "event": str(event_name)[:120],
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "task_id": str(safe.get("task_id", ""))[:100],
        "agent_id": str(safe.get("agent_id", safe.get("recipient", "")))[:80],
        "status": str(safe.get("status", ""))[:40],
        "step": safe.get("step") if isinstance(safe.get("step"), int) else None,
    })


WEB_KERNEL.event_bus.subscribe_all(_record_operation_event)

# Maximum time a client may keep an HTTP connection waiting for data.
# This prevents slow/incomplete requests from occupying server threads indefinitely.
REQUEST_TIMEOUT_SECONDS = 30

# Maximum accepted HTTP request body size.
# This protects the online server from unbounded request bodies.
MAX_REQUEST_BODY_BYTES = 5 * 1024 * 1024

# In-memory per-client rate limits for the current server process.
RATE_LIMIT_WINDOW_SECONDS = 60
LOGIN_RATE_LIMIT = 5
API_RATE_LIMIT = 60
ASSISTANT_RATE_LIMIT = 8

_RATE_LIMIT_EVENTS = defaultdict(deque)
_RATE_LIMIT_LOCK = Lock()


class XyfussOnlineHandler(BaseHTTPRequestHandler):

    def setup(self):
        super().setup()
        self.connection.settimeout(REQUEST_TIMEOUT_SECONDS)

    def send_json(self, data, status=200, extra_headers=None):
        body = json.dumps(data, indent=2).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))

        supplied_headers = {
            str(name).lower() for name in (extra_headers or {})
        }
        if "cache-control" not in supplied_headers:
            self.send_header("Cache-Control", "no-store")
        if "pragma" not in supplied_headers:
            self.send_header("Pragma", "no-cache")

        if extra_headers:
            for name, value in extra_headers.items():
                self.send_header(name, value)

        self.end_headers()

        self.wfile.write(body)

    def _check_rate_limit(self, limit):
        """Apply a thread-safe per-client request limit."""
        client_ip = self.client_address[0]
        now = time.monotonic()
        cutoff = now - RATE_LIMIT_WINDOW_SECONDS

        with _RATE_LIMIT_LOCK:
            events = _RATE_LIMIT_EVENTS[client_ip]

            while events and events[0] <= cutoff:
                events.popleft()

            if len(events) >= limit:
                retry_after = max(
                    1,
                    int(events[0] + RATE_LIMIT_WINDOW_SECONDS - now),
                )
                return False, retry_after

            events.append(now)
            return True, None

    def _handle_auth_login(self):
        """Authenticate the operator and return the active in-memory session ID."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({
                "error": "Invalid Content-Length"
            }, 400)
            return

        if length <= 0:
            self.send_json({
                "error": "Request body is required"
            }, 400)
            return

        if length > MAX_REQUEST_BODY_BYTES:
            self.send_json({
                "error": "Request body is too large",
                "max_bytes": MAX_REQUEST_BODY_BYTES,
            }, 413)
            return

        try:
            raw_body = self.rfile.read(length)
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({
                "error": "Request body must contain valid JSON"
            }, 400)
            return

        if not isinstance(payload, dict):
            self.send_json({
                "error": "Request body must be a JSON object"
            }, 400)
            return

        username = payload.get("username")
        password = payload.get("password")

        if not isinstance(username, str) or not username.strip():
            self.send_json({
                "error": "username is required"
            }, 400)
            return

        if not isinstance(password, str) or not password:
            self.send_json({
                "error": "password is required"
            }, 400)
            return

        authentication = WEB_KERNEL.get_service("authentication")

        if authentication is None:
            self.send_json({
                "error": "Authentication service unavailable"
            }, 503)
            return

        try:
            authenticated = authentication.login(
                username.strip(),
                password,
            )
        except RuntimeError as exc:
            self.send_json({
                "error": "Authentication unavailable",
                "detail": str(exc),
            }, 503)
            return

        if not authenticated:
            self.send_json({
                "error": "Authentication failed"
            }, 401)
            return

        self.send_json({
            "status": "ok",
            "authenticated": True,
            "username": authentication.username,
            "session_id": authentication.session_id,
        })

    def _handle_auth_logout(self):
        """End the current in-memory authentication session."""
        authentication = WEB_KERNEL.get_service("authentication")

        if authentication is None:
            self.send_json({
                "error": "Authentication service unavailable"
            }, 503)
            return

        session_id = self.headers.get("X-Xyfuss-Session")
        if not authentication.authenticate_session(session_id):
            self.send_json({"error": "Authentication required"}, 401)
            return

        authentication.logout()

        self.send_json({
            "status": "ok",
            "authenticated": False,
        })

    def _authenticate_http_session(self):
        """Validate the existing Xyfuss authentication session."""
        session_id = self.headers.get("X-Xyfuss-Session")

        authentication = WEB_KERNEL.get_service("authentication")

        if authentication is None:
            self.send_json({
                "error": "Authentication service unavailable"
            }, 503)
            return False

        if not authentication.authenticate_session(session_id):
            self.send_json({
                "error": "Authentication required"
            }, 401, {"Cache-Control": "no-store"})
            return False

        # Authentication proves the operator session; authorization separately
        # decides whether that identity may enter the owner control boundary.
        policy = WEB_KERNEL.get_service("authorization_policy")
        if policy is None:
            self.send_json({
                "error": "Authorization service unavailable"
            }, 503, {"Cache-Control": "no-store"})
            return False

        principal = {
            "role": "owner",
            "principal_id": authentication.username,
            "authenticated": True,
            "owner_authenticated": True,
        }
        resource = {
            "resource_type": "owner_dashboard",
            "resource_id": "owner-control-centre",
        }
        try:
            policy.require(principal, "manage", resource)
        except PermissionError:
            self.send_json({
                "error": "Access denied"
            }, 403, {"Cache-Control": "no-store"})
            return False

        return True

    def do_GET(self):
        # Public challenge console. This route deliberately does not require
        # owner or developer authentication; protected operations remain gated
        # by their own backend endpoints.
        request_path = unquote(urlparse(self.path).path)

        # Public, read-only funding and challenge portfolio for judges.
        # This exposes only curated static project information, never owner APIs.
        showcase_root = PROJECT_ROOT / "public" / "showcase"
        if request_path == "/showcase":
            self.send_response(302)
            self.send_header("Location", "/showcase/")
            self.end_headers()
            return
        if request_path == "/showcase/":
            showcase_relative = "index.html"
        elif request_path.startswith("/showcase/"):
            showcase_relative = request_path[len("/showcase/"):]
        else:
            showcase_relative = None
        if showcase_relative is not None:
            showcase_asset = resolve_showcase_asset(showcase_root, showcase_relative)
            if showcase_asset is None:
                self.send_error(404, "Showcase asset not found")
                return
            try:
                body = showcase_asset.read_bytes()
            except OSError:
                self.send_error(404, "Showcase asset not found")
                return
            content_type, _ = mimetypes.guess_type(str(showcase_asset))
            if showcase_asset.suffix == ".js":
                content_type = "text/javascript"
            self.send_response(200)
            self.send_header(
                "Content-Type",
                (content_type or "application/octet-stream") + (
                    "; charset=utf-8" if content_type and (
                        content_type.startswith("text/") or
                        content_type in ("application/javascript", "text/javascript")
                    ) else ""
                ),
            )
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=300")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.end_headers()
            self.wfile.write(body)
            return

        # Public judge-demo alias; serves the same challenge app without
        # exposing owner-only APIs or creating a second application runtime.
        if request_path == "/public-agentic-demo":
            self.send_response(302)
            self.send_header("Location", "/public-agentic-demo/")
            self.end_headers()
            return
        if request_path == "/public-agentic-demo/":
            request_path = "/challenge-console/"
        elif request_path.startswith("/public-agentic-demo/"):
            request_path = "/challenge-console/" + request_path[len("/public-agentic-demo/"):]
        challenge_prefix = "/challenge-console/"
        challenge_root = (PROJECT_ROOT / "hackathon" / "open-agentic-web").resolve()

        if request_path == "/challenge-console":
            self.send_response(302)
            self.send_header("Location", "/challenge-console/")
            self.end_headers()
            return

        if request_path == "/challenge-console/":
            challenge_index = challenge_root / "index.html"
            try:
                body = challenge_index.read_bytes()
            except OSError:
                self.send_error(503, "Public challenge console is unavailable")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)
            return

        if request_path.startswith(challenge_prefix):
            relative_path = request_path[len(challenge_prefix):]
            candidate = (challenge_root / relative_path).resolve()
            try:
                candidate.relative_to(challenge_root)
            except ValueError:
                self.send_error(404, "Challenge asset not found")
                return
            if not candidate.is_file():
                self.send_error(404, "Challenge asset not found")
                return
            try:
                body = candidate.read_bytes()
            except OSError:
                self.send_error(404, "Challenge asset not found")
                return
            content_type, _ = mimetypes.guess_type(str(candidate))
            if candidate.suffix == ".js":
                content_type = "text/javascript"
            self.send_response(200)
            self.send_header(
                "Content-Type",
                (content_type or "application/octet-stream") + (
                    "; charset=utf-8" if content_type and (
                        content_type.startswith("text/") or
                        content_type in ("application/javascript", "text/javascript")
                    ) else ""
                ),
            )
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/favicon.ico":
            body = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="12" fill="#080d18"/>
<text x="32" y="45" text-anchor="middle" font-family="Arial, sans-serif" font-size="38" font-weight="700" fill="#ffffff">X</text>
</svg>"""
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/static/xyfuss.js":
            js_path = PROJECT_ROOT / "backend" / "static" / "xyfuss.js"
            try:
                js = js_path.read_text(encoding="utf-8")
            except OSError:
                self.send_error(404, "Static file not found")
                return

            body = js.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if urlparse(self.path).path == "/approval":
            parsed = urlparse(self.path)
            query = parse_qs(parsed.query)
            token = query.get("token", [""])[0]

            approval_service = WEB_KERNEL.get_service(
                "approval_service"
            )

            if approval_service is None:
                self.send_error(
                    503,
                    "Approval service unavailable",
                )
                return

            approval = None
            if token:
                approval = approval_service._find_by_token(token)

            if approval is None:
                self.send_error(
                    404,
                    "Approval request not found or token is invalid",
                )
                return

            approval_id = str(
                approval.get("approval_id", "")
            )
            action = str(
                approval.get("action", "")
            )
            scope = str(
                approval.get("scope", "")
            )
            reason = str(
                approval.get("reason", "")
            )
            risk = str(
                approval.get("risk", "")
            )
            opportunity_id = str(
                approval.get("opportunity_id", "")
            )
            expires_at = str(
                approval.get("expires_at", "")
            )
            status = str(
                approval.get("status", "")
            )

            html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1.0">
<title>Xyfuss Approval</title>
<style>
body {{
    margin: 0;
    padding: 30px;
    font-family: Arial, sans-serif;
    background: #080d18;
    color: #fff;
}}
.card {{
    max-width: 720px;
    margin: 40px auto;
    padding: 28px;
    background: #111a2b;
    border-radius: 14px;
}}
h1 {{
    margin-top: 0;
}}
.item {{
    margin: 14px 0;
    padding: 12px;
    background: #0b1220;
    border-radius: 8px;
}}
.label {{
    font-weight: 700;
    color: #8ff0b0;
}}
.actions {{
    display: flex;
    gap: 12px;
    margin-top: 24px;
}}
button {{
    padding: 12px 20px;
    border: 0;
    border-radius: 8px;
    font-size: 16px;
    cursor: pointer;
}}
.accept {{
    background: #36c275;
    color: #08120c;
}}
.decline {{
    background: #d9534f;
    color: #fff;
}}
.note {{
    color: #aeb8c9;
    line-height: 1.5;
}}
</style>
</head>
<body>
<div class="card">
<h1>Xyfuss Human Approval</h1>
<p class="note">
Xyfuss is requesting permission for one specific action.
Opening this page does not approve or decline the request.
</p>

<div class="item">
<span class="label">Approval ID:</span>
{escape(approval_id)}
</div>

<div class="item">
<span class="label">Opportunity:</span>
{escape(opportunity_id)}
</div>

<div class="item">
<span class="label">Action:</span>
{escape(action)}
</div>

<div class="item">
<span class="label">Scope:</span>
{escape(scope)}
</div>

<div class="item">
<span class="label">Reason:</span>
{escape(reason)}
</div>

<div class="item">
<span class="label">Risk:</span>
{escape(risk)}
</div>

<div class="item">
<span class="label">Expires:</span>
{escape(expires_at)}
</div>

<div class="item">
<span class="label">Current status:</span>
{escape(status)}
</div>

<div class="actions">
<form method="POST" action="/approval/decision">
<input type="hidden" name="token" value="{escape(token)}">
<input type="hidden" name="decision" value="accept">
<button class="accept" type="submit">Accept</button>
</form>

<form method="POST" action="/approval/decision">
<input type="hidden" name="token" value="{escape(token)}">
<input type="hidden" name="decision" value="decline">
<button class="decline" type="submit">Decline</button>
</form>
</div>
</div>
</body>
</html>"""

            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("Pragma", "no-cache")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Length",
                str(len(body)),
            )
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/":
            html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Xyfuss God Mode</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #080d18;
    color: #fff;
}
.container {
    max-width: 1100px;
    margin: auto;
    padding: 24px;
}
nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 0 30px;
}
.logo {
    font-size: 25px;
    font-weight: 800;
}
.status {
    color: #8ff0b0;
    background: #12223a;
    padding: 8px 13px;
    border-radius: 20px;
    font-size: 13px;
}
.hero {
    text-align: center;
    padding: 55px 0 35px;
}
.hero h1 {
    font-size: clamp(42px, 8vw, 76px);
    line-height: 1;
    margin: 0 0 22px;
}
.hero p {
    max-width: 720px;
    margin: auto;
    color: #aeb8c9;
    font-size: 19px;
    line-height: 1.6;
}
.panel {
    max-width: 760px;
    margin: 35px auto 0;
    background: #111a2e;
    border: 1px solid #263451;
    border-radius: 18px;
    padding: 26px;
}
textarea, input {
    width: 100%;
    padding: 14px;
    margin-top: 10px;
    border-radius: 10px;
    border: 1px solid #33415c;
    background: #0b1020;
    color: #fff;
    font-size: 16px;
}
textarea {
    min-height: 130px;
    resize: vertical;
}
button, .button {
    border: 0;
    border-radius: 10px;
    padding: 13px 20px;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
    text-decoration: none;
}
.primary {
    background: #fff;
    color: #080d18;
}
.secondary {
    background: #1b2945;
    color: #fff;
}
.buttons {
    display: flex;
    gap: 12px;
    justify-content: center;
    flex-wrap: wrap;
    margin-top: 20px;
}
.cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 18px;
    margin-top: 45px;
}
.card {
    background: #111a2e;
    border: 1px solid #24304a;
    border-radius: 16px;
    padding: 22px;
}
.card h2 {
    margin-top: 0;
    font-size: 19px;
}
.card p {
    color: #aeb8c9;
    line-height: 1.5;
}
.result {
    margin-top: 18px;
    color: #b9c2d0;
    line-height: 1.5;
    white-space: pre-wrap;
}
.login {
    display: none;
}
.dashboard {
    display: none;
}

.dashboard-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 14px;
    margin-top: 22px;
}

.metric {
    background: #0b1020;
    border: 1px solid #263451;
    border-radius: 14px;
    padding: 18px;
}

.metric span {
    display: block;
    color: #7f8ca3;
    font-size: 13px;
    margin-bottom: 8px;
}

.metric strong {
    display: block;
    font-size: 25px;
}

.dashboard-section {
    margin-top: 22px;
    background: #0b1020;
    border: 1px solid #263451;
    border-radius: 14px;
    padding: 18px;
}

.dashboard-nav {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin: 20px 0;
}
.dashboard-nav button[aria-current="page"] {
    outline: 2px solid #8ff0b0;
    background: #183b35;
}
.operation-list {
    display: grid;
    gap: 10px;
    margin-top: 14px;
}
.operation-item {
    border: 1px solid #263451;
    background: #111a2e;
    border-radius: 10px;
    padding: 12px;
}
.operation-item strong { display: block; margin-bottom: 5px; }
.brand-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    margin-right: 9px;
    border: 1px solid #8ff0b0;
    border-radius: 10px;
    color: #8ff0b0;
    font-weight: 900;
}
.dashboard-section h3 {
    margin-top: 0;
    margin-bottom: 8px;
}
.small {
    color: #7f8ca3;
    font-size: 13px;
}
footer {
    text-align: center;
    padding: 55px 0 20px;
    color: #69758a;
    font-size: 13px;
}
</style>
</head>
<body>
<div class="container">

<nav>
    <div class="logo"><span class="brand-mark" aria-hidden="true">X</span>XYFUSS <span class="small">GOD MODE</span></div>
    <div class="status">● Online</div>
</nav>

<section class="hero">
    <h1>One central intelligence. Two operating modes.</h1>
    <p>
        Public Client Assistance helps people explore services and ask for support.
        Private Owner Development lets the owner inspect, improve and manage XYFUSS
        through authenticated, evidence-led controls.
    </p>

    <div class="buttons">
        <button class="primary" onclick="showAssistant()">Get Started</button>
        <a class="button secondary" href="/challenge-console/">Challenge XYFUSS</a>
        <button class="secondary" onclick="showLogin()">Owner Development Login</button>
    </div>
</section>

<section id="assistant" class="panel">
    <h2>Client Assistance · Public Mode</h2>
    <p class="small">
        Ask for help without an owner password. Public requests cannot access private owner controls.
    </p>

    <div class="search-panel">
        <input id="clientDiscoveryQuery" type="search" maxlength="240"
            aria-label="Search public Xyfuss services"
            placeholder="What are you looking for? e.g. data analysis, coding, business support">
        <select id="clientDiscoveryCategory" aria-label="Filter by service category">
            <option value="">All categories</option>
        </select>
        <button class="primary" type="button" onclick="discoverClientServices()">Search Xyfuss</button>
    </div>
    <div id="clientDiscoveryResults" class="result" aria-live="polite"></div>
    <p class="small">Or send a direct help request:</p>

    <select id="requestType" onchange="toggleCustomerDetails()">
        <option value="conversation">Talk with XYFUSS</option>
        <option value="opportunity">Find legitimate opportunities</option>
        <option value="customer_work">Request Xyfuss work</option>
    </select>

    <textarea id="customerRequest"
        placeholder="Example: I need help finding business opportunities."></textarea>

    <div id="customerDetails" style="display:none;">
        <input id="customerName"
            type="text"
            placeholder="Your name">

        <input id="customerEmail"
            type="email"
            placeholder="Email address">

        <input id="customerPhone"
            type="tel"
            placeholder="Phone number">

        <input id="customerCompany"
            type="text"
            placeholder="Company (optional)">

        <label class="small" style="display:block; margin-top:12px;">
            <input id="authorizeEmailDelivery"
                type="checkbox">
            I authorise Xyfuss to email completed work to the email address above.
            This does not authorise Xyfuss to accept paid work or make payments for me.
        </label>
    </div>

    <div class="buttons" style="justify-content:flex-start;">
        <button class="primary" onclick="sendCustomerRequest()">Ask Xyfuss</button>
    </div>

    <div id="assistantResult" class="result"></div>
</section>

<section id="login" class="panel login">
    <h2>Owner Development · Private Control</h2>
    <p class="small">
        Sign in to inspect repositories, prepare and approve code changes, and manage protected XYFUSS operations.
    </p>

    <input id="username" type="text" placeholder="Username" autocomplete="username">
    <input id="password" type="password" placeholder="Password" autocomplete="current-password">

    <div class="buttons" style="justify-content:flex-start;">
        <button class="primary" onclick="login()">Sign In</button>
        <button class="secondary" onclick="hideLogin()">Back</button>
    </div>

    <div id="loginResult" class="result"></div>
</section>

<section id="dashboard" class="panel dashboard">
    <h2><span class="brand-mark" aria-hidden="true">X</span> XYFUSS Owner Dashboard</h2>
    <p class="small">Private Owner Development Mode. Repository changes, funding records, challenges and system controls remain behind your authenticated session.</p>

    <div class="dashboard-nav" aria-label="Dashboard screens">
        <button class="secondary" aria-current="page" data-view="overview" onclick="setDashboardView('overview')">Overview</button>
        <button class="secondary" data-view="funding" onclick="setDashboardView('funding')">Funding</button>
        <button class="secondary" data-view="challenges" onclick="setDashboardView('challenges')">Challenges</button>
        <button class="secondary" data-view="development" onclick="setDashboardView('development')">Repository &amp; Changes</button>
        <button class="secondary" data-view="operations" onclick="setDashboardView('operations')">Live Operations</button>
        <button class="secondary" data-view="improvement" onclick="setDashboardView('improvement')">Intelligence Improvement</button>
    </div>

    <section id="developmentView" class="dashboard-section" style="display:none;">
        <h3>Repository Understanding &amp; Owner-Controlled Changes</h3>
        <p class="small">Central Intelligence can inspect a selected repository in bounded read-only mode. Code-change proposals target this local XYFUSS checkout only. Changes are prepared as reviewable diffs, then separately approved by you. Applying a proposal changes local files only; it does not commit, push, deploy or submit anything.</p>
        <div class="operation-item">
            <strong>1. Inspect a repository</strong>
            <p class="small">Review architecture, dependencies, entry points, scan coverage and investigation priorities. No code is executed.</p>
            <input id="repositoryName" type="text" maxlength="200" value="khozakhulile27-netizen/xyfuss-god-mode" placeholder="owner/repository">
            <input id="repositoryBranch" type="text" maxlength="255" value="main" placeholder="Branch or commit">
            <div class="buttons" style="justify-content:flex-start;">
                <button class="primary" onclick="understandRepository()">Inspect Repository</button>
            </div>
            <div id="repositoryUnderstandingResult" class="result" aria-live="polite">No repository inspection has been run.</div>
        </div>
        <div class="operation-item">
            <strong>2. Prepare and review a code-change proposal</strong>
            <p class="small">Preparation never changes source files. The exact proposal hash, old/new file hashes, diff and base commit are checked again before approval and local application.</p>
            <input id="proposalBaseCommit" type="text" maxlength="80" placeholder="Base commit SHA — fill this from repository inspection">
            <input id="proposalReason" type="text" maxlength="2000" placeholder="Why is this change needed?">
            <input id="proposalFilePath" type="text" maxlength="240" placeholder="Repository file path, e.g. core/example.py">
            <textarea id="proposalNewContent" rows="8" placeholder="Complete proposed replacement file content"></textarea>
            <div class="buttons" style="justify-content:flex-start;">
                <button class="primary" onclick="prepareChangeProposal()">Prepare Diff</button>
                <button class="secondary" onclick="approveChangeProposal()" id="approveProposalButton" disabled>Approve Exact Proposal</button>
                <button class="secondary" onclick="applyChangeProposal()" id="applyProposalButton" disabled>Apply Approved Change Locally</button>
            </div>
            <div id="changeProposalResult" class="result" aria-live="polite">No change proposal has been prepared.</div>
        </div>
    </section>

    <section id="fundingView" class="dashboard-section" style="display:none;">
        <h3>Funding</h3>
        <p class="small">Your private funding workspace. Track applications, requirements, deadlines, evidence and next actions. No application is submitted automatically.</p>
        <p class="small">For judges and external reviewers, share the public read-only showcase. Your private application records remain protected.</p>
        <div class="dashboard-grid">
            <div class="metric"><span>Funding pathways tracked</span><strong id="fundingOpportunityTotal">3</strong></div>
            <div class="metric"><span>Funding records</span><strong>Owner-controlled</strong></div>
            <div class="metric"><span>Build policy</span><strong>Evidence first</strong></div>
        </div>
        <div class="buttons" style="justify-content:flex-start;">
            <button class="primary" onclick="loadFunding()">Refresh funding</button>
            <a class="button secondary" href="https://funding.tia.org.za/gateway" target="_blank" rel="noopener noreferrer">Open TIA Funding Portal</a>
            <a class="button secondary" href="https://crm.tia.org.za/clientportal/" target="_blank" rel="noopener noreferrer">Open TIA CRM</a>
            <a class="button secondary" href="/showcase/#funding" target="_blank" rel="noopener noreferrer">Public funding showcase for judges ↗</a>
        </div>
        <div class="operation-list" aria-label="Funding records">
            <article class="operation-item">
                <strong>Technology Innovation Agency (TIA) — Existing XYFUSS Statement of Interest</strong>
                <p class="small">Continue the existing application. The owner-provided TIA notification confirms that the XYFUSS SOI progressed to the assessment stage and formal feedback is awaited; this does not mean approval or an award. Do not create a duplicate application unless TIA instructs you to do so.</p>
                <p class="small"><strong>Owner evidence to maintain:</strong> official portal status, TIA correspondence, applicant/entity eligibility, proof of concept, technical and commercial validation, IP position, costed milestones, financial projections and risk mitigations.</p>
                <p class="small"><strong>Next action:</strong> check the official portal and request confirmation of the current screening/assessment stage, outstanding information and next expected update. Keep application numbers and private documents inside the authenticated owner workspace and official TIA portal.</p>
                <a href="https://funding.tia.org.za/gateway" target="_blank" rel="noopener noreferrer">TIA Funding Portal</a>
            </article>
            <article class="operation-item">
                <strong>TIA–TuksNovation Pre-Seed and Seed Fund 2026/27</strong>
                <p class="small">Potential prototype-development and commercialisation route. Eligibility is not yet confirmed: verify whether the current applicant/company qualifies under TuksNovation's university, alumni, partner-network or referral requirements before preparing an application.</p>
                <p class="small"><strong>Deadline:</strong> 10 January 2027. <strong>Prepare:</strong> proof of concept, customer/problem validation, route to market, IP position, costed 12–18 month milestones, budget and commercial sustainability.</p>
                <a href="https://tuksnovation.co.za/tia-tn-challenge-2027/" target="_blank" rel="noopener noreferrer">Official TIA–TuksNovation call</a>
            </article>
            <article class="operation-item">
                <strong>DELTAS Africa Platform — Track D</strong>
                <p class="small">Potential research partnership route, not a solo software-company grant. It requires an eligible African research-institution lead, senior principal investigator, 2–4 partner institutions in different African countries and a public/policy stakeholder. No lead partner is currently confirmed.</p>
                <p class="small"><strong>EOI deadline:</strong> 19 February 2027, 13:00 South Africa time. <strong>Next action:</strong> identify and verify a suitable research-institution lead and partner consortium before considering an EOI.</p>
                <a href="https://www.aasciences.africa/" target="_blank" rel="noopener noreferrer">African Academy of Sciences</a>
            </article>
            <article class="operation-item">
                <strong>Future funding opportunities</strong>
                <p class="small">Reserved space. New opportunities can be added here after XYFUSS checks the official call, eligibility, deadline, required documents and evidence. Unverified calls must remain marked for review.</p>
            </article>
        </div>
        <div id="fundingStatus" class="result" aria-live="polite">Funding records are ready for owner review.</div>
    </section>

    <section id="challengesView" class="dashboard-section" style="display:none;">
        <h3>Challenges</h3>
        <p class="small">Three separate challenge workspaces. Each must meet its own organiser's rules, technical requirements and submission evidence. Your owner dashboard remains private.</p>
        <p class="small">Share the public showcase with judges; it contains curated project information and links, not owner credentials or private challenge records.</p>
        <div class="dashboard-grid">
            <div class="metric"><span>Registered challenges</span><strong id="challengeTotal">—</strong></div>
            <div class="metric"><span>Submission policy</span><strong>Owner approval</strong></div>
            <div class="metric"><span>Future capacity</span><strong>Open-ended</strong></div>
        </div>
        <div class="buttons" style="justify-content:flex-start;">
            <button class="primary" onclick="loadChallenges()">Refresh challenges</button>
            <a class="button secondary" href="/challenge-console/">Open Open Agentic Web demo</a>
            <a class="button secondary" href="/showcase/#challenges" target="_blank" rel="noopener noreferrer">Public challenge showcase for judges ↗</a>
        </div>
        <div class="operation-list" aria-label="Your three challenge projects">
            <article class="operation-item">
                <strong>1. Cognizant — Open Agentic Web Challenge</strong>
                <p class="small">Build and publish a conforming open-agentic website: public network JSON, browser runtime, working user/agent interface, HTTPS availability and judge-ready access. Complete the official live conformance and partner checks before submission.</p>
                <p class="small"><strong>Submission:</strong> public site URL, English project description, public YouTube demo under two minutes with you personally explaining it, and website screenshots. Deadline: 11 January 2027, 18:00 South Africa time.</p>
                <a href="https://cognizant-agenticweb.devpost.com/" target="_blank" rel="noopener noreferrer">Official Devpost challenge</a> ·
                <a href="https://cognizant-agenticweb.devpost.com/rules" target="_blank" rel="noopener noreferrer">Official rules</a> ·
                <a href="https://github.com/cognizant-ai-labs/agentic-web" target="_blank" rel="noopener noreferrer">Technical specification</a>
            </article>
            <article class="operation-item">
                <strong>2. Kaggle — PetFinder.my: AI Fur Good</strong>
                <p class="small">Build a working digital fundraising product for shelters and rescuers with a meaningful, reproducible data-science/ML component. The public Kaggle notebook must run end to end, show validation and error analysis, and explain the data provenance. Do not scrape the live PetFinder site or app; do not build physical merchandise or logistics.</p>
                <p class="small"><strong>Submission:</strong> Kaggle write-up up to 1,500 words, public notebook, live project link and public GitHub repository where applicable, cover image/screenshots, YouTube walkthrough up to three minutes, and transparent hosting/inference cost per 1,000 users versus expected funds raised. Final deadline: 28 February 2027; entry acceptance deadline: 21 February 2027.</p>
                <a href="https://www.kaggle.com/competitions/petfinder-ai-fur-good" target="_blank" rel="noopener noreferrer">Official Kaggle competition</a> ·
                <a href="https://www.petfinder.my/AIFurGood" target="_blank" rel="noopener noreferrer">Organiser's brief</a>
            </article>
            <article class="operation-item">
                <strong>3. Novartis — Breast Cancer Progression Prediction</strong>
                <p class="small">A separate clinical-data machine-learning competition: predict/rank the relative risk of earlier disease worsening using the permitted early clinical records. Build a reproducible, leakage-aware notebook, validate with the competition metric and report subgroup performance and limitations. This is a research prediction task, not a clinical decision tool.</p>
                <p class="small"><strong>Submission:</strong> use the official Kaggle competition's notebook, data, evaluation metric, submission format and code-competition runtime rules. Entry/team-merger deadline: 11 March 2027; final submission deadline: 18 March 2027. Confirm exact metric and current rules in Kaggle before training.</p>
                <a href="https://www.kaggle.com/competitions/novartis-breastcancer" target="_blank" rel="noopener noreferrer">Official Kaggle competition</a>
            </article>
            <article class="operation-item">
                <strong>Future challenges</strong>
                <p class="small">Reserved capacity. Add a new challenge only after its official instructions, eligibility, dates, required deliverables and submission rules have been checked. Each future entry gets its own isolated project, checklist, evidence and status.</p>
            </article>
        </div>
        <div id="challengeStatus" class="result" aria-live="polite">Loading your registered challenge records…</div>
        <div id="challengeResults" class="operation-list"></div>
    </section>

    <section id="operationsView" class="dashboard-section" style="display:none;">
        <h3>Live Operations</h3>
        <p class="small">A separate activity screen showing events emitted by the running XYFUSS kernel. This is a bounded, in-memory stream for the current server session.</p>
        <div class="dashboard-grid">
            <div class="metric"><span>Events displayed</span><strong id="operationEventTotal">0</strong></div>
            <div class="metric"><span>Stream</span><strong id="operationStreamStatus">Connecting</strong></div>
        </div>
        <div class="buttons" style="justify-content:flex-start;">
            <button class="primary" onclick="refreshOperations()">Refresh activity</button>
        </div>
        <div id="operationStatus" class="result" aria-live="polite">Connecting to the kernel event stream…</div>
        <div id="operationEvents" class="operation-list"></div>
    </section>

    <section id="improvementView" class="dashboard-section" style="display:none;">
        <h3>XYFUSS Intelligence Improvement</h3>
        <p class="small">Owner-only, read-only assessment workflow. This screen is an ordered roadmap; audit results must be collected from verified runtime evidence before XYFUSS can claim a capability is present.</p>
        <div class="operation-list">
            <article class="operation-item"><strong>1. Model and Provider Audit</strong><p class="small">Identify the configured model, provider, inference entry point and configuration source. Never display secrets or credentials.</p><span>Audit implementation pending</span></article>
            <article class="operation-item"><strong>2. Knowledge and Memory Audit</strong><p class="small">Inspect existing Memory, GlobalLearningPipeline, verified knowledge and retrieval connections without creating a duplicate memory system.</p><span>Audit implementation pending</span></article>
            <article class="operation-item"><strong>3. Performance and Evaluation</strong><p class="small">Inspect available tests, evaluation datasets, benchmarks, recorded failures and measurable performance gaps.</p><span>Audit implementation pending</span></article>
            <article class="operation-item"><strong>4. Hardware and Compute Audit</strong><p class="small">Inspect available CPU, RAM, GPU and storage metadata. Do not assume this device can train a model.</p><span>Audit implementation pending</span></article>
            <article class="operation-item"><strong>5. Identified Weaknesses</strong><p class="small">List limitations only when supported by repository or runtime evidence; mark unknowns clearly.</p><span>Requires audit evidence</span></article>
            <article class="operation-item"><strong>6. Improvement Recommendations</strong><p class="small">Compare prompt, retrieval, memory, data curation, model selection and fine-tuning options with dependencies, costs, risks and expected benefits.</p><span>Requires audit evidence</span></article>
            <article class="operation-item"><strong>7. Training Readiness</strong><p class="small">Check model access, dataset quality, evaluation baseline, compute, storage and rollback readiness before any fine-tuning.</p><span>Not assessed</span></article>
            <article class="operation-item"><strong>8. Improvement Plan</strong><p class="small">Prepare a sequenced plan with prerequisites, resource estimates, validation criteria and rollback strategy.</p><span>Not prepared</span></article>
            <article class="operation-item"><strong>9. Approval and Testing</strong><p class="small">Require owner approval before training, installing packages, spending money, changing models, changing permissions or deploying. Compare before and after results in isolation.</p><span>Approval required for consequential changes</span></article>
        </div>
        <div class="result" aria-live="polite">No audit has been run. This dashboard section does not claim that model training or fine-tuning is currently available.</div>
    </section>
    <section id="overviewView">
    <div class="dashboard-grid">
        <div class="metric">
            <span>Customers</span>
            <strong id="metricCustomers">—</strong>
        </div>

        <div class="metric">
            <span>Opportunities</span>
            <strong id="metricOpportunities">—</strong>
        </div>

        <div class="metric">
            <span>Projects</span>
            <strong id="metricProjects">—</strong>
        </div>

        <div class="metric">
            <span>Revenue</span>
            <strong id="metricRevenue">—</strong>
        </div>
    </div>

    <div class="dashboard-section">
        <h3>System Overview</h3>
        <div id="dashboardStatus" class="result">
            Loading Xyfuss dashboard...
        </div>
    </div>

    <div class="dashboard-section" id="projectPromotionPanel">
        <h3>Project Promotion Intelligence</h3>
        <p class="small">
            Search public developer and engineering pages for possible Xyfuss users.
            Results and outreach drafts are for your review only.
        </p>
        <input id="promotionQuery" type="text" maxlength="300"
            value="open source Python developer tools engineering teams"
            placeholder="Describe the developers or teams you want to reach">
        <div class="buttons" style="justify-content:flex-start;">
            <button class="primary" onclick="discoverProjectProspects()">Find Prospects</button>
        </div>
        <div id="promotionSummary" class="result" aria-live="polite">
            No prospect search has been run in this session.
        </div>
        <div id="promotionResults"></div>
    </div>

    </section>

    <div class="buttons" style="justify-content:flex-start;">
        <button class="secondary" onclick="loadDashboard()">Refresh Dashboard</button>
        <button class="secondary" onclick="logout()">Logout</button>
    </div>
</section>

<section class="cards">
    <div class="card">
        <h2>Business Intelligence</h2>
        <p>Investigate and qualify commercial opportunities through controlled workflows.</p>
    </div>

    <div class="card">
        <h2>AI Assistance</h2>
        <p>Connect customer requests to Xyfuss intelligence and controlled execution.</p>
    </div>

    <div class="card">
        <h2>Verified Work</h2>
        <p>Results can be checked and supported with evidence before delivery.</p>
    </div>

    <div class="card">
        <h2>Secure Operations</h2>
        <p>Authentication and capability gates protect sensitive operations.</p>
    </div>
</section>

<footer>
    Xyfuss God Mode · Version 0.1
</footer>

</div>

<script src="/static/xyfuss.js"></script>
</body>
</html>
"""
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/health":
            self.send_json({
                "status": "healthy",
                "service": "xyfuss"
            })
            return

        if self.path == "/capabilities":
            if not self._authenticate_http_session():
                return
            mode_controller = WEB_KERNEL.get_service("central_agent_mode")
            if mode_controller is None:
                self.send_json({"error": "Central agent mode policy unavailable"}, 503)
                return
            try:
                mode_controller.require(
                    "owner_development", "manage_system",
                    owner_authenticated=True,
                )
            except PermissionError:
                self.send_json({"error": "Owner development access required"}, 403)
                return
            kernel = WEB_KERNEL

            registry = kernel.get_service("capability_registry")

            capabilities = {}

            if registry is not None:
                data = getattr(registry, "capabilities", None)

                if isinstance(data, dict):
                    capabilities = data

            self.send_json({
                "status": "ok",
                "capabilities": capabilities
            })
            return

        if self.path == "/api/system/status":
            report = WEB_KERNEL.get_service("system_integration_report")
            if report is None:
                self.send_json({"status": "unavailable"}, 503)
                return
            self.send_json(report.generate())
            return

        if self.path == "/api/agents/collaborate":
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json({"error": "Too many collaboration requests"}, 429,
                               {"Retry-After": str(retry_after)})
                return
            if not self._authenticate_http_session():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 24000:
                    self.send_json({"error": "Request body size is invalid"}, 400)
                    return
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("Request body must be an object")
                request_text = payload.get("client_request")
                agent_ids = payload.get("agent_ids")
                context = payload.get("context", {})
                if not isinstance(request_text, str) or not request_text.strip() or len(request_text) > 4000:
                    self.send_json({"error": "client_request must contain 1 to 4000 characters"}, 400)
                    return
                if not isinstance(agent_ids, list) or not 1 <= len(agent_ids) <= 8:
                    self.send_json({"error": "agent_ids must contain between 1 and 8 selected agents"}, 400)
                    return
                if not isinstance(context, dict):
                    self.send_json({"error": "context must be an object"}, 400)
                    return
                intelligence = WEB_KERNEL.get_service("central_intelligence")
                if intelligence is None:
                    self.send_json({"error": "Central Intelligence is unavailable"}, 503)
                    return
                result = intelligence.collaborate(
                    request_text,
                    agent_ids,
                    context=context,
                    consent_scope="Owner-authorized internal analysis for this request only",
                )
                self.send_json({
                    "status": result["status"],
                    "collaboration": result,
                    "external_action_performed": False,
                    "submission_performed": False,
                })
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                self.send_json({"error": str(exc)}, 400)
            except Exception as exc:
                self.send_json({"error": "Collaboration failed", "detail": str(exc)}, 500)
            return

        if self.path.startswith("/api/odi/challenges/") and self.path.endswith("/readiness"):
            if not self._authenticate_http_session():
                return
            challenge_id = self.path[len("/api/odi/challenges/"):-len("/readiness")].strip("/")
            if not challenge_id or "/" in challenge_id:
                self.send_json({"error": "A valid challenge ID is required"}, 400)
                return
            service = WEB_KERNEL.get_service("opportunity_delivery_intelligence")
            if service is None:
                self.send_json({"error": "ODI service unavailable"}, 503)
                return
            try:
                self.send_json(service.readiness_report(challenge_id))
            except KeyError:
                self.send_json({"error": "Challenge not found"}, 404)
            return

        if self.path == "/api/challenges":
            if not self._authenticate_http_session():
                return
            registry = WEB_KERNEL.get_service("challenge_registry")
            if registry is None:
                self.send_json({"error": "Challenge register unavailable"}, 503)
                return
            self.send_json({
                "status": "ok",
                "challenges": registry.list(),
                "total": len(registry.list()),
            })
            return

        if self.path == "/api/operations/activity":
            if not self._authenticate_http_session():
                return
            self.send_json({
                "status": "ok",
                "events": list(_OPERATION_ACTIVITY)[-80:],
                "retention": "Most recent 250 events in this server process; not durable history.",
            })
            return

        if self.path == "/api/dashboard":
            if not self._authenticate_http_session():
                return

            mode_controller = WEB_KERNEL.get_service("central_agent_mode")
            if mode_controller is None:
                self.send_json({"error": "Central agent mode policy unavailable"}, 503)
                return
            try:
                mode_controller.require(
                    "owner_development", "view_owner_dashboard",
                    owner_authenticated=True,
                )
            except PermissionError:
                self.send_json({"error": "Owner development access required"}, 403)
                return

            kernel = WEB_KERNEL

            commerce = kernel.get_service("commerce_opportunity")
            customers = kernel.get_service("customer_intelligence")
            opportunities = kernel.get_service("opportunity_intelligence")
            projects = kernel.get_service("project_registry")
            revenue = kernel.get_service("revenue_tracker")
            owner_report = kernel.get_service("owner_report")
            runtime_controller = kernel.get_service("runtime_controller")

            dashboard = {
                "status": "ok",
                "dashboard": "Xyfuss God Mode",
                "commerce": (
                    commerce.status()
                    if commerce is not None
                    else {"available": False}
                ),
                "customers": (
                    {
                        "available": True,
                        "customers": len(customers.list_customers()),
                    }
                    if customers is not None
                    else {"available": False}
                ),
                "opportunities": (
                    opportunities.status()
                    if opportunities is not None
                    else {"available": False}
                ),
                "projects": (
                    projects.status()
                    if projects is not None
                    else {"available": False}
                ),
                "revenue": (
                    revenue.summary()
                    if revenue is not None
                    else {"available": False}
                ),
                "owner_report": (
                    owner_report.generate()
                    if owner_report is not None
                    else {"available": False}
                ),
                "runtime": (
                    runtime_controller.status()
                    if runtime_controller is not None
                    else {"available": False}
                ),
            }

            self.send_json(dashboard)
            return

        if self.path == "/api/owner/repository/understand":
            self.send_json({"error": "Use POST for repository analysis"}, 405)
            return

        if self.path == "/api/project-promotion/status":
            if not self._authenticate_http_session():
                return

            service = WEB_KERNEL.get_service("project_promotion_intelligence")
            if service is None:
                self.send_json({"error": "Project promotion service unavailable"}, 503)
                return

            self.send_json({
                "status": "ok",
                "project": service.project_profile.get("name", "Project"),
                "mode": "read_only_review",
                "sending_enabled": False,
                "publishing_enabled": False,
            })
            return

        if self.path == "/copilot/status":
            if not self._authenticate_http_session():
                return

            kernel = WEB_KERNEL

            bridge = kernel.get_service("copilot_bridge")

            if bridge is None:
                self.send_json({
                    "status": "error",
                    "error": "Copilot bridge service unavailable"
                }, 503)
                return

            self.send_json(
                bridge.status()
            )
            return

        self.send_json({
            "error": "Endpoint not found"
        }, 404)

    def _handle_stripe_webhook(self):
        try:
            length = int(
                self.headers.get(
                    "Content-Length",
                    "0"
                )
            )
        except ValueError:
            self.send_json({
                "error": "Invalid Content-Length"
            }, 400)
            return

        if length <= 0:
            self.send_json({
                "error": "Webhook body is required"
            }, 400)
            return

        if length > MAX_REQUEST_BODY_BYTES:
            self.send_json({
                "error": "Webhook body is too large",
                "max_bytes": MAX_REQUEST_BODY_BYTES,
            }, 413)
            return

        payload = self.rfile.read(length)

        signature = self.headers.get(
            "Stripe-Signature"
        )

        if not signature:
            self.send_json({
                "error": "Stripe-Signature header is required"
            }, 400)
            return

        try:
            kernel = WEB_KERNEL

            gateway = kernel.get_service(
                "payment_gateway"
            )

            if gateway is None:
                self.send_json({
                    "error": "Payment gateway service unavailable"
                }, 503)
                return

            result = gateway.process_webhook(
                payload=payload,
                signature=signature,
            )

            self.send_json({
                "status": "ok",
                "operation": "stripe_webhook",
                "result": result,
            })

        except Exception as exc:
            print(
                "[Xyfuss Stripe] Webhook rejected:",
                exc,
            )

            self.send_json({
                "error": "Stripe webhook rejected",
                "detail": str(exc),
            }, 400)

    def _handle_paystack_test_checkout(self):
        """Create an operator-authenticated Paystack test checkout."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({"error": "Invalid Content-Length"}, 400)
            return

        if length <= 0:
            self.send_json({"error": "Request body is required"}, 400)
            return
        if length > MAX_REQUEST_BODY_BYTES:
            self.send_json({
                "error": "Request body is too large",
                "max_bytes": MAX_REQUEST_BODY_BYTES,
            }, 413)
            return

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({"error": "Request body must contain valid JSON"}, 400)
            return
        if not isinstance(payload, dict):
            self.send_json({"error": "Request body must be a JSON object"}, 400)
            return

        title = str(payload.get("title") or "").strip()
        email = str(payload.get("email") or "").strip()
        if not title or len(title) > 160:
            self.send_json({"error": "A title of 1 to 160 characters is required"}, 400)
            return
        if not email or len(email) > 254 or "@" not in email:
            self.send_json({"error": "A valid customer email is required"}, 400)
            return

        try:
            amount = float(payload.get("amount"))
        except (TypeError, ValueError):
            self.send_json({"error": "Amount must be numeric"}, 400)
            return
        if not math.isfinite(amount) or amount <= 0:
            self.send_json({"error": "Amount must be a positive finite number"}, 400)
            return

        callback_url = payload.get("callback_url")
        if callback_url is not None and not isinstance(callback_url, str):
            self.send_json({"error": "Callback URL must be a string"}, 400)
            return

        try:
            kernel = WEB_KERNEL
            payment_gateway = kernel.get_service("payment_gateway")
            provider = kernel.get_service("paystack_payment_provider")
            order_store = kernel.get_service("order_store")

            if payment_gateway is None or provider is None or order_store is None:
                self.send_json({"error": "Paystack checkout services unavailable"}, 503)
                return

            provider_status = provider.status()
            if (
                provider_status.get("provider") != "paystack"
                or provider_status.get("mode") != "test"
                or provider_status.get("configured") is not True
                or provider_status.get("live_mode_enabled") is not False
            ):
                self.send_json({
                    "error": "Paystack test mode is not configured",
                    "mode": "test",
                    "live_mode_enabled": False,
                }, 503)
                return

            order = payment_gateway.create_order(
                title=title,
                amount=amount,
                metadata={"checkout_channel": "authenticated_test_endpoint"},
                provider="paystack",
            )
            checkout = provider.initialize_transaction(
                order=order,
                email=email,
                callback_url=callback_url,
            )
            order_store.update(
                order["order_id"],
                {
                    "status": "pending",
                    "checkout_reference": checkout["reference"],
                },
            )

            self.send_json({
                "status": "ok",
                "operation": "paystack_test_checkout",
                "mode": "test",
                "order_id": order["order_id"],
                "reference": checkout["reference"],
                "authorization_url": checkout["authorization_url"],
                "payment_verified": False,
                "work_authorized": False,
                "notice": "Test checkout only. No real revenue or work authorization.",
            }, 201)
        except Exception as exc:
            print("[Xyfuss Paystack] Test checkout initialization failed:", exc)
            self.send_json({
                "error": "Paystack test checkout could not be initialized",
                "detail": str(exc),
            }, 400)

    def _handle_paystack_webhook(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({"error": "Invalid Content-Length"}, 400)
            return
        if length <= 0:
            self.send_json({"error": "Webhook body is required"}, 400)
            return
        if length > MAX_REQUEST_BODY_BYTES:
            self.send_json({
                "error": "Webhook body is too large",
                "max_bytes": MAX_REQUEST_BODY_BYTES,
            }, 413)
            return

        payload = self.rfile.read(length)
        signature = self.headers.get("x-paystack-signature")
        if not signature:
            self.send_json({"error": "x-paystack-signature header is required"}, 400)
            return
        try:
            gateway = WEB_KERNEL.get_service("paystack_payment_gateway")
            if gateway is None:
                self.send_json({
                    "error": "Paystack payment gateway service unavailable"
                }, 503)
                return
            result = gateway.process_webhook(payload=payload, signature=signature)
            self.send_json({
                "status": "ok",
                "operation": "paystack_webhook",
                "result": result,
            })
        except Exception as exc:
            print("[Xyfuss Paystack] Webhook rejected:", exc)
            self.send_json({
                "error": "Paystack webhook rejected",
                "detail": str(exc),
            }, 400)

    def _handle_copilot_execute(self):
        """Execute an existing Xyfuss capability through the Copilot Bridge."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({
                "error": "Invalid Content-Length"
            }, 400)
            return

        if length <= 0:
            self.send_json({
                "error": "Request body is required"
            }, 400)
            return

        if length > MAX_REQUEST_BODY_BYTES:
            self.send_json({
                "error": "Request body is too large",
                "max_bytes": MAX_REQUEST_BODY_BYTES,
            }, 413)
            return

        try:
            raw_body = self.rfile.read(length)
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({
                "error": "Request body must contain valid JSON"
            }, 400)
            return

        if not isinstance(payload, dict):
            self.send_json({
                "error": "Request body must be a JSON object"
            }, 400)
            return

        capability = payload.get("capability")

        if not isinstance(capability, str) or not capability.strip():
            self.send_json({
                "error": "capability is required"
            }, 400)
            return

        try:
            kernel = WEB_KERNEL
            bridge = kernel.get_service("copilot_bridge")

            if bridge is None:
                self.send_json({
                    "error": "Copilot bridge service unavailable"
                }, 503)
                return

            arguments = dict(payload)
            arguments.pop("capability", None)

            result = bridge.execute(
                capability.strip(),
                **arguments
            )

            self.send_json({
                "status": "ok",
                "operation": "copilot_execute",
                "result": result
            })

        except Exception as exc:
            self.send_json({
                "error": "Copilot execution failed",
                "detail": str(exc)
            }, 500)

    def _handle_customer_discover(self):
        """Search the public catalogue without exposing internal services."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({"error": "Invalid Content-Length"}, 400)
            return
        if length <= 0 or length > 8192:
            self.send_json({"error": "Request body must be between 1 and 8192 bytes"}, 400)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({"error": "Request body must contain valid JSON"}, 400)
            return
        if not isinstance(payload, dict):
            self.send_json({"error": "Request body must be a JSON object"}, 400)
            return

        query = payload.get("query")
        category = payload.get("category")
        if not isinstance(query, str) or not query.strip() or len(query) > 240:
            self.send_json({"error": "Enter a search phrase of up to 240 characters"}, 400)
            return
        if category is not None and (not isinstance(category, str) or len(category) > 80):
            self.send_json({"error": "Invalid category"}, 400)
            return

        mode_controller = WEB_KERNEL.get_service("central_agent_mode")
        discovery = WEB_KERNEL.get_service("client_discovery_service")
        if mode_controller is None or discovery is None:
            self.send_json({"error": "Public discovery is temporarily unavailable"}, 503)
            return
        try:
            mode_controller.require("client_assistance", "discover_public_services")
            result = discovery.search(query, category=category, limit=12)
        except PermissionError:
            self.send_json({"error": "Public discovery is not available in this mode"}, 403)
            return
        except ValueError as exc:
            self.send_json({"error": str(exc)}, 400)
            return
        except Exception:
            self.send_json({"error": "Xyfuss could not complete discovery right now"}, 500)
            return
        self.send_json({"status": "ok", **result})

    def _handle_customer_assist(self):
        """Handle the narrow public customer-assistance request."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({
                "error": "Invalid Content-Length"
            }, 400)
            return

        if length <= 0:
            self.send_json({
                "error": "Request body is required"
            }, 400)
            return

        if length > MAX_REQUEST_BODY_BYTES:
            self.send_json({
                "error": "Request body is too large",
                "max_bytes": MAX_REQUEST_BODY_BYTES,
            }, 413)
            return

        try:
            raw_body = self.rfile.read(length)
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({
                "error": "Request body must contain valid JSON"
            }, 400)
            return

        if not isinstance(payload, dict):
            self.send_json({
                "error": "Request body must be a JSON object"
            }, 400)
            return

        request_text = payload.get("request")

        if not isinstance(request_text, str) or not request_text.strip():
            self.send_json({
                "error": "request is required"
            }, 400)
            return

        request_text = request_text.strip()

        if len(request_text) > 5000:
            self.send_json({
                "error": "request is too long",
                "max_characters": 5000,
            }, 413)
            return

        request_lower = request_text.lower()

        # Narrow public routing: business-opportunity requests only.
        if any(
            phrase in request_lower
            for phrase in (
                "business opportunity",
                "business opportunities",
                "find opportunities",
                "find business opportunities",
                "looking for opportunities",
            )
        ):
            try:
                opportunity_service = WEB_KERNEL.get_service(
                    "commerce_opportunity"
                )

                if opportunity_service is None:
                    self.send_json({
                        "status": "unavailable",
                        "operation": "customer_assistance",
                        "message": (
                            "Xyfuss could not access its opportunity "
                            "intelligence service right now."
                        ),
                    }, 503)
                    return

                result = opportunity_service.qualify_opportunities()

                self.send_json({
                    "status": "processed",
                    "operation": "customer_assistance",
                    "capability": "commerce_opportunity",
                    "message": (
                        "Xyfuss processed your request using its "
                        "read-only commercial opportunity qualification."
                    ),
                    "result": result,
                })
                return

            except Exception:
                self.send_json({
                    "status": "error",
                    "operation": "customer_assistance",
                    "message": (
                        "Xyfuss received your request, but could not "
                        "process it right now."
                    ),
                }, 500)
                return

        try:
            customer_work_service = WEB_KERNEL.get_service(
                "customer_work_intake"
            )

            if customer_work_service is None:
                self.send_json({
                    "status": "unavailable",
                    "operation": "customer_work_intake",
                    "message": (
                        "Xyfuss could not access its customer work "
                        "intake service right now."
                    ),
                }, 503)
                return

            customer_name = payload.get("customer_name", "")
            company = payload.get("company", "")
            email = payload.get("email", "")
            phone = payload.get("phone", "")

            for field_name, value, maximum in (
                ("customer_name", customer_name, 160),
                ("company", company, 160),
                ("email", email, 254),
                ("phone", phone, 40),
            ):
                if not isinstance(value, str):
                    self.send_json({
                        "error": f"{field_name} must be text"
                    }, 400)
                    return
                if len(value.strip()) > maximum:
                    self.send_json({
                        "error": f"{field_name} is too long",
                        "max_characters": maximum,
                    }, 400)
                    return

            authorize_email_delivery = payload.get(
                "authorize_email_delivery",
                False,
            )
            if not isinstance(authorize_email_delivery, bool):
                self.send_json({
                    "error": "authorize_email_delivery must be true or false"
                }, 400)
                return

            skills = payload.get("skills", [])
            if skills is None:
                skills = []
            if not isinstance(skills, list):
                self.send_json({
                    "error": "skills must be a list"
                }, 400)
                return
            if len(skills) > 30 or any(
                not isinstance(skill, str) or len(skill.strip()) > 80
                for skill in skills
            ):
                self.send_json({
                    "error": "skills must contain at most 30 text items of 80 characters each"
                }, 400)
                return

            # Public callers cannot select an existing customer record or
            # set internal quote, currency, or workflow classification data.
            # Every public submission creates a fresh prospect identity.
            result = customer_work_service.submit_request(
                request=request_text,
                customer_id="",
                customer_name=customer_name,
                company=company,
                email=email,
                phone=phone,
                estimated_amount=0,
                currency="ZAR",
                category="customer_work",
                skills=[skill.strip() for skill in skills],
                authorize_email_delivery=authorize_email_delivery,
            )

            self.send_json({
                "status": result["status"],
                "operation": "customer_work_intake",
                "message": (
                    "Xyfuss received the customer work request. "
                    "It is awaiting owner review and approval."
                ),
                "result": result,
            })
            return

        except ValueError as exc:
            self.send_json({
                "status": "rejected",
                "operation": "customer_work_intake",
                "error": str(exc),
            }, 400)
            return

        except Exception:
            self.send_json({
                "status": "error",
                "operation": "customer_work_intake",
                "message": (
                    "Xyfuss received the request, but could not "
                    "register the customer work right now."
                ),
            }, 500)
            return

    def _authenticated_owner_identity(self):
        """Return an identity derived only from the validated server session."""
        if not self._authenticate_http_session():
            return None
        authentication = WEB_KERNEL.get_service("authentication")
        session_id = self.headers.get("X-Xyfuss-Session")
        identity = authentication.session_identity(session_id) if authentication else None
        if not identity or identity.get("role") != "owner":
            self.send_json({"error": "Owner development access required"}, 403)
            return None
        return identity

    def _handle_owner_change_proposal(self, action):
        """Prepare, approve, or apply an exact owner-approved local change."""
        identity = self._authenticated_owner_identity()
        if identity is None:
            return
        mode_controller = WEB_KERNEL.get_service("central_agent_mode")
        manager = WEB_KERNEL.get_service("change_proposal_manager")
        if mode_controller is None or manager is None:
            self.send_json({"error": "Owner proposal service unavailable"}, 503)
            return
        operation = {
            "prepare": "prepare_change_proposal",
            "approve": "approve_change_proposal",
            "apply": "apply_approved_change",
        }.get(action)
        if operation is None:
            self.send_json({"error": "Unknown proposal operation"}, 404)
            return
        try:
            mode_controller.require("owner_development", operation, owner_authenticated=True)
        except PermissionError:
            self.send_json({"error": "Owner development access required"}, 403)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({"error": "Invalid Content-Length"}, 400)
            return
        if length <= 0 or length > 1024 * 1024:
            self.send_json({"error": "Request body must be between 1 byte and 1 MB"}, 400)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({"error": "Request body must contain valid JSON"}, 400)
            return
        if not isinstance(payload, dict):
            self.send_json({"error": "Request body must be a JSON object"}, 400)
            return
        try:
            if action == "prepare":
                base_commit = payload.get("base_commit")
                if not isinstance(base_commit, str) or base_commit != manager.current_commit_reader():
                    self.send_json({"error": "The supplied base commit does not match the checked-out repository"}, 409)
                    return
                result = manager.prepare(
                    changes=payload.get("changes"),
                    base_commit=base_commit,
                    reason=payload.get("reason"),
                    evidence=payload.get("evidence"),
                    risks=payload.get("risks"),
                    tests=payload.get("tests"),
                    rollback=payload.get("rollback"),
                )
            elif action == "approve":
                result = manager.approve(
                    payload.get("proposal_id"),
                    payload.get("proposal_hash"),
                    identity["username"],
                )
            else:
                result = manager.apply(
                    payload.get("proposal_id"),
                    payload.get("proposal_hash"),
                    manager.current_commit_reader(),
                    identity["username"],
                )
        except PermissionError as exc:
            self.send_json({"error": str(exc)}, 403)
            return
        except (ValueError, RuntimeError) as exc:
            self.send_json({"error": str(exc)}, 400)
            return
        except Exception:
            self.send_json({"error": "The proposal operation could not be completed"}, 500)
            return
        self.send_json({"status": result.get("status"), "proposal": result})

    def _handle_owner_repository_understand(self):
        """Run a bounded, read-only repository inspection for the authenticated owner."""
        identity = self._authenticated_owner_identity()
        if identity is None:
            return
        mode_controller = WEB_KERNEL.get_service("central_agent_mode")
        if mode_controller is None:
            self.send_json({"error": "Central agent mode policy unavailable"}, 503)
            return
        try:
            mode_controller.require("owner_development", "inspect_repository", owner_authenticated=True)
        except PermissionError:
            self.send_json({"error": "Owner development access required"}, 403)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({"error": "Invalid Content-Length"}, 400)
            return
        if length <= 0 or length > 16384:
            self.send_json({"error": "Request body must be between 1 and 16384 bytes"}, 400)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({"error": "Request body must contain valid JSON"}, 400)
            return
        if not isinstance(payload, dict):
            self.send_json({"error": "Request body must be a JSON object"}, 400)
            return
        repository = payload.get("repository", "khozakhulile27-netizen/xyfuss-god-mode")
        branch = payload.get("branch", "main")
        if (
            not isinstance(repository, str)
            or len(repository) > 200
            or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository.strip())
        ):
            self.send_json({"error": "repository must use owner/name format"}, 400)
            return
        if not isinstance(branch, str) or len(branch) > 255:
            self.send_json({"error": "branch must be a short text value"}, 400)
            return
        analyzer = WEB_KERNEL.get_service("remote_repository_analyzer")
        change_manager = WEB_KERNEL.get_service("change_proposal_manager")
        if analyzer is None or change_manager is None:
            self.send_json({"error": "Repository analysis service unavailable"}, 503)
            return
        try:
            report = analyzer.analyze(repository.strip(), branch=branch.strip() or None)
            analysis = report.get("analysis", {})
            coverage = report.get("coverage", {})
            self.send_json({
                "status": "analysis_completed",
                "mode": "owner_development",
                "operation": "read_only_repository_understanding",
                "repository": report.get("repository"),
                "branch": report.get("branch"),
                "commit_sha": report.get("commit_sha"),
                "local_repository_commit": change_manager.current_commit_reader(),
                "project": analysis.get("project", {}),
                "scan": analysis.get("scan", {}),
                "architecture": {
                    key: len(value) for key, value in analysis.get("architecture", {}).items()
                },
                "dependencies": analysis.get("dependencies", {}),
                "entry_points": analysis.get("entry_points", []),
                "investigation_priorities": analysis.get("investigation_priorities", []),
                "coverage": coverage,
                "read_only": report.get("read_only") is True,
                "code_executed": report.get("code_executed") is True,
                "snapshot_lifecycle": report.get("snapshot_lifecycle"),
                "notice": "Static repository inspection only. No files were changed and no code was executed.",
            })
        except Exception:
            self.send_json({
                "status": "analysis_failed",
                "error": "Repository analysis could not be completed. Check the repository, branch and access.",
            }, 400)

    def do_POST(self):
        if self.path == "/api/assistant/chat":
            mode_controller = WEB_KERNEL.get_service("central_agent_mode")
            if mode_controller is None:
                self.send_json({"error": "Central agent mode policy unavailable"}, 503)
                return
            try:
                mode_controller.require("client_assistance", "submit_help_request")
            except PermissionError:
                self.send_json({"error": "Public client assistance is unavailable in this mode"}, 403)
                return
            allowed, retry_after = self._check_rate_limit(ASSISTANT_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {"error": "Too many assistant requests", "retry_after_seconds": retry_after},
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 24000:
                    self.send_json({"error": "Request body size is invalid"}, 400)
                    return
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("Request body must be a JSON object.")
                message = payload.get("message")
                if not isinstance(message, str) or not message.strip() or len(message) > 4000:
                    self.send_json(
                        {"error": "message must contain between 1 and 4000 characters"},
                        400,
                    )
                    return
                gateway = WEB_KERNEL.get_service("conversation_gateway")
                if gateway is None:
                    self.send_json({"error": "XYFUSS conversation gateway is unavailable"}, 503)
                    return
                result = gateway.respond(
                    message,
                    conversation_id=payload.get("conversation_id"),
                )
                self.send_json(result)
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                self.send_json({"error": str(exc)}, 400)
            except Exception:
                self.send_json(
                    {"error": "XYFUSS could not complete the conversation right now."},
                    500,
                )
            return

        if self.path == "/auth/login":
            allowed, retry_after = self._check_rate_limit(LOGIN_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {
                        "error": "Too many login requests",
                        "retry_after_seconds": retry_after,
                    },
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return

            self._handle_auth_login()
            return

        if self.path == "/auth/logout":
            self._handle_auth_logout()
            return

        if self.path in (
            "/api/owner/change-proposals/prepare",
            "/api/owner/change-proposals/approve",
            "/api/owner/change-proposals/apply",
        ):
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {"error": "Too many proposal requests", "retry_after_seconds": retry_after},
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return
            action = self.path.rsplit("/", 1)[-1]
            self._handle_owner_change_proposal(action)
            return

        if self.path == "/api/owner/repository/understand":
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {"error": "Too many repository analysis requests", "retry_after_seconds": retry_after},
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return
            self._handle_owner_repository_understand()
            return

        if self.path == "/approval/decision":
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {
                        "error": "Too many approval requests",
                        "retry_after_seconds": retry_after,
                    },
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return

            try:
                length = int(
                    self.headers.get("Content-Length", "0")
                )
            except ValueError:
                self.send_json(
                    {"error": "Invalid Content-Length"},
                    400,
                )
                return

            if length <= 0:
                self.send_json(
                    {"error": "Request body is required"},
                    400,
                )
                return

            if length > MAX_REQUEST_BODY_BYTES:
                self.send_json(
                    {
                        "error": "Request body is too large",
                        "max_bytes": MAX_REQUEST_BODY_BYTES,
                    },
                    413,
                )
                return

            try:
                raw_body = self.rfile.read(length)
                form = parse_qs(
                    raw_body.decode("utf-8"),
                    keep_blank_values=True,
                )
            except UnicodeDecodeError:
                self.send_json(
                    {"error": "Request body must be valid UTF-8"},
                    400,
                )
                return

            token = form.get("token", [""])[0].strip()
            decision = form.get("decision", [""])[0].strip().lower()

            if not token:
                self.send_json(
                    {"error": "Approval token is required"},
                    400,
                )
                return

            if decision not in ("accept", "decline"):
                self.send_json(
                    {
                        "error": (
                            "Decision must be either "
                            "accept or decline"
                        )
                    },
                    400,
                )
                return

            approval_service = WEB_KERNEL.get_service(
                "approval_service"
            )

            if approval_service is None:
                self.send_json(
                    {"error": "Approval service unavailable"},
                    503,
                )
                return

            result = approval_service.respond(
                token=token,
                decision=decision,
            )

            # Customer-work acceptance is a separate approval boundary
            # from work execution. Approval records the owner's decision;
            # this block only promotes the approved opportunity to the
            # existing accepted state. It does not execute the work.
            if (
                result.get("status") == "approved"
                and result.get("approved") is True
                and result.get("action") == "accept_customer_work"
            ):
                opportunity_id = str(
                    result.get("opportunity_id", "")
                ).strip()

                if not opportunity_id:
                    result["status"] = "approval_error"
                    result["approved"] = False
                    result["reason"] = (
                        "Customer-work approval has no opportunity ID."
                    )
                else:
                    opportunity_service = WEB_KERNEL.get_service(
                        "opportunity_intelligence"
                    )

                    if opportunity_service is None:
                        result["status"] = "approval_error"
                        result["approved"] = False
                        result["reason"] = (
                            "Opportunity intelligence service unavailable."
                        )
                    else:
                        accepted = (
                            opportunity_service.accept_opportunity(
                                opportunity_id
                            )
                        )

                        if not accepted:
                            result["status"] = "approval_error"
                            result["approved"] = False
                            result["reason"] = (
                                "Customer-work approval was recorded, "
                                "but the opportunity could not be accepted."
                            )
                        else:
                            result["customer_work_accepted"] = True
                            result["reason"] = (
                                "Customer work was approved and accepted. "
                                "Execution remains separately controlled."
                            )

            status = str(result.get("status", "unknown"))
            approved = bool(result.get("approved", False))
            reason = str(result.get("reason", ""))

            if status == "approved":
                title = "Approval accepted"
                message = (
                    "The requested Xyfuss action has been "
                    "approved. Execution remains subject to "
                    "the existing scoped execution controls."
                )
            elif status == "declined":
                title = "Approval declined"
                message = (
                    "The requested Xyfuss action has been "
                    "declined and cannot proceed under this "
                    "approval request."
                )
            else:
                title = "Approval not changed"
                message = (
                    "Xyfuss could not apply this approval "
                    "decision."
                )

            html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1.0">
<title>{escape(title)}</title>
<style>
body {{
    margin: 0;
    padding: 30px;
    font-family: Arial, sans-serif;
    background: #080d18;
    color: #fff;
}}
.card {{
    max-width: 720px;
    margin: 40px auto;
    padding: 28px;
    background: #111a2b;
    border-radius: 14px;
}}
h1 {{
    margin-top: 0;
}}
.message {{
    margin: 18px 0;
    line-height: 1.6;
}}
.status {{
    padding: 12px;
    background: #0b1220;
    border-radius: 8px;
}}
.note {{
    color: #aeb8c9;
    line-height: 1.5;
}}
</style>
</head>
<body>
<div class="card">
<h1>{escape(title)}</h1>
<p class="message">{escape(message)}</p>
<div class="status">
<strong>Status:</strong> {escape(status)}<br>
<strong>Approved:</strong> {escape(str(approved))}
</div>
<p class="note">{escape(reason)}</p>
</div>
</body>
</html>"""

            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("Pragma", "no-cache")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Length",
                str(len(body)),
            )
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/api/project-promotion/discover":
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {"error": "Too many prospect discovery requests",
                     "retry_after_seconds": retry_after},
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return

            if not self._authenticate_http_session():
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self.send_json({"error": "Invalid Content-Length"}, 400)
                return

            if length <= 0:
                self.send_json({"error": "Request body is required"}, 400)
                return
            if length > MAX_REQUEST_BODY_BYTES:
                self.send_json({"error": "Request body is too large"}, 413)
                return

            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self.send_json({"error": "Request body must contain valid JSON"}, 400)
                return
            if not isinstance(payload, dict):
                self.send_json({"error": "Request body must be a JSON object"}, 400)
                return

            query = payload.get("query")
            if not isinstance(query, str) or not query.strip():
                self.send_json({"error": "query is required"}, 400)
                return
            query = query.strip()
            if len(query) > 300:
                self.send_json({"error": "query is too long", "max_characters": 300}, 400)
                return

            service = WEB_KERNEL.get_service("project_promotion_intelligence")
            provider = WEB_KERNEL.get_service("searxng_search_provider")
            url_discovery = WEB_KERNEL.get_service("work_opportunity_url_discovery")
            if service is None or provider is None or url_discovery is None:
                self.send_json({"error": "Project promotion discovery services unavailable"}, 503)
                return

            try:
                result = service.discover_candidates(
                    provider=provider,
                    url_discovery=url_discovery,
                    queries=[query],
                    max_results=10,
                )
            except Exception as exc:
                self.send_json({
                    "status": "unavailable",
                    "error": str(exc),
                    "hint": "Check that the configured SearXNG provider is enabled and reachable.",
                }, 503)
                return

            self.send_json({
                "status": result.get("status", "unknown"),
                "project": service.project_profile.get("name", "Project"),
                "candidate_count": result.get("candidate_count", 0),
                "review_count": result.get("review_count", 0),
                "draft_count": result.get("draft_count", 0),
                "assessments": result.get("assessments", []),
                "failures": result.get("failures", []),
                "external_contact_performed": False,
                "records_mutated": False,
                "publishing_performed": False,
            })
            return

        if self.path == "/api/challenges":
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json({"error": "Too many challenge requests"}, 429,
                               {"Retry-After": str(retry_after)})
                return
            if not self._authenticate_http_session():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 16000:
                    self.send_json({"error": "Request body size is invalid"}, 400)
                    return
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("Request body must be an object")
                registry = WEB_KERNEL.get_service("challenge_registry")
                if registry is None:
                    self.send_json({"error": "Challenge register unavailable"}, 503)
                    return
                challenge_id = str(payload.get("challenge_id", "")).strip()
                if not challenge_id:
                    title = payload.get("title")
                    if not isinstance(title, str) or not title.strip():
                        self.send_json({"error": "title is required to add a challenge"}, 400)
                        return
                    created = registry.create(
                        title,
                        source_url=str(payload.get("source_url", "")),
                        organiser=str(payload.get("organiser", "")),
                        deadline=str(payload.get("deadline", "")),
                        summary=str(payload.get("summary", "")),
                        status="joined",
                    )
                    self.send_json({"status": "ok", "challenge": created}, 201)
                    return
                changes = {key: payload[key] for key in (
                    "status", "requirements", "deliverables", "evidence"
                ) if key in payload}
                if not changes:
                    self.send_json({"error": "update fields are required"}, 400)
                    return
                updated = registry.update(challenge_id, **changes)
                self.send_json({"status": "ok", "challenge": updated})
            except KeyError:
                self.send_json({"error": "Challenge not found"}, 404)
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                self.send_json({"error": str(exc)}, 400)
            return

        if self.path == "/stripe/webhook":
            self._handle_stripe_webhook()
            return

        if self.path == "/paystack/test-checkout":
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json({
                    "error": "Too many checkout requests",
                    "retry_after_seconds": retry_after,
                }, 429, {"Retry-After": str(retry_after)})
                return
            if not self._authenticate_http_session():
                return
            self._handle_paystack_test_checkout()
            return

        if self.path == "/paystack/webhook":
            self._handle_paystack_webhook()
            return

        if self.path == "/customer/discover":
            mode_controller = WEB_KERNEL.get_service("central_agent_mode")
            if mode_controller is None:
                self.send_json({"error": "Central agent mode policy unavailable"}, 503)
                return
            try:
                mode_controller.require("client_assistance", "discover_public_services")
            except PermissionError:
                self.send_json({"error": "Public discovery is not available in this mode"}, 403)
                return
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {"error": "Too many discovery requests", "retry_after_seconds": retry_after},
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return
            self._handle_customer_discover()
            return

        if self.path == "/customer/assist":
            mode_controller = WEB_KERNEL.get_service("central_agent_mode")
            if mode_controller is None:
                self.send_json({"error": "Central agent mode policy unavailable"}, 503)
                return
            try:
                mode_controller.require("client_assistance", "submit_help_request")
            except PermissionError:
                self.send_json({"error": "Public client assistance is unavailable in this mode"}, 403)
                return
            allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
            if not allowed:
                self.send_json(
                    {
                        "error": "Too many customer assistance requests",
                        "retry_after_seconds": retry_after,
                    },
                    429,
                    {"Retry-After": str(retry_after)},
                )
                return

            self._handle_customer_assist()
            return

        if self.path not in (
            "/copilot/execute",
            "/data/job",
            "/data/profile",
            "/data/clean",
            "/data/validate",
        ):
            self.send_json({
                "error": "Endpoint not found"
            }, 404)
            return

        allowed, retry_after = self._check_rate_limit(API_RATE_LIMIT)
        if not allowed:
            self.send_json(
                {
                    "error": "Too many requests",
                    "retry_after_seconds": retry_after,
                },
                429,
                {"Retry-After": str(retry_after)},
            )
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({
                "error": "Invalid Content-Length"
            }, 400)
            return

        if length <= 0:
            self.send_json({
                "error": "Request body is required"
            }, 400)
            return

        if length > MAX_REQUEST_BODY_BYTES:
            self.send_json({
                "error": "Request body is too large",
                "max_bytes": MAX_REQUEST_BODY_BYTES,
            }, 413)
            return

        try:
            raw_body = self.rfile.read(length)
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({
                "error": "Request body must contain valid JSON"
            }, 400)
            return

        # -------------------------------------------------
        # COPILOT EXECUTION
        # -------------------------------------------------
        if self.path == "/copilot/execute":
            # HTTP authentication is required before the request
            # can reach the existing Copilot Bridge + Guardian boundary.
            if not self._authenticate_http_session():
                return

            # The dedicated handler owns request parsing and execution.
            # The body has already been consumed above, so this path
            # intentionally uses the parsed payload directly.
            capability = payload.get("capability")

            if not isinstance(capability, str) or not capability.strip():
                self.send_json({
                    "error": "capability is required"
                }, 400)
                return

            try:
                kernel = WEB_KERNEL
                bridge = kernel.get_service("copilot_bridge")

                if bridge is None:
                    self.send_json({
                        "error": "Copilot bridge service unavailable"
                    }, 503)
                    return

                arguments = dict(payload)
                arguments.pop("capability", None)

                result = bridge.execute(
                    capability.strip(),
                    **arguments
                )

                self.send_json({
                    "status": "ok",
                    "operation": "copilot_execute",
                    "result": result
                })

            except Exception as exc:
                self.send_json({
                    "error": "Copilot execution failed",
                    "detail": str(exc)
                }, 500)

            return

        filename = payload.get("filename")
        content = payload.get("content")

        if self.path.startswith("/data/"):
            if not self._authenticate_http_session():
                return

        # Validation works on an existing CSV already stored in
        # online_workspace, so it does not require uploaded content.
        if self.path == "/data/job":
            if not isinstance(filename, str) or not filename.strip():
                self.send_json({
                    "error": "filename is required"
                }, 400)
                return

            safe_name = Path(filename).name

            if safe_name != filename or safe_name in ("", ".", ".."):
                self.send_json({
                    "error": "Invalid filename"
                }, 400)
                return

            if Path(safe_name).suffix.lower() not in {".csv", ".json"}:
                self.send_json({
                    "error": "Only CSV and JSON files are supported"
                }, 400)
                return

            if not isinstance(content, str):
                self.send_json({
                    "error": "content must be a string"
                }, 400)
                return

            workspace = PROJECT_ROOT / "online_workspace"
            workspace.mkdir(parents=True, exist_ok=True)

            input_path = workspace / safe_name
            input_path.write_text(content, encoding="utf-8")

            output_filename = payload.get("output_filename")
            report_path = payload.get("report_path")

            if output_filename is not None:
                if (
                    not isinstance(output_filename, str)
                    or not output_filename.strip()
                ):
                    self.send_json({
                        "error": "output_filename must be a non-empty string"
                    }, 400)
                    return

                safe_output = Path(output_filename).name

                if safe_output != output_filename or safe_output in ("", ".", ".."):
                    self.send_json({
                        "error": "Invalid output filename"
                    }, 400)
                    return

                if Path(safe_output).suffix.lower() != Path(safe_name).suffix.lower():
                    self.send_json({
                        "error": "output_filename must use the same file type as filename"
                    }, 400)
                    return

                output_path = workspace / safe_output

            else:
                output_path = None

            if report_path is not None:
                if (
                    not isinstance(report_path, str)
                    or not report_path.strip()
                ):
                    self.send_json({
                        "error": "report_path must be a non-empty string"
                    }, 400)
                    return

                report_path = str(
                    workspace / Path(report_path).with_suffix(".json").name
                )

            try:
                kernel = WEB_KERNEL


                bridge = kernel.get_service(
                    "copilot_bridge"
                )

                if bridge is None:
                    self.send_json({
                        "error": "Copilot bridge service unavailable"
                    }, 503)
                    return

                result = bridge.execute(
                    "data_intelligence",
                    action="run",
                    input_path=str(input_path),
                    output_path=(
                        str(output_path)
                        if output_path is not None
                        else None
                    ),
                    report_path=report_path,
                )

                self.send_json({
                    "status": "ok",
                    "operation": "data_job",
                    "result": result
                })

            except Exception as exc:
                self.send_json({
                    "error": "Data quality job failed",
                    "detail": str(exc)
                }, 500)

            return

        if self.path == "/data/validate":
            if not isinstance(filename, str) or not filename.strip():
                self.send_json({
                    "error": "filename is required"
                }, 400)
                return

            safe_name = Path(filename).name

            if safe_name != filename or safe_name in ("", ".", ".."):
                self.send_json({
                    "error": "Invalid filename"
                }, 400)
                return

            if not safe_name.lower().endswith(".csv"):
                self.send_json({
                    "error": "Only CSV files are supported"
                }, 400)
                return

            input_path = PROJECT_ROOT / "online_workspace" / safe_name

            if not input_path.is_file():
                self.send_json({
                    "error": "CSV file not found",
                    "filename": safe_name
                }, 404)
                return

            try:
                kernel = WEB_KERNEL
                service = kernel.get_service("data_validator")

                if service is None:
                    self.send_json({
                        "error": "Data validator service unavailable"
                    }, 503)
                    return

                required_columns = payload.get("required_columns")

                if required_columns is not None and not isinstance(
                    required_columns, list
                ):
                    self.send_json({
                        "error": "required_columns must be a list"
                    }, 400)
                    return

                result = service.validate(
                    str(input_path),
                    required_columns=required_columns
                )

                self.send_json({
                    "status": "ok",
                    "operation": "data_validate",
                    "result": result
                })

            except Exception as exc:
                self.send_json({
                    "error": "Data validation failed",
                    "detail": str(exc)
                }, 500)

            return

        if not isinstance(filename, str) or not filename.strip():
            self.send_json({
                "error": "filename is required"
            }, 400)
            return

        if not isinstance(content, str):
            self.send_json({
                "error": "content must be a string"
            }, 400)
            return

        safe_name = Path(filename).name

        if safe_name != filename or safe_name in ("", ".", ".."):
            self.send_json({
                "error": "Invalid filename"
            }, 400)
            return

        if not safe_name.lower().endswith(".csv"):
            self.send_json({
                "error": "Only CSV files are supported"
            }, 400)
            return

        workspace = PROJECT_ROOT / "online_workspace"
        workspace.mkdir(parents=True, exist_ok=True)

        input_path = workspace / safe_name
        input_path.write_text(content, encoding="utf-8")

        try:
            kernel = WEB_KERNEL

            if self.path == "/data/profile":
                service = kernel.get_service("data_profiler")

                if service is None:
                    self.send_json({
                        "error": "Data profiler service unavailable"
                    }, 503)
                    return

                result = service.profile(str(input_path))

                self.send_json({
                    "status": "ok",
                    "operation": "data_profile",
                    "result": result
                })
                return

            output_filename = payload.get(
                "output_filename",
                "cleaned_output.csv"
            )

            if not isinstance(output_filename, str) or not output_filename.strip():
                self.send_json({
                    "error": "output_filename must be a non-empty string"
                }, 400)
                return

            safe_output = Path(output_filename).name

            if safe_output != output_filename or safe_output in ("", ".", ".."):
                self.send_json({
                    "error": "Invalid output filename"
                }, 400)
                return

            if not safe_output.lower().endswith(".csv"):
                self.send_json({
                    "error": "Only CSV output files are supported"
                }, 400)
                return

            output_path = workspace / safe_output

            service = kernel.get_service("data_cleaner")

            if service is None:
                self.send_json({
                    "error": "Data cleaner service unavailable"
                }, 503)
                return

            result = service.clean(
                str(input_path),
                str(output_path)
            )

            self.send_json({
                "status": "ok",
                "operation": "data_clean",
                "result": result
            })

        except Exception as exc:
            operation = (
                "data_profile"
                if self.path == "/data/profile"
                else "data_clean"
            )

            self.send_json({
                "error": f"{operation} failed",
                "detail": str(exc)
            }, 500)

    def log_message(self, format, *args):
        print("[Xyfuss Web]", format % args)


def main():
    print("===================================")
    print("      XYFUSS ONLINE SERVER")
    print("===================================")
    print(f"Listening on http://{HOST}:{PORT}")
    if HOST not in {"127.0.0.1", "localhost", "::1"}:
        print(
            "SECURITY WARNING: Remote HTTP binding is enabled. "
            "Expose this server only behind a trusted HTTPS reverse proxy."
        )

    server = ThreadingHTTPServer(
        (HOST, PORT),
        XyfussOnlineHandler
    )
    server.timeout = REQUEST_TIMEOUT_SECONDS

    runtime_controller = WEB_KERNEL.get_service("runtime_controller")
    if runtime_controller is not None:
        runtime_controller.start_continuous_runtime()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Xyfuss online server...")
    finally:
        if runtime_controller is not None:
            runtime_controller.stop_continuous_runtime()

        server.server_close()


if __name__ == "__main__":
    main()
