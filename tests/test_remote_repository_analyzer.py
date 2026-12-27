import os
import unittest

from core.remote_repository_analyzer import RemoteRepositoryAnalyzer


class FakeReader:
    def discover(self, repository, branch=None):
        return {
            "repository": repository, "branch": branch or "main",
            "commit_sha": "a" * 40, "tree_sha": "b" * 40,
            "files": [
                {"path": "core/example.py", "size": 20},
                {"path": "README.md", "size": 10},
            ],
            "skipped_files": [], "truncated": False,
        }

    def read_file(self, repository, path, ref):
        return {
            "content": "class Example:\n    pass\n" if path.endswith(".py") else "# Example\n",
            "blob_sha": "c" * 40, "source_url": "https://github.com/acme/repo/blob/main/" + path,
        }


class FakeIntelligence:
    def __init__(self):
        self.snapshot_path = None

    def analyze(self, project_path):
        self.snapshot_path = project_path
        with open(os.path.join(project_path, "core", "example.py"), encoding="utf-8") as handle:
            assert "class Example" in handle.read()
        return {
            "project": {"name": "snapshot"},
            "scan": {"python_files": 1},
            "architecture": {"core": ["core/example.py"]},
            "dependencies": {"internal_count": 0, "external_count": 0},
            "entry_points": [],
            "investigation_priorities": [],
        }


class TestRemoteRepositoryAnalyzer(unittest.TestCase):
    def test_rejects_unsafe_repository_paths_before_materialising(self):
        class UnsafeReader(FakeReader):
            def discover(self, repository, branch=None):
                result = super().discover(repository, branch)
                result["files"].append({"path": "../../outside.py", "size": 10})
                return result

            def read_file(self, repository, path, ref):
                if path == "../../outside.py":
                    raise AssertionError("Unsafe path must never be read")
                return super().read_file(repository, path, ref)

        result = RemoteRepositoryAnalyzer(
            UnsafeReader(), FakeIntelligence()
        ).analyze("acme/repo", branch="main")
        self.assertTrue(any(
            item["reason"] == "ValueError"
            for item in result["coverage"]["read_failures"]
        ))

    def test_analyses_commit_pinned_temporary_snapshot_and_cleans_it(self):
        intelligence = FakeIntelligence()
        analyzer = RemoteRepositoryAnalyzer(FakeReader(), intelligence)

        result = analyzer.analyze("acme/repo", branch="main")

        self.assertEqual(result["commit_sha"], "a" * 40)
        self.assertEqual(result["analysis"]["scan"]["python_files"], 1)
        self.assertEqual(result["coverage"]["downloaded_files"], 2)
        self.assertTrue(result["read_only"])
        self.assertFalse(result["code_executed"])
        self.assertFalse(os.path.exists(intelligence.snapshot_path))
        self.assertEqual(result["snapshot_lifecycle"], "temporary_directory_removed_after_analysis")


if __name__ == "__main__":
    unittest.main()
