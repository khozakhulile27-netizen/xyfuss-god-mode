import unittest

from core.work_opportunity_discovery_coordinator import (
    WorkOpportunityDiscoveryCoordinator,
)


class FakeProvider:
    def __init__(self, name):
        self.name = name
        self.queries = []

    def search(self, query, **kwargs):
        self.queries.append((query, kwargs))
        return []


class FakeURLDiscovery:
    def search(self, provider, query, **kwargs):
        results = provider.search(query, **kwargs)
        return {
            "accepted": results,
            "rejected": [],
            "accepted_count": len(results),
            "rejected_count": 0,
        }


class FakeWorkDiscovery:
    pass


class WorkOpportunityDiscoveryCoordinatorTests(unittest.TestCase):

    def make_coordinator(self):
        searxng = FakeProvider("searxng")
        freelancer = FakeProvider("freelancer")

        coordinator = WorkOpportunityDiscoveryCoordinator(
            search_provider=searxng,
            search_providers={
                "searxng": searxng,
                "freelancer": freelancer,
            },
            url_discovery=FakeURLDiscovery(),
            work_discovery=FakeWorkDiscovery(),
        )

        return coordinator, searxng, freelancer

    def test_existing_default_provider_behavior_is_preserved(self):
        coordinator, searxng, freelancer = self.make_coordinator()

        result = coordinator.discover("python")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(searxng.queries), 1)
        self.assertEqual(searxng.queries[0][0], "python")
        self.assertEqual(len(freelancer.queries), 0)

    def test_named_provider_uses_same_discovery_pipeline(self):
        coordinator, searxng, freelancer = self.make_coordinator()

        result = coordinator.discover(
            "python data",
            provider="freelancer",
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(searxng.queries), 0)
        self.assertEqual(len(freelancer.queries), 1)
        self.assertEqual(
            freelancer.queries[0][0],
            "python data",
        )

    def test_unknown_provider_is_rejected(self):
        coordinator, _, _ = self.make_coordinator()

        with self.assertRaisesRegex(
            ValueError,
            "Unknown search provider: missing",
        ):
            coordinator.discover(
                "python",
                provider="missing",
            )

    def test_status_reports_registered_providers(self):
        coordinator, _, _ = self.make_coordinator()

        providers = coordinator.status()["providers"]

        self.assertEqual(
            providers,
            ["default", "freelancer", "searxng"],
        )


if __name__ == "__main__":
    unittest.main()
