import json
import os
import re
from datetime import datetime


class FailureAnalyzer:

    FAILURE_TYPES = {
        "syntax",
        "import",
        "permission",
        "missing_file",
        "missing_service",
        "data",
        "dependency",
        "runtime",
        "unknown",
    }

    SEVERITIES = {
        "low",
        "medium",
        "high",
        "critical",
    }

    def __init__(
        self,
        stability_manager=None
    ):
        self.stability = stability_manager

    # -------------------------------------------------
    # TYPE DETECTION
    # -------------------------------------------------

    def detect_type(
        self,
        error
    ):

        message = str(
            error
        ).lower()

        # Specific Python import failures must be
        # detected before generic dependency text.
        if (
            isinstance(
                error,
                (
                    ImportError,
                    ModuleNotFoundError,
                )
            )
            or "modulenotfounderror" in message
            or "importerror" in message
            or "no module named" in message
        ):
            return "import"

        if (
            isinstance(
                error,
                (
                    SyntaxError,
                    IndentationError,
                )
            )
            or "syntaxerror" in message
            or "indentationerror" in message
        ):
            return "syntax"

        if (
            isinstance(
                error,
                PermissionError
            )
            or "permissionerror" in message
            or "permission denied" in message
        ):
            return "permission"

        if (
            isinstance(
                error,
                FileNotFoundError
            )
            or "filenotfounderror" in message
            or "no such file" in message
        ):
            return "missing_file"

        if (
            isinstance(
                error,
                json.JSONDecodeError
            )
            or "jsondecodeerror" in message
            or "invalid json" in message
        ):
            return "data"

        if "missing service" in message:
            return "missing_service"

        if "dependency" in message:
            return "dependency"

        if (
            isinstance(
                error,
                (
                    KeyError,
                    TypeError,
                    ValueError,
                    AttributeError,
                )
            )
            or "keyerror" in message
            or "typeerror" in message
            or "valueerror" in message
            or "attributeerror" in message
        ):
            return "runtime"

        return "unknown"

    # -------------------------------------------------
    # SEVERITY
    # -------------------------------------------------

    def detect_severity(
        self,
        failure_type,
        component=None
    ):

        critical_types = {
            "syntax",
            "import",
            "missing_service",
        }

        if failure_type in critical_types:
            return "critical"

        if failure_type in {
            "data",
            "dependency",
            "permission",
        }:
            return "high"

        if failure_type in {
            "missing_file",
            "runtime",
        }:
            return "medium"

        return "low"

    # -------------------------------------------------
    # LOCATION
    # -------------------------------------------------

    def detect_location(
        self,
        error
    ):

        text = str(
            error
        )

        match = re.search(
            r'File "([^"]+)", line (\d+)',
            text
        )

        if match:

            return {
                "file": match.group(1),
                "line": int(
                    match.group(2)
                ),
            }

        return None

    # -------------------------------------------------
    # RECOMMENDATION
    # -------------------------------------------------

    def recommendation(
        self,
        failure_type
    ):

        recommendations = {

            "syntax": (
                "Validate Python syntax and compare "
                "against the last known-good version."
            ),

            "import": (
                "Check the missing module, dependency "
                "path, and recent imports."
            ),

            "permission": (
                "Check file ownership and permissions "
                "before changing anything."
            ),

            "missing_file": (
                "Check whether the file was removed, "
                "renamed, or excluded from deployment."
            ),

            "data": (
                "Validate the data file and restore "
                "the latest known-good copy if necessary."
            ),

            "dependency": (
                "Check dependency availability and "
                "compatibility."
            ),

            "runtime": (
                "Inspect the traceback and recent "
                "changes around the failing component."
            ),

            "missing_service": (
                "Check service registration and "
                "startup order."
            ),

            "unknown": (
                "Capture the full traceback and "
                "investigate before modifying state."
            ),
        }

        return recommendations.get(
            failure_type,
            recommendations["unknown"]
        )

    # -------------------------------------------------
    # ANALYZE
    # -------------------------------------------------

    def analyze(
        self,
        component,
        error,
        context=None
    ):

        failure_type = self.detect_type(
            error
        )

        severity = self.detect_severity(
            failure_type,
            component
        )

        location = self.detect_location(
            error
        )

        report = {
            "timestamp": (
                datetime.now().isoformat()
            ),
            "component": component,
            "error": str(error),
            "failure_type": failure_type,
            "severity": severity,
            "location": location,
            "recommendation": (
                self.recommendation(
                    failure_type
                )
            ),
            "context": context,
        }

        if self.stability is not None:

            self.stability.record_error(
                component,
                error,
                context
            )

        return report

    # -------------------------------------------------
    # SHOW REPORT
    # -------------------------------------------------

    def show_report(
        self,
        report
    ):

        print(
            "\n===== XYFUSS FAILURE ANALYSIS ====="
        )

        print(
            "Component:",
            report.get(
                "component",
                "unknown"
            )
        )

        print(
            "Failure type:",
            report.get(
                "failure_type",
                "unknown"
            )
        )

        print(
            "Severity:",
            report.get(
                "severity",
                "unknown"
            )
        )

        location = report.get(
            "location"
        )

        if location:

            print(
                "Location:",
                f"{location.get('file')}:"
                f"{location.get('line')}"
            )

        print(
            "Error:",
            report.get(
                "error",
                ""
            )
        )

        print(
            "Recommendation:",
            report.get(
                "recommendation",
                ""
            )
        )

        context = report.get(
            "context"
        )

        if context:

            print(
                "Context:",
                context
            )
