import tempfile
import unittest
from pathlib import Path

from core.evolution_architect import EvolutionArchitect


class FakeRepositoryIntelligence:
    def analyze(self, project_path):
        return {
            "scan": {"python_modules": 4, "test_files": 1},
            "architecture": {"core": ["core/app.py"]},
            "entry_points": [{"path": "app.py"}],
        }


class EvolutionArchitectTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "core").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "core" / "app.py").write_text("def run():\n    return True\n")
        (self.root / "tests" / "test_app.py").write_text("def test_run():\n    assert True\n")
        self.architect = EvolutionArchitect(
            self.root,
            repository_intelligence=FakeRepositoryIntelligence(),
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_assessment_reports_repository_snapshot_and_gaps(self):
        report = self.architect.assess()
        self.assertEqual(report["engine"], "XYFUSS Evolution Architect")
        self.assertEqual(report["repository_snapshot"]["python_files"], 4)
        ids = {item["id"] for item in report["recommendations"]}
        self.assertIn("continuous-verification", ids)
        self.assertIn("license-clarity", ids)
        self.assertIn("capability-benchmark", ids)

    def test_existing_test_and_ci_files_are_not_reported_as_missing(self):
        (self.root / ".github" / "workflows").mkdir(parents=True)
        (self.root / ".github" / "workflows" / "ci.yml").write_text("name: CI\n")
        (self.root / "LICENSE").write_text("Example licence text\n")
        report = self.architect.assess()
        ids = {item["id"] for item in report["recommendations"]}
        self.assertNotIn("continuous-verification", ids)
        self.assertNotIn("license-clarity", ids)
        self.assertNotIn("test-foundation", ids)

    def test_build_plan_is_plan_only_and_preserves_safety_boundaries(self):
        report = self.architect.assess()
        recommendation_id = report["recommendations"][0]["id"]
        plan = self.architect.prepare_build_plan(recommendation_id)
        self.assertEqual(plan["execution_status"], "PLAN_ONLY")
        self.assertEqual(plan["files_modified"], [])
        self.assertIn("merging into the protected/default branch",
                      plan["approval_required_for"])

    def test_unknown_recommendation_is_rejected(self):
        self.architect.assess()
        with self.assertRaises(ValueError):
            self.architect.prepare_build_plan("not-a-real-gap")

    def test_missing_project_is_rejected(self):
        architect = EvolutionArchitect(self.root / "missing")
        with self.assertRaises(ValueError):
            architect.assess()


if __name__ == "__main__":
    unittest.main()
