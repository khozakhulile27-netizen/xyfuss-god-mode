from datetime import datetime


class IntelligenceEngine:

    def __init__(self, registry):
        self.registry = registry

    def get_service_status(self):
        services = [
            "event_bus",
            "memory",
            "guardian",
            "project_tracker",
            "backup_manager",
            "notification_service",
            "scheduler",
            "command_center",
            "plugin_manager",
        ]

        status = {}

        for service in services:
            status[service] = self.registry.exists(service)

        return status

    def get_health_score(self):
        status = self.get_service_status()

        if not status:
            return 0

        online = sum(status.values())
        total = len(status)

        return round((online / total) * 100)

    def get_recommendations(self):
        recommendations = []

        status = self.get_service_status()

        if not status.get("backup_manager"):
            recommendations.append(
                "Backup Manager is unavailable. Check recovery protection."
            )

        if not status.get("guardian"):
            recommendations.append(
                "Guardian is unavailable. Check system protection."
            )

        if not status.get("event_bus"):
            recommendations.append(
                "Event Bus is unavailable. Check inter-service communication."
            )

        if not status.get("plugin_manager"):
            recommendations.append(
                "Plugin Manager is unavailable. Plugin loading may be affected."
            )

        if not recommendations:
            recommendations.extend(
                [
                    "Run regular project backups.",
                    "Continue adding automated tests.",
                    "Keep plugin documentation up to date.",
                    "Review the module blueprint regularly.",
                    "Use the Guardian to verify important changes.",
                ]
            )

        return recommendations

    def analyze(self):
        status = self.get_service_status()
        score = self.get_health_score()
        recommendations = self.get_recommendations()

        print("\n======================================")
        print("       XYFUSS INTELLIGENCE ENGINE")
        print("======================================")

        print("\nAnalysis Time:")
        print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        print("\n===== SERVICE STATUS =====")

        for name, online in status.items():
            marker = "✓" if online else "✗"
            state = "Online" if online else "Missing"
            print(f"{marker} {name:<25} {state}")

        print("\n===== HEALTH SCORE =====")
        print(f"System Health: {score}%")

        if score == 100:
            print("Overall Status: EXCELLENT")
        elif score >= 80:
            print("Overall Status: HEALTHY")
        elif score >= 50:
            print("Overall Status: NEEDS ATTENTION")
        else:
            print("Overall Status: CRITICAL")

        print("\n===== RECOMMENDATIONS =====")

        for number, recommendation in enumerate(
            recommendations,
            start=1
        ):
            print(f"{number}. {recommendation}")

        print("\nIntelligence analysis complete.")

        return {
            "health_score": score,
            "services": status,
            "recommendations": recommendations,
        }
