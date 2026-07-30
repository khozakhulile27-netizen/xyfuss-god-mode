import json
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
        "network",
        "timeout",
        "unknown",
    }

    SEVERITIES = {
        "low",
        "medium",
        "high",
        "critical",
    }

    def __init__(self):
        pass

    # -------------------------------------------------
    # FAILURE TYPE
    # -------------------------------------------------

    def detect_type(self, error):

        message = str(error).lower()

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
            or "malformed json" in message
        ):
            return "data"

        if (
            "missing service" in message
            or "service unavailable" in message
        ):
            return "missing_service"

        if (
            "timeout" in message
            or "timed out" in message
        ):
            return "timeout"

        if (
            "connectionerror" in message
            or "connection refused" in message
            or "network" in message
        ):
            return "network"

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
                    RuntimeError,
                )
            )
            or "keyerror" in message
            or "typeerror" in message
            or "valueerror" in message
            or "attributeerror" in message
            or "runtimeerror" in message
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

        high_types = {
            "data",
            "dependency",
            "permission",
            "network",
        }

        if failure_type in high_types:
            return "high"

        medium_types = {
            "missing_file",
            "runtime",
            "timeout",
        }

        if failure_type in medium_types:
            return "medium"

        return "low"

    # -------------------------------------------------
    # LOCATION
    # -------------------------------------------------

    def detect_location(
        self,
        error,
        traceback_text=None
    ):

        text = (
            traceback_text
            if traceback_text
            else str(error)
        )

        matches = re.findall(
            r'File "([^"]+)", line (\d+)',
            text
        )

        if not matches:
            return None

        file_path, line_number = matches[-1]

        return {
            "file": file_path,
            "line": int(line_number),
        }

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
                "the failing file with the last "
                "known-good version."
            ),

            "import": (
                "Check the missing module, import path, "
                "dependency availability, and recent "
                "changes to imports."
            ),

            "permission": (
                "Check file ownership and permissions "
                "before changing access settings."
            ),

            "missing_file": (
                "Check whether the file was deleted, "
                "renamed, moved, or excluded."
            ),

            "data": (
                "Validate the data file and compare "
                "it with the last known-good copy."
            ),

            "dependency": (
                "Check dependency availability, "
                "compatibility, and installation state."
            ),

            "missing_service": (
                "Check service registration and "
                "startup order."
            ),

            "runtime": (
                "Inspect the traceback and recent "
                "changes around the failing component."
            ),

            "network": (
                "Check connectivity, external-service "
                "availability, and timeout configuration."
            ),

            "timeout": (
                "Check service responsiveness and "
                "whether the operation needs a safer timeout."
            ),

            "unknown": (
                "Capture the complete traceback and "
                "investigate before changing system state."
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
        context=None,
        traceback_text=None
    ):

        failure_type = self.detect_type(
            error
        )

        severity = self.detect_severity(
            failure_type,
            component
        )

        location = self.detect_location(
            error,
            traceback_text
        )

        return {
            "timestamp": datetime.now().isoformat(),
            "component": component,
            "error": str(error),
            "failure_type": failure_type,
            "severity": severity,
            "location": location,
            "recommendation": self.recommendation(
                failure_type
            ),
            "context": context,
        }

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
            "Time:",
            report.get(
                "timestamp",
                ""
            )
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
