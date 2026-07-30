import json
import os
import traceback
from datetime import datetime

from core.failure_analyzer import FailureAnalyzer


class StabilityManager:

    def __init__(
        self,
        report_path="data/stability.json",
        failure_analyzer=None
    ):
        self.report_path = report_path
        self.errors = []
        self.checks = []
        self.last_known_good = None

        self.failure_analyzer = (
            failure_analyzer
            if failure_analyzer is not None
            else FailureAnalyzer()
        )

        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(
            self.report_path
        ):
            return

        try:

            with open(
                self.report_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if not isinstance(data, dict):
                return

            self.errors = data.get(
                "errors",
                []
            )

            self.checks = data.get(
                "checks",
                []
            )

            self.last_known_good = data.get(
                "last_known_good"
            )

        except (
            OSError,
            json.JSONDecodeError
        ):

            self.errors = []
            self.checks = []
            self.last_known_good = None

    def save(self):

        folder = os.path.dirname(
            self.report_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True
            )

        data = {
            "updated": datetime.now().isoformat(),
            "errors": self.errors[-100:],
            "checks": self.checks[-200:],
            "last_known_good": self.last_known_good,
        }

        with open(
            self.report_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4
            )

    # -------------------------------------------------
    # CHECKS
    # -------------------------------------------------

    def record_check(
        self,
        name,
        passed,
        details=""
    ):

        entry = {
            "time": datetime.now().isoformat(),
            "name": name,
            "passed": bool(passed),
            "details": details,
        }

        self.checks.append(
            entry
        )

        self.save()

        return entry

    def check_services(
        self,
        registry
    ):

        services = getattr(
            registry,
            "services",
            {}
        )

        if not isinstance(
            services,
            dict
        ):

            return self.record_check(
                "service_registry",
                False,
                "Service registry unavailable."
            )

        missing = [
            name
            for name, service in services.items()
            if service is None
        ]

        return self.record_check(
            "services",
            not missing,
            (
                "All registered services are available."
                if not missing
                else (
                    "Missing services: "
                    + ", ".join(missing)
                )
            )
        )

    def check_file(
        self,
        path
    ):

        passed = (
            os.path.exists(path)
            and os.path.isfile(path)
        )

        return self.record_check(
            f"file:{path}",
            passed,
            (
                "File exists."
                if passed
                else "File is missing."
            )
        )

    def check_json_file(
        self,
        path
    ):

        if not os.path.exists(path):

            return self.record_check(
                f"json:{path}",
                False,
                "JSON file is missing."
            )

        try:

            with open(
                path,
                "r",
                encoding="utf-8"
            ) as file:

                json.load(file)

            return self.record_check(
                f"json:{path}",
                True,
                "JSON is valid."
            )

        except (
            OSError,
            json.JSONDecodeError
        ) as error:

            return self.record_check(
                f"json:{path}",
                False,
                str(error)
            )

    # -------------------------------------------------
    # PREFLIGHT
    # -------------------------------------------------

    def preflight(
        self,
        registry
    ):

        results = [
            self.check_services(
                registry
            )
        ]

        for path in [
            "data/audit_log.json",
            "data/events.json",
            "data/modules.json",
            "data/integrity.json",
            "data/impact.json",
            "data/revenue.json",
            "data/capabilities.json",
        ]:

            if os.path.exists(path):

                results.append(
                    self.check_json_file(
                        path
                    )
                )

        passed = all(
            item.get(
                "passed",
                False
            )
            for item in results
        )

        return {
            "passed": passed,
            "checks": results,
        }

    # -------------------------------------------------
    # RECOVERY POINT
    # -------------------------------------------------

    def set_recovery_point(
        self,
        point
    ):

        existing = (
            self.last_known_good
            if isinstance(
                self.last_known_good,
                dict
            )
            else {}
        )

        self.last_known_good = {
            **existing,
            "snapshot": point.get(
                "snapshot"
            ),
            "reason": point.get(
                "reason"
            ),
            "recovery_point_created": point.get(
                "created"
            ),
        }

        self.save()

    def get_recovery_point(self):

        if not isinstance(
            self.last_known_good,
            dict
        ):
            return None

        snapshot = self.last_known_good.get(
            "snapshot"
        )

        if not snapshot:
            return None

        return {
            "snapshot": snapshot,
            "reason": self.last_known_good.get(
                "reason",
                ""
            ),
            "created": self.last_known_good.get(
                "recovery_point_created",
                self.last_known_good.get(
                    "time",
                    ""
                )
            ),
        }

    def mark_known_good(
        self,
        registry,
        note="Healthy boot",
        recovery_point=None
    ):

        services = sorted(
            getattr(
                registry,
                "services",
                {}
            ).keys()
        )

        previous = (
            self.last_known_good
            if isinstance(
                self.last_known_good,
                dict
            )
            else {}
        )

        self.last_known_good = {
            **previous,
            "time": datetime.now().isoformat(),
            "note": note,
            "services": services,
        }

        if recovery_point:

            self.last_known_good.update(
                {
                    "snapshot": recovery_point.get(
                        "snapshot"
                    ),
                    "reason": recovery_point.get(
                        "reason"
                    ),
                    "recovery_point_created": (
                        recovery_point.get(
                            "created"
                        )
                    ),
                }
            )

        self.save()

        return self.last_known_good

    # -------------------------------------------------
    # FAILURE
    # -------------------------------------------------

    def record_error(
        self,
        component,
        error,
        context=None,
        traceback_text=None,
        report=None
    ):

        if report is None:

            report = self.failure_analyzer.analyze(
                component,
                error,
                context,
                traceback_text
            )

        entry = {
            "time": datetime.now().isoformat(),
            "component": component,
            "error": str(error),
            "context": context,
            "failure_type": report.get(
                "failure_type",
                "unknown"
            ),
            "severity": report.get(
                "severity",
                "unknown"
            ),
            "location": report.get(
                "location"
            ),
            "recommendation": report.get(
                "recommendation",
                ""
            ),
            "traceback": (
                traceback_text
                if traceback_text
                else ""
            ),
        }

        self.errors.append(
            entry
        )

        self.save()

        return report

    def diagnose(
        self,
        component,
        error,
        context=None,
        traceback_text=None
    ):

        report = self.failure_analyzer.analyze(
            component,
            error,
            context,
            traceback_text
        )

        self.record_error(
            component,
            error,
            context,
            traceback_text,
            report=report
        )

        return report

    def run_safe(
        self,
        component,
        action,
        *args,
        **kwargs
    ):

        try:

            result = action(
                *args,
                **kwargs
            )

            return True, result

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            report = self.diagnose(
                component,
                error,
                {
                    "operation": getattr(
                        action,
                        "__name__",
                        "unknown"
                    )
                },
                traceback_text
            )

            print(
                f"\n[STABILITY] "
                f"{component} failed."
            )

            self.failure_analyzer.show_report(
                report
            )

            return False, None

    # -------------------------------------------------
    # SUMMARY
    # -------------------------------------------------

    def summary(self):

        total = len(
            self.checks
        )

        passed = sum(
            1
            for item in self.checks
            if item.get("passed")
        )

        return {
            "total_checks": total,
            "passed": passed,
            "failed": total - passed,
            "errors": len(
                self.errors
            ),
        }

    def show(self):

        summary = self.summary()

        print(
            "\n===== XYFUSS STABILITY ====="
        )

        print(
            "Checks:",
            summary["total_checks"]
        )

        print(
            "Passed:",
            summary["passed"]
        )

        print(
            "Failed:",
            summary["failed"]
        )

        print(
            "Recorded errors:",
            summary["errors"]
        )

        point = self.get_recovery_point()

        if point:

            print(
                "\nLast recovery point:"
            )

            print(
                "Snapshot:",
                point.get(
                    "snapshot",
                    ""
                )
            )

            print(
                "Reason:",
                point.get(
                    "reason",
                    ""
                )
            )

    def show_errors(self):

        print(
            "\n===== XYFUSS FAILURE HISTORY ====="
        )

        if not self.errors:

            print(
                "No recorded failures."
            )

            return

        for error in self.errors[-10:]:

            print(
                f"\n[{error.get('time', '')}]"
            )

            print(
                "Component:",
                error.get(
                    "component",
                    "unknown"
                )
            )

            print(
                "Type:",
                error.get(
                    "failure_type",
                    "unknown"
                )
            )

            print(
                "Severity:",
                error.get(
                    "severity",
                    "unknown"
                )
            )

            print(
                "Error:",
                error.get(
                    "error",
                    ""
                )
            )

            print(
                "Recommendation:",
                error.get(
                    "recommendation",
                    ""
                )
            )
