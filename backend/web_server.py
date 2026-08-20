from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.kernel import XyfussKernel


HOST = "127.0.0.1"
PORT = 8080


class XyfussOnlineHandler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        body = json.dumps(data, indent=2).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.send_json({
                "name": "Xyfuss God Mode",
                "status": "online",
                "version": "0.1"
            })
            return

        if self.path == "/health":
            self.send_json({
                "status": "healthy",
                "service": "xyfuss"
            })
            return

        if self.path == "/capabilities":
            kernel = XyfussKernel()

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
            kernel = XyfussKernel()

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

    def do_POST(self):
        if self.path == "/stripe/webhook":
            self._handle_stripe_webhook()
            return

        if self.path not in ("/data/profile", "/data/clean", "/data/validate"):
            self.send_json({
                "error": "Endpoint not found"
            }, 404)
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

        try:
            raw_body = self.rfile.read(length)
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json({
                "error": "Request body must contain valid JSON"
            }, 400)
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
                    Path(report_path).with_suffix(".json")
                )

            try:
                kernel = XyfussKernel()

                service = kernel.get_service(
                    "data_job_orchestrator"
                )

                if service is None:
                    self.send_json({
                        "error": "Data job orchestrator service unavailable"
                    }, 503)
                    return

                result = service.run(
                    str(input_path),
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
                kernel = XyfussKernel()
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
            kernel = XyfussKernel()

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

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Xyfuss online server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
