from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sys
import time
from collections import defaultdict, deque
from threading import Lock
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.kernel import XyfussKernel

# One persistent Kernel for the lifetime of the web server.
# This preserves authentication sessions and keeps all existing services connected.
WEB_KERNEL = XyfussKernel()


HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 8080))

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
            }, 401)
            return False

        return True

    def do_GET(self):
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
            background: #0b1020;
            color: #ffffff;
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
            padding: 12px 0 40px;
        }
        .logo {
            font-size: 24px;
            font-weight: 800;
        }
        .status {
            font-size: 13px;
            padding: 8px 12px;
            border-radius: 20px;
            background: #14213d;
            color: #8ff0b0;
        }
        .hero {
            padding: 60px 0;
            text-align: center;
        }
        h1 {
            font-size: clamp(42px, 8vw, 76px);
            margin: 0 0 20px;
        }
        .hero p {
            max-width: 700px;
            margin: 0 auto 32px;
            font-size: 19px;
            line-height: 1.6;
            color: #b9c2d0;
        }
        .buttons {
            display: flex;
            justify-content: center;
            gap: 14px;
            flex-wrap: wrap;
        }
        button, .button {
            border: 0;
            border-radius: 10px;
            padding: 14px 22px;
            font-size: 16px;
            font-weight: 700;
            cursor: pointer;
            text-decoration: none;
        }
        .primary {
            background: #ffffff;
            color: #0b1020;
        }
        .secondary {
            background: #18233d;
            color: #ffffff;
        }
        .cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 18px;
            margin-top: 50px;
        }
        .card {
            background: #111a2e;
            border: 1px solid #24304a;
            border-radius: 16px;
            padding: 24px;
        }
        .card h2 {
            margin-top: 0;
            font-size: 20px;
        }
        .card p {
            color: #aeb8c9;
            line-height: 1.5;
        }
        #message {
            margin-top: 24px;
            color: #8ff0b0;
            min-height: 24px;
        }
        footer {
            text-align: center;
            padding: 60px 0 20px;
            color: #69758a;
            font-size: 13px;
        }
    </style>
</head>
<body>
    <div class="container">
        <nav>
            <div class="logo">Xyfuss</div>
            <div class="status">● Online</div>
        </nav>

        <section class="hero">
            <h1>AI that helps you get things done.</h1>
            <p>
                Xyfuss is an intelligent system designed to investigate,
                plan, execute, verify and track legitimate work through
                controlled AI workflows.
            </p>

            <div class="buttons">
                <button class="primary" onclick="startHelp()">Get Started</button>
                <a class="button secondary" href="/capabilities">Explore Capabilities</a>
            </div>

            <div id="message"></div>
        </section>

        <section class="cards">
            <div class="card">
                <h2>Business</h2>
                <p>Find opportunities, organize work and support business operations.</p>
            </div>

            <div class="card">
                <h2>AI Assistance</h2>
                <p>Connect customer needs to Xyfuss intelligence and controlled execution.</p>
            </div>

            <div class="card">
                <h2>Verified Work</h2>
                <p>Results are designed to be checked before they are delivered.</p>
            </div>

            <div class="card">
                <h2>Secure by Design</h2>
                <p>Authentication and controlled capability gates protect sensitive operations.</p>
            </div>
        </section>

        <footer>
            Xyfuss God Mode · Version 0.1
        </footer>
    </div>

    <script>
        function startHelp() {
            const message = document.getElementById("message");

            message.innerHTML = `
                <div style="max-width:700px;margin:30px auto 0;text-align:left;background:#111a2e;border:1px solid #24304a;border-radius:16px;padding:24px;">
                    <h2 style="margin-top:0;">How can Xyfuss help?</h2>
                    <p style="color:#aeb8c9;line-height:1.5;">
                        Tell Xyfuss what you need help with. Start with a simple request.
                    </p>

                    <textarea
                        id="customerRequest"
                        rows="5"
                        placeholder="Example: I need help finding business opportunities."
                        style="width:100%;padding:14px;border-radius:10px;border:1px solid #33415c;background:#0b1020;color:#ffffff;font-size:16px;resize:vertical;"
                    ></textarea>

                    <button
                        class="primary"
                        style="margin-top:14px;"
                        onclick="sendCustomerRequest()"
                    >
                        Ask Xyfuss
                    </button>

                    <div id="assistantResult" style="margin-top:20px;color:#b9c2d0;"></div>
                </div>
            `;
        }

        async function sendCustomerRequest() {
            const input = document.getElementById("customerRequest");
            const result = document.getElementById("assistantResult");

            if (!input || !input.value.trim()) {
                result.textContent = "Please tell Xyfuss what you need help with.";
                return;
            }

            result.textContent = "Xyfuss is processing your request...";

            try {
                const response = await fetch("/customer/assist", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        request: input.value.trim()
                    })
                });

                const data = await response.json();

                if (!response.ok) {
                    result.textContent =
                        data.error || "Xyfuss could not process the request.";
                    return;
                }

                result.textContent = data.message || "Request received by Xyfuss.";
            } catch (error) {
                result.textContent =
                    "Unable to connect to Xyfuss right now.";
            }
        }
    </script>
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

        if self.path == "/api/dashboard":
            if not self._authenticate_http_session():
                return

            kernel = WEB_KERNEL

            commerce = kernel.get_service("commerce_opportunity")
            customers = kernel.get_service("customer_intelligence")
            opportunities = kernel.get_service("opportunity_intelligence")
            projects = kernel.get_service("project_registry")
            revenue = kernel.get_service("revenue_tracker")
            owner_report = kernel.get_service("owner_report")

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
            }

            self.send_json(dashboard)
            return

        if self.path == "/copilot/status":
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

        self.send_json({
            "status": "received",
            "operation": "customer_assistance",
            "message": "Your request was received by Xyfuss.",
            "request_length": len(request_text),
        })

    def do_POST(self):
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

        if self.path == "/stripe/webhook":
            self._handle_stripe_webhook()
            return

        if self.path == "/customer/assist":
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

                if not self._authenticate_http_session():
                    return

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

    server = ThreadingHTTPServer(
        (HOST, PORT),
        XyfussOnlineHandler
    )
    server.timeout = REQUEST_TIMEOUT_SECONDS

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Xyfuss online server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
