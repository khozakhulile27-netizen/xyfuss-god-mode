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
        "funding_opportunity_intelligence": object(),
        "evidence_engine": object(),
        "audit_log": object(),
        "conversation_gateway": object(),
        "kernel_service_router": object(),
        "conversation_intent_planner": object(),
        "project_workspace_manager": object(),
        "project_intake": object(),
        "multi_file_change_engine": object(),
        "web_app_scaffold_builder": object(),
        "project_verification_engine": object(),
        "project_preview_runtime": object(),
        "isolated_project_runner": object(),
        "evolution_architect": object(),
        "evolution_build_coordinator": object(),
        "coding_work_executor": object(),
        "work_hunter": object(),
        "job_seeker_registry": object(),
        "job_opportunity_bridge": object(),
        "no_matric_opportunity_engine": object(),
        "client_discovery_service": object(),
        "github_repository_reader": object(),
        "remote_repository_analyzer": object(),
        "repository_intelligence": object(),
        "approval_service": object(),
        "audit_log": object(),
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
        self.assertTrue(report["components"]["funding_opportunity_intelligence"])
        self.assertIn("funding_and_partnerships", report["layers"])
        self.assertEqual(
            report["layers"]["funding_and_partnerships"]["status"], "connected"
        )
        self.assertTrue(report["components"]["kernel_service_router"])
        self.assertTrue(report["components"]["conversation_intent_planner"])
        self.assertTrue(report["components"]["project_workspace_manager"])
        self.assertTrue(report["components"]["project_preview_runtime"])
        self.assertTrue(report["components"]["isolated_project_runner"])
        self.assertTrue(report["components"]["evolution_architect"])
        self.assertTrue(report["components"]["evolution_build_coordinator"])
        self.assertTrue(report["components"]["job_seeker_registry"])
        self.assertTrue(report["components"]["job_opportunity_bridge"])
        self.assertTrue(report["components"]["no_matric_opportunity_engine"])
        self.assertTrue(report["components"]["client_discovery_service"])
        self.assertTrue(report["components"]["github_repository_reader"])
        self.assertTrue(report["components"]["remote_repository_analyzer"])
        self.assertIn("remote_repository_and_client_discovery", report["layers"])
        self.assertEqual(report["layers"]["remote_repository_and_client_discovery"]["status"], "connected")
        self.assertIn("employment_and_fair_opportunity", report["layers"])
        self.assertEqual(report["layers"]["employment_and_fair_opportunity"]["status"], "connected")
        self.assertIn("project_build_and_evolution", report["layers"])
        self.assertEqual(report["layers"]["project_build_and_evolution"]["status"], "connected")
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
