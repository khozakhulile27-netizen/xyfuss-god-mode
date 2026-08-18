"""
=========================================================
XYFUSS FILE ANALYZER
=========================================================

Layer 2 of the Xyfuss Developer Workspace.

Purpose
-------
Analyze an individual project file and convert it into
structured information that later Xyfuss intelligence
layers can understand.

The File Analyzer does NOT modify files.

Pipeline position
-----------------
Project Scanner
       ↓
File Analyzer
       ↓
Code Structure Understanding
       ↓
Dependency Analysis
       ↓
Reasoning / Verification
"""

import ast
import hashlib
import json
import os
from datetime import datetime


class FileAnalyzer:

    def __init__(self):
        self.last_analysis = None

    # =================================================
    # FILE TYPE
    # =================================================

    def detect_type(self, file_path):

        name = file_path.lower()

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

        return "other"

    # =================================================
    # HASH
    # =================================================

    def calculate_hash(self, file_path):

        digest = hashlib.sha256()

        with open(
            file_path,
            "rb"
        ) as file:

            for chunk in iter(
                lambda: file.read(65536),
                b""
            ):
                digest.update(chunk)

        return digest.hexdigest()

    # =================================================
    # PYTHON ANALYSIS
    # =================================================

    def analyze_python(self, source):

        result = {
            "syntax_valid": True,
            "syntax_error": None,
            "imports": [],
            "classes": [],
            "functions": [],
            "async_functions": [],
            "variables": [],
            "control_structures": {
                "if": 0,
                "for": 0,
                "while": 0,
                "try": 0,
                "with": 0,
            },
        }

        try:
            tree = ast.parse(source)

        except SyntaxError as error:

            result["syntax_valid"] = False

            result["syntax_error"] = {
                "line": error.lineno,
                "column": error.offset,
                "message": error.msg,
            }

            return result

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):

                for alias in node.names:
                    result["imports"].append(
                        alias.name
                    )

            elif isinstance(node, ast.ImportFrom):

                module = node.module or ""

                result["imports"].append(
                    module
                )

            elif isinstance(node, ast.ClassDef):

                result["classes"].append(
                    node.name
                )

            elif isinstance(node, ast.FunctionDef):

                result["functions"].append(
                    node.name
                )

            elif isinstance(node, ast.AsyncFunctionDef):

                result["async_functions"].append(
                    node.name
                )

            elif isinstance(node, ast.Assign):

                for target in node.targets:

                    if isinstance(
                        target,
                        ast.Name
                    ):
                        result["variables"].append(
                            target.id
                        )

            elif isinstance(node, ast.If):

                result["control_structures"]["if"] += 1

            elif isinstance(node, ast.For):

                result["control_structures"]["for"] += 1

            elif isinstance(node, ast.While):

                result["control_structures"]["while"] += 1

            elif isinstance(node, ast.Try):

                result["control_structures"]["try"] += 1

            elif isinstance(node, ast.With):

                result["control_structures"]["with"] += 1

        result["imports"] = sorted(
            set(result["imports"])
        )

        result["classes"] = sorted(
            set(result["classes"])
        )

        result["functions"] = sorted(
            set(result["functions"])
        )

        result["async_functions"] = sorted(
            set(result["async_functions"])
        )

        result["variables"] = sorted(
            set(result["variables"])
        )

        return result

    # =================================================
    # GENERAL ANALYSIS
    # =================================================

    def analyze(self, file_path):

        file_path = os.path.abspath(
            file_path
        )

        if not os.path.isfile(file_path):
            raise ValueError(
                f"File does not exist: {file_path}"
            )

        file_type = self.detect_type(
            file_path
        )

        size = os.path.getsize(
            file_path
        )

        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="replace"
        ) as file:

            source = file.read()

        lines = source.splitlines()

        result = {
            "analyzer": "Xyfuss File Analyzer",
            "version": "1.0",
            "timestamp": datetime.now().isoformat(),

            "file": {
                "path": file_path,
                "name": os.path.basename(file_path),
                "type": file_type,
                "size": size,
                "sha256": self.calculate_hash(
                    file_path
                ),
            },

            "statistics": {
                "lines": len(lines),
                "characters": len(source),
                "non_empty_lines": sum(
                    1
                    for line in lines
                    if line.strip()
                ),
            },

            "analysis": {},
        }

        if file_type == "python":

            result["analysis"] = self.analyze_python(
                source
            )

        else:

            result["analysis"] = {
                "message": (
                    "Structural analysis for this "
                    "file type is not implemented yet."
                )
            }

        self.last_analysis = result

        return result

    # =================================================
    # SAVE REPORT
    # =================================================

    def save_report(
        self,
        result,
        output_path="data/file_analysis.json"
    ):

        folder = os.path.dirname(
            output_path
        )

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

        if self.last_analysis is None:

            return {
                "analyzed": False
            }

        return {
            "analyzed": True,
            "file": self.last_analysis[
                "file"
            ]["path"],
            "type": self.last_analysis[
                "file"
            ]["type"],
            "lines": self.last_analysis[
                "statistics"
            ]["lines"],
        }
