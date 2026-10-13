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

    def test_disabled_search_stops_before_coordinator_call(self):
        output = io.StringIO()

        with redirect_stdout(output):
            self.kernel.discover_live_work_leads()

        self.kernel.work_opportunity_discovery_coordinator.discover.assert_not_called()

        message = output.getvalue().lower()
        self.assertIn("searxng is disabled", message)
        self.assertIn("no network request was made", message)
        self.assertIn("no application or job acceptance was attempted", message)


if __name__ == "__main__":
    unittest.main()
