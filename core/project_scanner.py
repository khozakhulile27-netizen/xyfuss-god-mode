"""
=========================================================
XYFUSS PROJECT SCANNER
=========================================================

Purpose
-------
Scan a software project and build a structured map of it.

The scanner does not modify the project.

It discovers:
- files
- directories
- file types
- Python modules
- configuration files
- documentation
- test files
- data files
- important project metadata

Design principle:
Observe first. Understand second. Modify only later.
"""

import json
import os
from datetime import datetime


class ProjectScanner:

    def __init__(self):
        self.last_scan = None

    # =================================================
    # FILE CLASSIFICATION
    # =================================================

    def classify_file(self, filename):

        name = filename.lower()

        if name.endswith(".py"):
            return "python"

        if name.endswith((".json", ".yaml", ".yml", ".toml", ".ini")):
            return "configuration"

        if name.endswith((".md", ".txt", ".rst")):
            return "documentation"

        if name.endswith((".csv", ".tsv")):
            return "data"

        if name.endswith((".sh", ".bash")):
            return "shell"

        if name.endswith((".js", ".ts")):
            return "javascript"

        if name.endswith((".html", ".css")):
            return "web"

        if name.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
            return "image"

        if name.endswith((".mp3", ".wav", ".ogg", ".flac")):
            return "audio"

        if name.endswith((".mp4", ".avi", ".mov", ".mkv")):
            return "video"

        return "other"

    # =================================================
    # SCAN PROJECT
    # =================================================

    def scan(self, project_path="."):

        project_path = os.path.abspath(project_path)

        if not os.path.isdir(project_path):
            raise ValueError(
                f"Project path does not exist: {project_path}"
            )

        files = []
        directories = []

        extension_counts = {}
        type_counts = {}

        python_modules = []
        test_files = []
        documentation_files = []
        configuration_files = []

        ignored_directories = {
            ".git",
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            "node_modules",
            "venv",
            ".venv",
            "env",
        }

        for root, dirs, filenames in os.walk(project_path):

            dirs[:] = [
                directory
                for directory in dirs
                if directory not in ignored_directories
            ]

            relative_root = os.path.relpath(
                root,
                project_path
            )

            if relative_root == ".":
                relative_root = ""

            if relative_root:
                directories.append(relative_root)

            for filename in sorted(filenames):

                full_path = os.path.join(
                    root,
                    filename
                )

                relative_path = os.path.relpath(
                    full_path,
                    project_path
                )

                file_type = self.classify_file(filename)

                files.append({
                    "path": relative_path,
                    "type": file_type,
                    "size": os.path.getsize(full_path),
                })

                type_counts[file_type] = (
                    type_counts.get(file_type, 0) + 1
                )

                extension = os.path.splitext(
                    filename
                )[1].lower()

                extension_counts[extension or "[none]"] = (
                    extension_counts.get(
                        extension or "[none]",
                        0
                    ) + 1
                )

                if file_type == "python":
                    python_modules.append(relative_path)

                if (
                    filename.startswith("test_")
                    or filename.endswith("_test.py")
                ):
                    test_files.append(relative_path)

                if file_type == "documentation":
                    documentation_files.append(relative_path)

                if file_type == "configuration":
                    configuration_files.append(relative_path)

        result = {
            "scanner": "Xyfuss Project Scanner",
            "version": "1.0",
            "timestamp": datetime.now().isoformat(),
            "project_path": project_path,

            "summary": {
                "files": len(files),
                "directories": len(directories),
                "python_modules": len(python_modules),
                "test_files": len(test_files),
                "documentation_files": len(documentation_files),
                "configuration_files": len(configuration_files),
            },

            "file_types": type_counts,
            "extensions": extension_counts,

            "python_modules": sorted(python_modules),
            "test_files": sorted(test_files),
            "documentation_files": sorted(
                documentation_files
            ),
            "configuration_files": sorted(
                configuration_files
            ),

            "directories": sorted(directories),
            "files": files,
        }

        self.last_scan = result

        return result

    # =================================================
    # SAVE REPORT
    # =================================================

    def save_report(
        self,
        result,
        output_path="data/project_scan.json"
    ):

        folder = os.path.dirname(output_path)

        if folder:
            os.makedirs(
                folder,
                exist_ok=True
            )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                indent=4
            )

        return output_path

    # =================================================
    # STATUS
    # =================================================

    def status(self):

        if self.last_scan is None:
            return {
                "scanned": False,
                "files": 0,
                "directories": 0,
            }

        return {
            "scanned": True,
            "timestamp": self.last_scan["timestamp"],
            "project_path": self.last_scan["project_path"],
            "files": self.last_scan["summary"]["files"],
            "directories": self.last_scan["summary"]["directories"],
            "python_modules": self.last_scan["summary"][
                "python_modules"
            ],
        }
