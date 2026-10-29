import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.lifestory_production_service import LifeStoryProductionService


class TestLifeStoryProductionService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)

        for relative in (
            "core/story_planner.py",
            "core/story_engine.py",
            "core/scene_engine.py",
            "core/production_director.py",
        ):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# test fixture\\n", encoding="utf-8")

        self.service = LifeStoryProductionService(
            project_path=self.root
        )

    def test_health_check_reports_plan_only_and_safe_defaults(self):
        status = self.service.health_check()

        self.assertTrue(status["available"])
        self.assertEqual(status["mode"], "PLAN_ONLY")
        self.assertFalse(status["saving_enabled"])
        self.assertFalse(status["publishing_enabled"])
        self.assertFalse(status["movie_rendering_enabled"])
        self.assertEqual(status["missing_files"], [])

    def test_health_check_reports_missing_components(self):
        (self.root / "core/story_engine.py").unlink()

        status = self.service.health_check()

        self.assertFalse(status["available"])
        self.assertIn("core/story_engine.py", status["missing_files"])

    def test_empty_idea_is_rejected_without_starting_process(self):
        with patch("core.lifestory_production_service.subprocess.run") as run:
            result = self.service.create_production_plan("   ")

        self.assertFalse(result["ok"])
        self.assertIn("idea", result["error"])
        run.assert_not_called()

    def test_empty_genre_is_rejected_without_starting_process(self):
        with patch("core.lifestory_production_service.subprocess.run") as run:
            result = self.service.create_production_plan("A robot story", " ")

        self.assertFalse(result["ok"])
        self.assertIn("genre", result["error"])
        run.assert_not_called()

    def test_successful_plan_response_is_json_safe_and_plan_only(self):
        worker_result = {
            "ok": True,
            "mode": "PLAN_ONLY",
            "character": {"name": "AX-7"},
            "world": {"name": "Neo Tech City"},
            "scenes": [{"title": "Opening"}],
            "production_package": {"title": "Test", "voices": []},
            "media_rendered": False,
            "files_saved": False,
            "published": False,
        }

        completed = subprocess.CompletedProcess(
            args=["python", "-c", "worker"],
            returncode=0,
            stdout=json.dumps(worker_result),
            stderr="",
        )

        with patch(
            "core.lifestory_production_service.subprocess.run",
            return_value=completed,
        ) as run:
            result = self.service.create_production_plan(
                "A robot helps children", "adventure"
            )

        self.assertTrue(result["ok"])
        self.assertEqual(result["character"]["name"], "AX-7")
        self.assertEqual(result["integration"], "xyfuss_lifestory_production_service")
        self.assertFalse(result["saving_enabled"])
        self.assertFalse(result["publishing_enabled"])
        self.assertFalse(result["movie_rendering_enabled"])
        json.dumps(result, allow_nan=False)
        run.assert_called_once()

    def test_nonzero_worker_exit_is_reported_as_failure(self):
        completed = subprocess.CompletedProcess(
            args=["python", "-c", "worker"],
            returncode=1,
            stdout=json.dumps({"ok": True, "error": "worker failed"}),
            stderr="",
        )

        with patch(
            "core.lifestory_production_service.subprocess.run",
            return_value=completed,
        ):
            result = self.service.create_production_plan(
                "A robot helps children", "adventure"
            )

        self.assertFalse(result["ok"])

    def test_invalid_worker_json_is_reported(self):
        completed = subprocess.CompletedProcess(
            args=["python", "-c", "worker"],
            returncode=1,
            stdout="not json",
            stderr="worker error",
        )

        with patch(
            "core.lifestory_production_service.subprocess.run",
            return_value=completed,
        ):
            result = self.service.create_production_plan(
                "A robot helps children", "adventure"
            )

        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "LifeStory returned invalid JSON")


if __name__ == "__main__":
    unittest.main()
