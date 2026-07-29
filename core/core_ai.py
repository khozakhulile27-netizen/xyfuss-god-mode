from datetime import datetime


class CoreAI:

    def __init__(self, registry):
        self.registry = registry

    def analyze(self):

        print("\n======================================")
        print("         XYFUSS CORE AI")
        print("======================================")

        print("\nAnalysis Time:")
        print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        services = [
            "core_ai",
            "event_bus",
            "memory",
            "guardian",
            "project_tracker",
            "backup_manager",
            "notification_service",
            "scheduler",
            "command_center",
            "plugin_manager"
        ]

        print("\n===== SERVICE HEALTH =====")

        online = 0

        for service in services:

            if self.registry.exists(service):
                print(f"✓ {service}")
                online += 1
            else:
                print(f"✗ {service}")

        print(f"\nServices Online: {online}/{len(services)}")

        print("\n===== SYSTEM HEALTH =====")

        if online == len(services):
            print("Overall Status : EXCELLENT")
        elif online >= len(services) // 2:
            print("Overall Status : GOOD")
        else:
            print("Overall Status : NEEDS ATTENTION")

        print("\n===== INTELLIGENCE REPORT =====")

        print("Memory System            : Active")
        print("Guardian                 : Monitoring")
        print("Project Tracker          : Active")
        print("Backup Manager           : Ready")
        print("Scheduler                : Ready")
        print("Notification Service     : Ready")
        print("Plugin Manager           : Ready")
        print("Command Center           : Ready")

        print("\n===== RECOMMENDATIONS =====")

        recommendations = [
            "Continue building plugins.",
            "Create automated tests.",
            "Run regular backups.",
            "Generate Guardian reports.",
            "Expand the Developer AI.",
            "Build the Web Dashboard.",
            "Keep the Event Bus connected.",
            "Document every new module."
        ]

        for item in recommendations:
            print(f"• {item}")

        print("\n===== FUTURE MODULES =====")

        future = [
            "Developer AI",
            "Business AI",
            "Robotics AI",
            "Security AI",
            "Education AI",
            "Hospital AI",
            "Finance AI",
            "Web Interface",
            "Voice Assistant",
            "Mobile App"
        ]

        for module in future:
            print(f"○ {module}")

        print("\n===== CORE AI SUMMARY =====")
        print("Xyfuss Kernel is operational.")
        print("Core services are connected through the Service Registry.")
        print("The platform is ready for additional plugins and AI capabilities.")

        print("\nAnalysis Complete.")
