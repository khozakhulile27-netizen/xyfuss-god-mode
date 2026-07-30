from datetime import datetime


class IntelligenceEngine:

    def __init__(self, registry):
        self.registry = registry

    def get_service_status(self):

        services = getattr(
            self.registry,
            "services",
            {}
        )

        if not isinstance(services, dict):
            return {}

        return {
            name: service is not None
            for name, service in services.items()
        }

    def get_health_score(self):

        status = self.get_service_status()

        if not status:
            return 0

        online = sum(status.values())
        total = len(status)

        return round(
            (online / total) * 100
        )

    def get_recommendations(self):

        recommendations = []

        status = self.get_service_status()

        missing = [
            name
            for name, online in status.items()
            if not online
        ]

        if missing:

            for service in missing:
                recommendations.append(
                    f"Service unavailable: {service}"
                )

        else:

            recommendations.extend(
                [
                    "Run regular project backups.",
                    "Continue adding automated tests.",
                    "Keep plugin documentation up to date.",
                    "Review the module blueprint regularly.",
                    "Use Guardian to verify important changes.",
                ]
            )

        return recommendations

    def analyze(self):

        status = self.get_service_status()
        score = self.get_health_score()
        recommendations = self.get_recommendations()

        print(
            "\n======================================"
        )

        print(
            "       XYFUSS INTELLIGENCE ENGINE"
        )

        print(
            "======================================"
        )

        print(
            "\nAnalysis Time:"
        )

        print(
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        )

        print(
            "\n===== SERVICE STATUS ====="
        )

        if not status:

            print(
                "No registered services found."
            )

        else:

            for name in sorted(status):

                online = status[name]

                marker = (
                    "✓"
                    if online
                    else "✗"
                )

                state = (
                    "Online"
                    if online
                    else "Missing"
                )

                print(
                    f"{marker} "
                    f"{name:<25} "
                    f"{state}"
                )

        print(
            "\n===== HEALTH SCORE ====="
        )

        print(
            f"System Health: {score}%"
        )

        if score == 100:

            print(
                "Overall Status: EXCELLENT"
            )

        elif score >= 80:

            print(
                "Overall Status: HEALTHY"
            )

        elif score >= 50:

            print(
                "Overall Status: NEEDS ATTENTION"
            )

        else:

            print(
                "Overall Status: CRITICAL"
            )

        print(
            "\n===== RECOMMENDATIONS ====="
        )

        if not recommendations:

            print(
                "No recommendations."
            )

        else:

            for number, recommendation in enumerate(
                recommendations,
                start=1
            ):

                print(
                    f"{number}. "
                    f"{recommendation}"
                )

        print(
            "\nIntelligence analysis complete."
        )

        return {
            "health_score": score,
            "services": status,
            "recommendations": recommendations,
        }
