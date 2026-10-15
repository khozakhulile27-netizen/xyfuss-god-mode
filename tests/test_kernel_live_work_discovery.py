import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock

from core.kernel import XyfussKernel


class FakeConfiguration:
    def __init__(self, searxng_enabled=False):
        self.searxng_enabled = searxng_enabled

    def get(self, key, default=None):
        if key == "searxng_enabled":
            return self.searxng_enabled
        return default


class TestKernelLiveWorkDiscovery(unittest.TestCase):
    def setUp(self):
        self.kernel = XyfussKernel.__new__(XyfussKernel)
        self.kernel.configuration = FakeConfiguration(
            searxng_enabled=False
        )
        self.kernel.work_opportunity_discovery_coordinator = Mock()

    def test_disabled_searxng_uses_arbeitnow_fallback(self):
        report = {
            "status": "completed",
            "searched_count": 2,
            "accepted_count": 1,
            "rejected_count": 1,
            "investigated_count": 1,
            "failure_count": 0,
            "investigations": [],
            "failures": [],
        }
        self.kernel.work_opportunity_discovery_coordinator.discover.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        self.assertIs(result, report)
        self.kernel.work_opportunity_discovery_coordinator.discover.assert_called_once_with(
            "remote freelance data cleaning Python data quality spreadsheet jobs South Africa",
            provider="arbeitnow",
            max_results=5,
        )
        message = output.getvalue().lower()
        self.assertIn("using arbeitnow", message)
        self.assertIn(
            "no applications were submitted",
            message,
        )
        self.assertIn(
            "no jobs were accepted automatically",
            message,
        )

    def test_enabled_search_returns_coordinator_report(self):
        self.kernel.configuration = FakeConfiguration(
            searxng_enabled=True
        )
        report = {
            "status": "completed",
            "searched_count": 2,
            "accepted_count": 1,
            "rejected_count": 1,
            "investigated_count": 1,
            "failure_count": 0,
            "investigations": [],
            "failures": [],
        }
        self.kernel.work_opportunity_discovery_coordinator.discover.return_value = report

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.kernel.discover_live_work_leads()

        self.assertIs(result, report)
        self.kernel.work_opportunity_discovery_coordinator.discover.assert_called_once()
        self.assertIn("Discovery status: completed", output.getvalue())


if __name__ == "__main__":
    unittest.main()
