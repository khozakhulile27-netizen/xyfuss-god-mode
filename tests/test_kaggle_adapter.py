import subprocess
import tempfile
import unittest
from pathlib import Path

from core.kaggle_adapter import KaggleAdapter, KaggleAdapterError


class KaggleAdapterTests(unittest.TestCase):
    def fake_run(self, calls, returncode=0, stdout="Kaggle CLI version 2.2.6"):
        def run(command, **kwargs):
            calls.append((command, kwargs))
            return subprocess.CompletedProcess(command, returncode, stdout, "")
        return run

    def test_status_does_not_read_or_log_credentials(self):
        adapter = KaggleAdapter(executable="kaggle", environ={"KAGGLE_API_TOKEN": "secret"})
        status = adapter.status()
        self.assertTrue(status["cli_available"])
        self.assertFalse(status["credential_values_read"])
        self.assertFalse(status["credential_values_logged"])

    def test_version_uses_shell_false_and_inherited_environment(self):
        calls = []
        adapter = KaggleAdapter(executable="kaggle", run=self.fake_run(calls),
                                environ={"KAGGLE_API_TOKEN": "private"})
        result = adapter.version()
        self.assertTrue(result["success"])
        self.assertEqual(calls[0][0], ["kaggle", "--version"])
        self.assertFalse(calls[0][1]["shell"])
        self.assertEqual(calls[0][1]["env"]["KAGGLE_API_TOKEN"], "private")

    def test_kernel_status_validates_reference(self):
        calls = []
        adapter = KaggleAdapter(executable="kaggle", run=self.fake_run(calls))
        adapter.kernel_status("owner/notebook")
        self.assertEqual(calls[0][0], ["kaggle", "kernels", "status", "owner/notebook"])
        with self.assertRaises(ValueError):
            adapter.kernel_status("../notebook")

    def test_push_requires_explicit_approval(self):
        adapter = KaggleAdapter(executable="kaggle")
        with self.assertRaises(PermissionError):
            adapter.push_kernel(".", approved=False)

    def test_push_requires_kernel_metadata_and_notebook(self):
        adapter = KaggleAdapter(executable="kaggle")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                adapter.push_kernel(directory, approved=True)

    def test_missing_cli_is_reported_safely(self):
        adapter = KaggleAdapter(executable=None)
        adapter.executable = None
        with self.assertRaises(KaggleAdapterError):
            adapter.version()


if __name__ == "__main__":
    unittest.main()
