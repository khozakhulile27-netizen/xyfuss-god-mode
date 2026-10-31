"""Controlled, copy-only photo import from Xyfuss into LifeStory AI."""

import json
import subprocess
import sys
from pathlib import Path


class LifeStoryPhotoImportService:
    """Import only confirmed Gallery selections into LifeStory."""

    def __init__(self, project_path=None, shared_storage=None, timeout_seconds=60):
        self.project_path = Path(
            project_path or (Path.home() / "lifestory-ai")
        ).expanduser().resolve()
        self.shared_storage = Path(
            shared_storage or (Path.home() / "storage" / "shared")
        ).expanduser().resolve()
        self.timeout_seconds = max(1, int(timeout_seconds))

    def import_selected_photos(
        self,
        manifest_path="data/lifestory_selected_photos.json",
        confirmed=False,
    ):
        if not confirmed:
            return {
                "ok": False,
                "error": "Explicit confirmation is required before importing.",
            }

        manifest_file = Path(manifest_path).expanduser()
        if not manifest_file.is_absolute():
            manifest_file = Path.cwd() / manifest_file

        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            return {
                "ok": False,
                "error": f"Could not read photo selection: {type(error).__name__}",
            }

        if (
            not isinstance(manifest, dict)
            or manifest.get("version") != 1
            or manifest.get("mode") != "SELECTION_ONLY"
            or manifest.get("originals_modified") is not False
            or not isinstance(manifest.get("images"), list)
            or not manifest["images"]
        ):
            return {"ok": False, "error": "Photo selection manifest is invalid."}

        allowed_roots = [
            (self.shared_storage / name).resolve()
            for name in ("DCIM", "Pictures")
        ]
        selected_paths = []

        for image in manifest["images"]:
            if not isinstance(image, dict) or not isinstance(image.get("path"), str):
                return {"ok": False, "error": "A selected image entry is invalid."}

            source = Path(image["path"]).expanduser()

            if source.is_symlink() or not source.is_file():
                return {"ok": False, "error": "A selected photo is missing or unsafe."}

            try:
                resolved = source.resolve(strict=True)
                if not any(resolved.is_relative_to(root) for root in allowed_roots):
                    return {
                        "ok": False,
                        "error": "A selected photo is outside DCIM and Pictures.",
                    }
            except (OSError, RuntimeError):
                return {"ok": False, "error": "A selected photo path could not be verified."}

            if resolved.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                return {"ok": False, "error": "A selected photo has an unsupported format."}

            selected_paths.append(str(resolved))

        if not self.project_path.is_dir() or not (
            self.project_path / "core" / "asset_manager.py"
        ).is_file():
            return {"ok": False, "error": "LifeStory photo importer is unavailable."}

        worker = r"""
import json
import sys
import traceback

try:
    from core.asset_manager import AssetManager

    request = json.load(sys.stdin)
    result = AssetManager().import_gallery_photos(request["paths"])
    print(json.dumps({"ok": True, "result": result}, allow_nan=False))
except Exception as exc:
    print(json.dumps({
        "ok": False,
        "error": type(exc).__name__ + ": " + str(exc),
        "traceback": traceback.format_exc()[-2000:],
    }))
    sys.exit(1)
"""

        try:
            completed = subprocess.run(
                [sys.executable, "-c", worker],
                cwd=str(self.project_path),
                input=json.dumps({"paths": selected_paths}),
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "LifeStory photo import timed out."}
        except OSError as error:
            return {"ok": False, "error": f"Could not start LifeStory: {error}"}

        try:
            result = json.loads(completed.stdout)
        except (json.JSONDecodeError, TypeError):
            return {
                "ok": False,
                "error": "LifeStory returned invalid import data.",
                "stderr": completed.stderr[-2000:],
            }

        if completed.returncode != 0:
            result["ok"] = False

        if result.get("ok"):
            result["integration"] = "xyfuss_lifestory_photo_import"
            result["originals_modified"] = False

        return result
