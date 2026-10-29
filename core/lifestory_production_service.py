"""Controlled, plan-only production interface for LifeStory AI."""

import json
import subprocess
import sys
from pathlib import Path


class LifeStoryProductionService:
    """Run LifeStory planning in an isolated process without saving or publishing."""

    def __init__(self, project_path=None, timeout_seconds=60):
        self.project_path = Path(
            project_path or (Path.home() / "lifestory-ai")
        ).expanduser().resolve()
        self.timeout_seconds = max(1, int(timeout_seconds))

    def health_check(self):
        required = (
            "core/story_planner.py",
            "core/story_engine.py",
            "core/scene_engine.py",
            "core/production_director.py",
        )
        missing = [
            name for name in required
            if not (self.project_path / name).is_file()
        ]
        return {
            "service": self.__class__.__name__,
            "available": self.project_path.is_dir() and not missing,
            "project_path": str(self.project_path),
            "missing_files": missing,
            "mode": "PLAN_ONLY",
            "saving_enabled": False,
            "publishing_enabled": False,
            "movie_rendering_enabled": False,
        }

    def create_production_plan(self, idea, genre="adventure"):
        """Return a JSON-safe plan; never save or publish content."""
        if not isinstance(idea, str) or not idea.strip():
            return {"ok": False, "error": "idea must be a non-empty string"}

        if not isinstance(genre, str) or not genre.strip():
            return {"ok": False, "error": "genre must be a non-empty string"}

        health = self.health_check()
        if not health["available"]:
            return {
                "ok": False,
                "error": "LifeStory components are missing",
                "health": health,
            }

        worker = r"""
import json
import sys
import traceback

def to_plain(value, depth=0):
    if depth > 20:
        raise ValueError("Production data exceeds maximum nesting depth")
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {
            str(key): to_plain(item, depth + 1)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [to_plain(item, depth + 1) for item in value]
    if hasattr(value, "__dict__"):
        return to_plain(vars(value), depth + 1)
    return str(value)

try:
    from core.story_planner import create_story_plan
    from core.story_engine import create_episode
    from core.scene_engine import create_scenes
    from core.production_director import ProductionDirector

    request = json.load(sys.stdin)
    idea = request["idea"]
    genre = request["genre"]

    plan = create_story_plan(idea, genre)
    character = plan["character"]
    world = plan["world"]
    episode = create_episode(
        character, world, idea, plan["event"], plan["knowledge"]
    )
    scenes = create_scenes(character, world, idea, plan["event"])
    package = ProductionDirector().create_production_package(
        request["title"], character, scenes
    )

    result = {
        "ok": True,
        "mode": "PLAN_ONLY",
        "title": request["title"],
        "genre": genre,
        "idea": idea,
        "character": to_plain(character),
        "world": to_plain(world),
        "event": to_plain(plan["event"]),
        "continuity": to_plain(plan.get("continuity")),
        "episode": to_plain(episode),
        "scenes": to_plain(scenes),
        "production_package": to_plain(package),
        "media_rendered": False,
        "files_saved": False,
        "published": False,
    }
    encoded = json.dumps(result, ensure_ascii=False, allow_nan=False)
    print(encoded)
except Exception as exc:
    print(json.dumps({
        "ok": False,
        "error": type(exc).__name__ + ": " + str(exc),
        "traceback": traceback.format_exc()[-4000:],
    }))
    sys.exit(1)
"""

        request = {
            "idea": idea.strip(),
            "genre": genre.strip(),
            "title": "Xyfuss LifeStory Production Plan",
        }

        try:
            completed = subprocess.run(
                [sys.executable, "-c", worker],
                cwd=str(self.project_path),
                input=json.dumps(request),
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "error": "LifeStory planning timed out",
                "timeout_seconds": self.timeout_seconds,
            }
        except OSError as exc:
            return {"ok": False, "error": f"Could not start LifeStory: {exc}"}

        try:
            result = json.loads(completed.stdout)
        except (json.JSONDecodeError, TypeError):
            return {
                "ok": False,
                "error": "LifeStory returned invalid JSON",
                "return_code": completed.returncode,
                "stderr": completed.stderr[-2000:],
                "stdout": completed.stdout[-2000:],
            }

        if completed.returncode != 0:
            result["ok"] = False

        if result.get("ok"):
            result["integration"] = "xyfuss_lifestory_production_service"
            result["saving_enabled"] = False
            result["publishing_enabled"] = False
            result["movie_rendering_enabled"] = False

        return result
