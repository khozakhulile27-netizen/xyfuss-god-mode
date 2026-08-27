import unittest

from core.repository_intelligence import RepositoryIntelligence


class TestRepositoryIntelligence(unittest.TestCase):

    def setUp(self):
        self.engine = RepositoryIntelligence()

    def test_analyze_repository(self):
        result = self.engine.analyze(".")

        self.assertEqual(
            result["engine"],
            "Xyfuss Repository Intelligence",
        )

        self.assertEqual(
            result["version"],
            "1.0",
        )

        self.assertIn(
            "project_understanding",
            result,
        )

        self.assertIn(
            "dependencies",
            result,
        )

        self.assertIn(
            "architecture",
            result,
        )

        self.assertIn(
            "classifications",
            result,
        )

        self.assertIn(
            "entry_points",
            result,
        )

        self.assertIn(
            "connectivity",
            result,
        )

        self.assertIn(
            "investigation_priorities",
            result,
        )

    def test_status_after_analysis(self):
        self.engine.analyze(".")

        status = self.engine.status()

        self.assertTrue(
            status["analyzed"]
        )

        self.assertIn(
            "internal_dependencies",
            status,
        )

        self.assertIn(
            "external_dependencies",
            status,
        )

        self.assertIn(
            "entry_points",
            status,
        )

    def test_explain_code(self):
        result = self.engine.explain_code(
            "core/repair_engine.py",
            ".",
        )

        self.assertEqual(
            result["engine"],
            "Xyfuss Repository Intelligence",
        )

        self.assertEqual(
            result["operation"],
            "code_explanation",
        )

        self.assertEqual(
            result["explanation"]["file"],
            "core/repair_engine.py",
        )

        self.assertTrue(
            result["explanation"]["syntax_valid"]
        )

        self.assertIn(
            "classes",
            result["explanation"],
        )

        self.assertIn(
            "functions",
            result["explanation"],
        )

        self.assertIn(
            "imports",
            result["explanation"],
        )

    def test_change_impact_analysis(self):
        result = self.engine.analyze_change_impact(
            "core/repair_engine.py",
            ".",
        )

        self.assertEqual(
            result["engine"],
            "Xyfuss Repository Intelligence",
        )

        self.assertEqual(
            result["operation"],
            "change_impact_analysis",
        )

        self.assertEqual(
            result["target"]["file"],
            "core/repair_engine.py",
        )

        self.assertEqual(
            result["target"]["module"],
            "core.repair_engine",
        )

        self.assertIn(
            "direct_dependents",
            result["impact"],
        )

        self.assertIn(
            "impacted_modules",
            result["impact"],
        )

        self.assertIn(
            "risk",
            result["impact"],
        )

        self.assertGreaterEqual(
            result["impact"]["direct_dependent_count"],
            1,
        )


if __name__ == "__main__":
    unittest.main()
