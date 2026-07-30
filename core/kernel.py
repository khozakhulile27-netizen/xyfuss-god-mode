from core.service_registry import ServiceRegistry
from core.event_bus import EventBus
from core.memory import Memory
from core.project_tracker import ProjectTracker
from core.guardian import Guardian
from core.backup_manager import BackupManager
from core.notification_service import NotificationService
from core.scheduler import Scheduler
from core.plugin_manager import PluginManager
from core.command_center import CommandCenter
from core.intelligence_engine import IntelligenceEngine


class XyfussKernel:

    def __init__(self):

        print("\n===================================")
        print("     STARTING XYFUSS KERNEL")
        print("===================================\n")

        # Central service directory
        self.registry = ServiceRegistry()
        print("✓ Service Registry")

        # Core communication
        self.event_bus = EventBus()
        self.registry.register("event_bus", self.event_bus)

        # Core services
        self.memory = Memory()
        self.registry.register("memory", self.memory)

        self.guardian = Guardian()
        self.registry.register("guardian", self.guardian)

        self.tracker = ProjectTracker()
        self.registry.register("project_tracker", self.tracker)

        self.backup = BackupManager()
        self.registry.register("backup_manager", self.backup)

        self.notifications = NotificationService()
        self.registry.register(
            "notification_service",
            self.notifications
        )

        self.scheduler = Scheduler()
        self.registry.register("scheduler", self.scheduler)

        # User command interface
        self.command_center = CommandCenter()
        self.registry.register(
            "command_center",
            self.command_center
        )

        # Plugin system
        self.plugin_manager = PluginManager()
        self.registry.register(
            "plugin_manager",
            self.plugin_manager
        )

        # Intelligence Engine
        self.intelligence = IntelligenceEngine(
            self.registry
        )
        self.registry.register(
            "intelligence_engine",
            self.intelligence
        )

        # Built-in commands
        self.command_center.register(
            "analyze",
            self.analyze,
            "Analyze Xyfuss system health"
        )

        self.command_center.register(
            "kernel status",
            self.status,
            "Show kernel and service status"
        )

        self.command_center.register(
            "services",
            self.services,
            "List registered Xyfuss services"
        )

        print("\nAll core services started successfully.")

    def boot(self):

        print("\n========== BOOT SEQUENCE ==========")

        print("Loading plugins...")

        self.plugin_manager.load_plugins(
            self.command_center
        )

        print("\nRegistering commands...")
        self.command_center.help()

        print("\nKernel online.")
        print("System Ready.")

    def status(self):

        print("\n========== KERNEL STATUS ==========")

        print("Kernel               : Online")
        print("Service Registry     : Online")
        print("Event Bus            : Online")
        print("Memory               : Online")
        print("Guardian             : Online")
        print("Project Tracker      : Online")
        print("Backup Manager       : Online")
        print("Notification Service : Online")
        print("Scheduler            : Online")
        print("Command Center       : Online")
        print("Plugin Manager       : Online")
        print("Intelligence Engine  : Online")

    def services(self):

        self.registry.list_services()

    def analyze(self):

        return self.intelligence.analyze()

    def get_service(self, name):

        return self.registry.get(name)

    def exists(self, name):

        return self.registry.exists(name)
