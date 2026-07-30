import os
from datetime import datetime


class MaintenanceMonitor:

    REQUIRED_DATA_FILES = [
        "data/audit_log.json",
        "data/events.json",
        "data/modules.json",
        "data/integrity.json",
        "data/capabilities.json",
        "data/stability.json",
    ]

    OPTIONAL_DATA_FILES = [
        "data/impact.json",
        "data/revenue.json",
    ]

    def __init__(
        self,
        stability_manager=None,
        recovery_manager=None,
        registry=None,
    ):
        self.stability = stability_manager
        self.recovery = recovery_manager
        self.registry = registry

    # -------------------------------------------------
    # SERVICES
    # -------------------------------------------------

    def set_services(
        self,
        stability_manager=None,
        recovery_manager=None,
        registry=None,
    ):

        if stability_manager is not None:
            self.stability = stability_manager

        if recovery_manager is not None:
            self.recovery = recovery_manager

        if registry is not None:
            self.registry = registry

    # -------------------------------------------------
    # SERVICE HEALTH
    # -------------------------------------------------

    def check_services(self):

        if self.registry is None:
            return {
                "healthy": False,
                "issue": "Service Registry unavailable.",
                "missing": [],
            }

        services = getattr(
            self.registry,
            "services",
            {}
        )

        if not isinstance(services, dict):

            return {
                "healthy": False,
                "issue": "Service Registry is invalid.",
                "missing": [],
            }

        missing = [
            name
            for name, service in services.items()
            if service is None
        ]

        return {
            "healthy": not missing,
            "missing": missing,
        }

    # -------------------------------------------------
    # STABILITY
    # -------------------------------------------------

    def check_stability(self):

        if self.stability is None:
            return {
                "healthy": False,
                "issue": "Stability Manager unavailable.",
                "checks": 0,
                "passed": 0,
                "failed": 0,
                "errors": 0,
            }

        summary = self.stability.summary()

        return {
            "healthy": (
                summary["failed"] == 0
                and summary["errors"] == 0
            ),
            "checks": summary["total_checks"],
            "passed": summary["passed"],
            "failed": summary["failed"],
            "errors": summary["errors"],
        }

    # -------------------------------------------------
    # RECOVERY
    # -------------------------------------------------

    def check_recovery(self):

        if self.recovery is None:
            return {
                "ready": False,
                "issue": "Recovery Manager unavailable.",
                "snapshot": None,
            }

        return self.recovery.recovery_readiness()

    # -------------------------------------------------
    # DATA FILES
    # -------------------------------------------------

    def check_data_files(self):

        missing_required = [
            path
            for path in self.REQUIRED_DATA_FILES
            if not os.path.exists(path)
        ]

        missing_optional = [
            path
            for path in self.OPTIONAL_DATA_FILES
            if not os.path.exists(path)
        ]

        return {
            "healthy": not missing_required,
            "missing_required": missing_required,
            "missing_optional": missing_optional,
        }

    # -------------------------------------------------
    # RECOMMENDATIONS
    # -------------------------------------------------

    def recommendations(self):

        recommendations = []

        services = self.check_services()

        if not services.get("healthy", False):

            recommendations.append(
                "Investigate unavailable services before "
                "starting new work."
            )

        stability = self.check_stability()

        if stability.get("errors", 0) > 0:

            recommendations.append(
                "Review recent failure history and "
                "diagnostic reports."
            )

        if stability.get("failed", 0) > 0:

            recommendations.append(
                "Resolve failed stability checks "
                "before promoting new changes."
            )

        recovery = self.check_recovery()

        if not recovery.get("ready", False):

            recommendations.append(
                "Create and verify a recovery point "
                "before making important changes."
            )

        data = self.check_data_files()

        if not data.get("healthy", False):

            recommendations.append(
                "Investigate missing required data files."
            )

        if data.get("missing_optional"):

            recommendations.append(
                "Optional data sources are not yet "
                "initialized; this is normal until used."
            )

        if not recommendations:

            recommendations.extend(
                [
                    "System is stable.",
                    "Keep regular verified recovery points.",
                    "Run automated tests before major changes.",
                    "Review failure history periodically.",
                    "Promote only verified changes.",
                ]
            )

        return recommendations

    # -------------------------------------------------
    # FULL INSPECTION
    # -------------------------------------------------

    def inspect(self):

        return {
            "time": datetime.now().isoformat(),
            "services": self.check_services(),
            "stability": self.check_stability(),
            "recovery": self.check_recovery(),
            "data": self.check_data_files(),
            "recommendations": self.recommendations(),
        }

    # -------------------------------------------------
    # SHOW
    # -------------------------------------------------

    def show(self):

        report = self.inspect()

        print(
            "\n===== XYFUSS MAINTENANCE ====="
        )

        print(
            "Time:",
            report["time"]
        )

        services = report["services"]

        print(
            "Services:",
            "HEALTHY"
            if services.get("healthy")
            else "ATTENTION REQUIRED"
        )

        stability = report["stability"]

        print(
            "Stability:",
            "HEALTHY"
            if stability.get("healthy")
            else "ATTENTION REQUIRED"
        )

        recovery = report["recovery"]

        print(
            "Recovery:",
            "READY"
            if recovery.get("ready")
            else "NOT READY"
        )

        data = report["data"]

        print(
            "Required data:",
            "HEALTHY"
            if data.get("healthy")
            else "ATTENTION REQUIRED"
        )

        if data.get("missing_optional"):

            print(
                "Optional data not initialized:",
                ", ".join(
                    data["missing_optional"]
                )
            )

        print(
            "\n===== RECOMMENDATIONS ====="
        )

        for number, item in enumerate(
            report["recommendations"],
            start=1
        ):

            print(
                f"{number}. {item}"
            )

        return report
