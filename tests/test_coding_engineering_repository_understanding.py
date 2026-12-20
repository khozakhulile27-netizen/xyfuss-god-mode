import unittest

from core.specialist_agents import CodingEngineeringAgent


class FakeRepositoryIntelligence:
    def __init__(self):
        self.called_with = None

    def analyze(self, project_path):
        self.called_with = project_path
        return {
            "project": {"name": "xyfuss-god-mode", "path": project_path},
            "scan": {"python_files": 169, "test_files": 110},
            "architecture": {"core": ["core/a.py", "core/b.py"], "tests": ["tests/test_a.py"]},
            "dependencies": {"internal_count": 12, "external_count": 8},
            "entry_points": [{"path": "xyfuss.py", "score": 5}],
            "investigation_priorities": ["Trace execution paths."],
        }


class TestCodingEngineeringRepositoryUnderstanding(unittest.TestCase):
    def test_repository_question_uses_existing_intelligence_engine(self):
        engine = FakeRepositoryIntelligence()
        agent = CodingEngineeringAgent(repository_intelligence=engine)

        findings, sources, limitations, risks = agent.analyse(
            "Understand this repository and map its architecture",
            {"project_path": "/workspace/xyfuss"},
        )

        self.assertEqual(engine.called_with, "/workspace/xyfuss")
        self.assertEqual(findings[0]["operation"], "repository_understanding")
        self.assertEqual(findings[0]["status"], "analysis_completed")
        self.assertEqual(findings[0]["architecture_groups"], {"core": 2, "tests": 1})
        self.assertEqual(findings[0]["dependency_counts"]["internal"], 12)
        self.assertIn("no repository code was executed", " ".join(limitations).lower())
        self.assertEqual(sources, [])
        self.assertEqual(risks, [])

    def test_repository_analysis_failure_is_reported_without_execution(self):
        class BrokenEngine:
            def analyze(self, project_path):
                raise RuntimeError("scanner unavailable")

        agent = CodingEngineeringAgent(repository_intelligence=BrokenEngine())
        findings, _, limitations, _ = agent.analyse(
            "Understand XYFUSS",
            {},
        )

        self.assertEqual(findings[0]["status"], "analysis_failed")
        self.assertIn("scanner unavailable", findings[0]["error"])
        self.assertTrue(limitations)


if __name__ == "__main__":
    unittest.main()
