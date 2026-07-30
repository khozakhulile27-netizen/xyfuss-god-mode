import json
import os
import traceback
from datetime import datetime


class StabilityManager:

    def __init__(
        self,
        report_path="data/stability.json"
    ):
        self.report_path = report_path
        self.errors = []
        self.checks = []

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

            if isinstance(data, dict):

                self.errors = data.get(
                    "errors",
                    []
                )

                self.checks = data.get(
                    "checks",
                    []
                )

        except (
            OSError,
            json.JSONDecodeError
        ):

            self.errors = []
            self.checks = []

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
            "errors": self.errors,
            "checks": self.checks,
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
    # RECORD CHECK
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

    # -------------------------------------------------
    # RECORD ERROR
    # -------------------------------------------------

    def record_error(
        self,
        component,
        error,
        context=None
    ):

        entry = {
            "time": datetime.now().isoformat(),
            "component": component,
            "error": str(error),
            "context": context,
            "traceback": traceback.format_exc(),
        }

        self.errors.append(
            entry
        )

        self.save()

        return entry

    # -------------------------------------------------
    # SERVICE CHECK
    # -------------------------------------------------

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
                "Service registry is unavailable."
            )

        passed = True
        missing = []

        for name, service in services.items():

            if service is None:

                passed = False
                missing.append(
                    name
                )

        details = (
            "All registered services are available."
            if passed
            else (
                "Missing services: "
                + ", ".join(missing)
            )
        )

        return self.record_check(
            "services",
            passed,
            details
        )

    # -------------------------------------------------
    # FILE CHECK
    # -------------------------------------------------

    def check_file(
        self,
        path
    ):

        passed = (
            os.path.exists(path)
            and os.path.isfile(path)
        )

        details = (
            "File exists."
            if passed
            else "File is missing."
        )

        return self.record_check(
            f"file:{path}",
            passed,
            details
        )

    # -------------------------------------------------
    # JSON CHECK
    # -------------------------------------------------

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
    # CORE PREFLIGHT
    # -------------------------------------------------

    def preflight(
        self,
        registry
    ):

        results = []

        results.append(
            self.check_services(
                registry
            )
        )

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

        failed = total - passed

        return {
            "total_checks": total,
            "passed": passed,
            "failed": failed,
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

        if summary["failed"]:

            print(
                "\nRecent failed checks:"
            )

            for item in self.checks[-10:]:

                if not item.get("passed"):

                    print(
                        "-",
                        item.get(
                            "name",
                            "unknown"
                        ),
                        ":",
                        item.get(
                            "details",
                            ""
                        )
                    )

    # -------------------------------------------------
    # SAFE ACTION WRAPPER
    # -------------------------------------------------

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

            self.record_error(
                component,
                error
            )

            print(
                f"[STABILITY] {component} failed: "
                f"{error}"
            )

            return False, None
