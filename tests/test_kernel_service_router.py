import unittest

from core.kernel_service_router import KernelServiceRouter


class FakeMemory:
    status_state = "READY"
    records = [{"content": "private memory must not leak"}]


class FakeTaskManager:
    tasks = [
        {"task": "private task title", "status": "pending"},
        {"task": "another private task", "status": "completed"},
    ]


class FakeChallengeRegistry:
    def list(self):
        return [
            {"title": "Private challenge title", "status": "joined"},
            {"title": "Another challenge", "status": "submitted"},
        ]


class FakeRegistry:
    def get(self, name):
        return {
            "memory": FakeMemory(),
            "task_manager": FakeTaskManager(),
            "challenge_registry": FakeChallengeRegistry(),
        }.get(name)


class KernelServiceRouterTests(unittest.TestCase):
    def test_routes_relevant_request_to_read_only_service_summaries(self):
        router = KernelServiceRouter(FakeRegistry())
        result = router.inspect_request("Please check my tasks and memory.")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["groups"]["memory"]["memory"]["record_count"], 1)
        self.assertEqual(result["groups"]["tasks"]["task_manager"]["total"], 2)
        self.assertEqual(
            result["groups"]["tasks"]["task_manager"]["by_status"],
            {"pending": 1, "completed": 1},
        )
        self.assertNotIn("private task title", str(result))
        self.assertNotIn("private memory must not leak", str(result))

    def test_challenge_routing_returns_counts_not_private_titles(self):
        router = KernelServiceRouter(FakeRegistry())
        result = router.inspect_request("Which hackathons and competitions are registered?")

        challenges = result["groups"]["challenges"]["challenge_registry"]
        self.assertEqual(challenges["total"], 2)
        self.assertEqual(challenges["by_status"], {"joined": 1, "submitted": 1})
        self.assertNotIn("Private challenge title", str(result))

    def test_empty_request_does_not_inspect_services(self):
        router = KernelServiceRouter(FakeRegistry())
        self.assertEqual(router.inspect_request(" ")["status"], "skipped")


class FakeFundingIntelligence:
    def status(self):
        return {
            "version": 1,
            "status": "ready",
            "mode": "structured_assessment_only",
            "discovery_enabled": False,
            "source_verification_enabled": False,
            "application_submission_enabled": False,
            "external_actions_enabled": False,
        }


class FakeWorkHunter:
    def status(self):
        return {"version": "1.0", "candidate_count": 3, "mode": "discovery_only"}


class FakeJobSeekerRegistry:
    def status(self):
        return {
            "version": "1.0",
            "status": "ready",
            "job_seeker_count": 2,
            "active_consent_count": 1,
            "application_count": 4,
            "placement_count": 0,
            "external_actions_enabled": False,
        }


class FakeJobOpportunityBridge:
    def status(self):
        return {
            "version": "1.0",
            "status": "ready",
            "external_actions_enabled": False,
            "vacancy_verification_claimed": False,
            "no_matric_assessment_integrated": False,
        }


class FakeNoMatricEngine:
    def status(self):
        return {
            "version": "1.0",
            "status": "ready",
            "purpose": "fair_opportunity_assessment",
            "mode": "standalone_assessment",
            "work_hunter_integration_enabled": False,
            "external_actions_enabled": False,
        }


class ExtendedRegistry(FakeRegistry):
    def get(self, name):
        return {
            "funding_opportunity_intelligence": FakeFundingIntelligence(),
            "evidence_engine": type("Evidence", (), {"status": lambda self: {
                "records": 0, "verification_counts": {}, "outcome_counts": {}
            }})(),
            "work_hunter": FakeWorkHunter(),
            "job_seeker_registry": FakeJobSeekerRegistry(),
            "job_opportunity_bridge": FakeJobOpportunityBridge(),
            "no_matric_opportunity_engine": FakeNoMatricEngine(),
        }.get(name) or super().get(name)


def test_funding_requests_route_to_assessment_status_without_claiming_discovery():
    router = KernelServiceRouter(ExtendedRegistry())
    result = router.inspect_request("Review funding grants and seed fund eligibility.")
    funding = result["groups"]["funding"]["funding_opportunity_intelligence"]

    assert funding["status"] == "ready"
    assert funding["mode"] == "structured_assessment_only"
    assert funding["discovery_enabled"] is False
    assert funding["source_verification_enabled"] is False
    assert funding["application_submission_enabled"] is False
    assert "opportunities" not in result["groups"]


def test_employment_requests_route_to_private_aggregate_status_only():
    router = KernelServiceRouter(ExtendedRegistry())
    result = router.inspect_request(
        "Find jobs for people without matric and track job applications."
    )
    employment = result["groups"]["employment"]

    assert employment["job_seeker_registry"]["job_seeker_count"] == 2
    assert employment["job_seeker_registry"]["active_consent_count"] == 1
    assert employment["job_opportunity_bridge"]["vacancy_verification_claimed"] is False
    assert employment["no_matric_opportunity_engine"]["purpose"] == "fair_opportunity_assessment"
    assert employment["no_matric_opportunity_engine"]["work_hunter_integration_enabled"] is False
    assert employment["job_opportunity_bridge"]["no_matric_assessment_integrated"] is False
    assert "email" not in str(result).lower()


class FakeShopifyChannel:
    def status(self):
        return {
            "version": 1,
            "provider": "shopify",
            "mode": "read_only",
            "configured": False,
            "connected": False,
            "shop_domain": "private-shop.myshopify.com",
            "api_version": "2026-10",
            "write_operations_enabled": False,
            "protected_customer_data_required": True,
            "protected_customer_data_level": 1,
            "order_history_window_days": 60,
        }


class CommerceRegistry(FakeRegistry):
    def get(self, name):
        return {"shopify_commerce_channel": FakeShopifyChannel()}.get(name) or super().get(name)


def test_restore_requests_do_not_false_route_to_commerce():
    router = KernelServiceRouter(CommerceRegistry())
    result = router.inspect_request("Restore my project backup.")
    assert "commerce" not in result["groups"]
    assert "projects" in result["groups"]


def test_commerce_routing_reports_shopify_read_only_configuration_without_private_domain():
    router = KernelServiceRouter(CommerceRegistry())
    result = router.inspect_request("Check the Shopify store and product catalog.")
    shopify = result["groups"]["commerce"]["shopify_commerce_channel"]

    assert shopify["provider"] == "shopify"
    assert shopify["mode"] == "read_only"
    assert shopify["configured"] is False
    assert shopify["connected"] is False
    assert shopify["write_operations_enabled"] is False
    assert "shop_domain" not in shopify
    assert "private-shop.myshopify.com" not in str(result)


if __name__ == "__main__":
    unittest.main()
