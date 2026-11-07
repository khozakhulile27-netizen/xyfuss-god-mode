"""End-to-end smoke test for the real Xyfuss kernel startup path."""

import io
from contextlib import redirect_stdout

from core.kernel import XyfussKernel


def test_kernel_constructs_and_boots_with_isolated_storage(monkeypatch, tmp_path):
    """Exercise the actual kernel wiring without touching user project data."""
    monkeypatch.chdir(tmp_path)

    with redirect_stdout(io.StringIO()):
        kernel = XyfussKernel()
        assert kernel.boot() is True

    assert kernel.registry.exists("command_center")
    assert kernel.registry.exists("work_opportunity_discovery_coordinator")
    assert kernel.registry.exists("work_lifecycle_coordinator")
    assert kernel.registry.exists("work_execution_coordinator")
    assert "work discover" in kernel.command_center.commands
    assert "work mission execute" in kernel.command_center.commands
