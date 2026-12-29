import unittest

from core.specialist_agents import CodingEngineeringAgent


class FakeRemoteAnalyzer:
    def __init__(self, failure=None):
        self.call = None
        self.failure = failure

    def analyze(self, repository, branch=None):
        self.call = (repository, branch)
        if self.failure:
            raise RuntimeError(self.failure)
        return {
            "repository": repository,
            "branch": branch,
            "commit_sha": "a" * 40,
            "tree_sha": "b" * 40,
            "analysis": {
                "project": {"name": "remote"},
                "scan": {"python_files": 1, "test_files": 1},
                "architecture": {"core": ["core/a.py"]},
                "dependencies": {"internal_count": 2, "external_count": 3},
                "entry_points": [],
                "investigation_priorities": ["Trace the entry path."],
            },
            "coverage": {"downloaded_files": 2, "skipped_files": [], "read_failures": []},
            "source_files": [{"path": "core/a.py", "blob_sha": "c" * 40}],
            "read_only": True,
            "code_executed": False,
            "snapshot_lifecycle": "temporary_directory_removed_after_analysis",
        }


class FakeLocalIntelligence:
    def analyze(self, project_path):
        raise AssertionError("Remote requests must not silently analyse the local directory.")


class TestCodingAgentRemoteRepository(unittest.TestCase):
    def test_explicit_remote_context_uses_remote_analyzer_and_reports_commit(self):
        remote = FakeRemoteAnalyzer()
        agent = CodingEngineeringAgent(FakeLocalIntelligence(), remote)

        findings, sources, limitations, risks = agent.analyse(
            "Understand this repository",
            {"repository": "acme/repo", "branch": "main"},
        )

        self.assertEqual(remote.call, ("acme/repo", "main"))
        self.assertEqual(findings[0]["status"], "analysis_completed")
        self.assertEqual(findings[0]["remote_snapshot"]["commit_sha"], "a" * 40)
        self.assertFalse(findings[0]["remote_snapshot"]["code_executed"])
        self.assertTrue(any("bounded" in item.lower() for item in limitations))
        self.assertEqual(sources, [])
        self.assertEqual(risks, [])

    def test_remote_failure_is_reported_without_local_fallback(self):
        remote = FakeRemoteAnalyzer("remote source unavailable")
        agent = CodingEngineeringAgent(FakeLocalIntelligence(), remote)

        findings, sources, limitations, risks = agent.analyse(
            "Understand this repository",
            {"repository": "acme/repo", "branch": "main"},
        )

        self.assertEqual(findings[0]["status"], "analysis_failed")
        self.assertIn("remote source unavailable", findings[0]["error"])
        self.assertEqual(sources, [])
        self.assertTrue(limitations)
        self.assertEqual(risks, [])


if __name__ == "__main__":
    unittest.main()
