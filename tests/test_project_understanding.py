import unittest

from core.project_understanding import ProjectUnderstandingEngine


class TestProjectUnderstanding(unittest.TestCase):

    def setUp(self):
        self.engine = ProjectUnderstandingEngine()

    def test_understand_project(self):
        result = self.engine.understand(".")

        self.assertEqual(
            result["engine"],
            "Xyfuss Project Understanding Engine",
        )

        self.assertEqual(
            result["version"],
            "1.0",
        )

        self.assertIn(
            "project",
            result,
        )

        self.assertIn(
            "project_scan",
            result,
        )

        self.assertIn(
            "components",
            result,
        )

        self.assertIn(
            "relationships",
            result,
        )

        self.assertIn(
            "files",
            result,
        )

        self.assertIn(
            "signals",
            result,
        )

        self.assertIn(
            "next_investigations",
            result,
        )

        self.assertTrue(
            result["files"]["python"]
        )

        self.assertTrue(
            result["components"]
        )

        status = self.engine.status()

        self.assertTrue(
            status["understood"]
        )

        self.assertGreater(
            status["components"],
            0,
        )


if __name__ == "__main__":
    unittest.main()
