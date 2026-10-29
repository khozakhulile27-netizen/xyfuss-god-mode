"""Read-only discovery bridge between Xyfuss and LifeStory AI."""

import ast
from pathlib import Path


class LifeStoryBridge:
    """Discover LifeStory AI capabilities without executing its code."""

    REQUIRED_FILES = (
        "main.py",
        "core/story_engine.py",
        "core/scene_engine.py",
        "core/creative_pipeline.py",
        "core/production_director.py",
        "core/production_manager.py",
        "config/cinematic_production.py",
    )

    def __init__(self, project_path=None):
        default_path = Path.home() / "lifestory-ai"
        self.project_path = Path(project_path or default_path).expanduser()

    def inspect(self):
        """Return a structured report of files and declared Python interfaces."""
        root = self.project_path

        report = {
            "service": "lifestory_bridge",
            "mode": "READ_ONLY",
            "project_path": str(root),
            "available": root.is_dir(),
            "missing_files": [],
            "components": {},
            "interfaces": {},
            "errors": [],
        }

        if not root.is_dir():
            report["errors"].append("LifeStory AI project directory was not found.")
            return report

        for relative_path in self.REQUIRED_FILES:
            file_path = root / relative_path
            report["components"][relative_path] = file_path.is_file()
            if not file_path.is_file():
                report["missing_files"].append(relative_path)

        python_root = root / "core"
        if python_root.is_dir():
            for file_path in sorted(python_root.glob("*.py")):
                try:
                    source = file_path.read_text(encoding="utf-8")
                    tree = ast.parse(source, filename=str(file_path))
                    declared = []

                    for node in tree.body:
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            declared.append({
                                "type": "function",
                                "name": node.name,
                            })
                        elif isinstance(node, ast.ClassDef):
                            declared.append({
                                "type": "class",
                                "name": node.name,
                                "methods": [
                                    item.name
                                    for item in node.body
                                    if isinstance(
                                        item,
                                        (ast.FunctionDef, ast.AsyncFunctionDef),
                                    )
                                ],
                            })

                    if declared:
                        report["interfaces"][str(file_path.relative_to(root))] = (
                            declared
                        )
                except (OSError, UnicodeError, SyntaxError) as error:
                    report["errors"].append(
                        f"{file_path.name}: {type(error).__name__}: {error}"
                    )

        report["status"] = (
            "DISCOVERED_WITH_WARNINGS"
            if report["missing_files"] or report["errors"]
            else "DISCOVERY_COMPLETE"
        )
        return report

    def health_check(self):
        """Provide a concise status without starting movie production."""
        report = self.inspect()
        return {
            "service": self.__class__.__name__,
            "available": report["available"],
            "status": report.get("status", "UNAVAILABLE"),
            "missing_files": report["missing_files"],
            "error_count": len(report["errors"]),
            "mode": "READ_ONLY",
        }
