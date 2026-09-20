import tempfile
import unittest
from pathlib import Path

from core.runtime_path_policy import RuntimePathPolicy


class TestRuntimePathPolicy(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "runtime_workspace"
        self.workspace.mkdir()

        self.policy = RuntimePathPolicy(
            workspace_path=self.workspace
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_path_inside_workspace_is_allowed(self):
        path = self.workspace / "job" / "input.csv"

        self.assertTrue(
            self.policy.is_allowed(path)
        )

    def test_path_outside_workspace_is_rejected(self):
        path = Path(self.temp_dir.name) / "outside.csv"

        self.assertFalse(
            self.policy.is_allowed(path)
        )

    def test_parent_traversal_is_rejected(self):
        path = self.workspace / "job" / ".." / ".." / "outside.csv"

        self.assertFalse(
            self.policy.is_allowed(path)
        )

    def test_validate_returns_resolved_path_inside_workspace(self):
        path = self.workspace / "job" / "input.csv"

        resolved = self.policy.validate(
            path,
            role="input",
        )

        self.assertEqual(
            resolved,
            str(path.resolve()),
        )

    def test_validate_rejects_outside_path(self):
        path = Path(self.temp_dir.name) / "outside.csv"

        with self.assertRaisesRegex(
            ValueError,
            "Runtime output must remain inside the runtime workspace.",
        ):
            self.policy.validate(
                path,
                role="output",
            )


if __name__ == "__main__":
    unittest.main()
