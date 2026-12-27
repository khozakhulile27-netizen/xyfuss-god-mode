import unittest

from core.system_integration_report import SystemIntegrationReport


class FakeAgentRegistry:
    def list_agents(self):
        return [{"agent_id": "alpha"}, {"agent_id": "beta"}]


class FakeCoordinator:
    def has_handler(self, agent_id):
        return agent_id == "alpha"


class FakeEventBus:
    listeners = {"task.completed": [lambda _: None]}
    global_listeners = []


class FakeServiceRegistry:
    services = {
        "challenge_registry": object(),
        "audit_log": object(),
        "conversation_gateway": object(),
        "kernel_service_router": object(),
        "conversation_intent_planner": object(),
    }


class FakeKernel:
    registry = FakeServiceRegistry()
    agent_registry = FakeAgentRegistry()
    agent_coordinator = FakeCoordinator()
    event_bus = FakeEventBus()
    central_intelligence = object()


class SystemIntegrationReportTests(unittest.TestCase):
    def test_report_counts_shared_components_and_agents(self):
        report = SystemIntegrationReport(FakeKernel()).generate()
        self.assertEqual(report["system"], "XYFUSS-GOD-MODE")
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["agents"]["registered"], 2)
        self.assertEqual(report["agents"]["handlers_active"], 1)
        self.assertEqual(report["agents"]["awaiting_handler"], ["beta"])
        self.assertTrue(report["components"]["conversation_gateway"])
        self.assertTrue(report["components"]["kernel_service_router"])
        self.assertTrue(report["components"]["conversation_intent_planner"])
        self.assertIn("foundation", report["layers"])
        self.assertIn("agent_communication", report["layers"])
        self.assertTrue(report["communication"]["central_dispatch_available"])
        self.assertTrue(report["communication"]["event_bus_available"])
        self.assertTrue(report["owner_approval_required_for_external_actions"])

    def test_missing_kernel_is_rejected(self):
        with self.assertRaises(ValueError):
            SystemIntegrationReport(None)


if __name__ == "__main__":
    unittest.main()
