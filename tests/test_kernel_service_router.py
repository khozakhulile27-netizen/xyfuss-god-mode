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


if __name__ == "__main__":
    unittest.main()
