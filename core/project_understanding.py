"""
=========================================================
XYFUSS PROJECT UNDERSTANDING ENGINE
=========================================================

Purpose
-------
Combine project scanning, file analysis, and code structure
into a higher-level understanding of a software project.

Pipeline
--------
Project
   ↓
ProjectScanner
   ↓
FileAnalyzer
   ↓
CodeStructureEngine
   ↓
ProjectUnderstandingEngine

Design principle
----------------
Observe first.
Understand second.
Modify only after verification.
"""

import os
from datetime import datetime

from core.project_scanner import ProjectScanner
from core.file_analyzer import FileAnalyzer
from core.code_structure import CodeStructureEngine


class ProjectUnderstandingEngine:

    def __init__(
        self,
        project_scanner=None,
        file_analyzer=None,
        code_structure=None,
    ):
        self.project_scanner = (
            project_scanner
            or ProjectScanner()
        )

        self.file_analyzer = (
            file_analyzer
            or FileAnalyzer()
        )

        self.code_structure = (
            code_structure
            or CodeStructureEngine()
        )

        self.last_understanding = None

    # =================================================
    # UNDERSTAND PROJECT
    # =================================================

    def understand(self, project_path="."):

        project_path = os.path.abspath(project_path)

        if not os.path.isdir(project_path):
            raise ValueError(
                f"Project path does not exist: {project_path}"
            )

        # -------------------------------------------------
        # LAYER 1 — PROJECT SCAN
        # -------------------------------------------------

        scan = self.project_scanner.scan(
            project_path
        )

        # -------------------------------------------------
        # LAYER 2 — SELECT IMPORTANT FILES
        # -------------------------------------------------

        python_files = scan.get(
            "python_modules",
            []
        )

        configuration_files = scan.get(
            "configuration_files",
            []
        )

        documentation_files = scan.get(
            "documentation_files",
            []
        )

        # -------------------------------------------------
        # LAYER 3 — ANALYZE PYTHON FILES
        # -------------------------------------------------

        analyzed_files = []

        for relative_path in python_files:

            full_path = os.path.join(
                project_path,
                relative_path
            )

            try:

                analysis = self.file_analyzer.analyze(
                    full_path
                )

                analyzed_files.append(
                    analysis
                )

            except (
                OSError,
                ValueError,
                SyntaxError
            ):

                # One bad file should not destroy
                # the entire project understanding.
                continue

        # -------------------------------------------------
        # LAYER 4 — CODE STRUCTURE
        # -------------------------------------------------

        structures = []

        for relative_path in python_files:

            full_path = os.path.join(
                project_path,
                relative_path
            )

            try:

                structure = self.code_structure.analyze(
                    full_path
                )

                structures.append(
                    structure
                )

            except (
                OSError,
                ValueError,
                SyntaxError
            ):

                continue

        # -------------------------------------------------
        # LAYER 5 — PROJECT COMPONENT MAP
        # -------------------------------------------------

        components = []

        for structure in structures:

            file_path = structure.get(
                "file",
                ""
            )

            summary = structure.get(
                "summary",
                {}
            )

            classes = structure.get(
                "classes",
                []
            )

            functions = structure.get(
                "functions",
                []
            )

            components.append({
                "file": file_path,
                "classes": [
                    item.get("name")
                    for item in classes
                ],
                "functions": [
                    item.get("name")
                    for item in functions
                ],
                "summary": summary,
            })

        # -------------------------------------------------
        # LAYER 6 — IMPORT RELATIONSHIPS
        # -------------------------------------------------

        import_relationships = []

        for structure in structures:

            source = structure.get(
                "file",
                ""
            )

            for item in structure.get(
                "imports",
                []
            ):

                import_relationships.append({
                    "source": source,
                    "import": item,
                })

        # -------------------------------------------------
        # LAYER 7 — BASIC PROJECT SIGNALS
        # -------------------------------------------------

        signals = []

        if not python_files:
            signals.append(
                "No Python modules detected."
            )

        if not configuration_files:
            signals.append(
                "No configuration files detected."
            )

        if not documentation_files:
            signals.append(
                "No documentation files detected."
            )

        if not scan.get(
            "test_files"
        ):
            signals.append(
                "No test files detected."
            )

        if len(python_files) > 100:
            signals.append(
                "Large Python codebase detected."
            )

        # -------------------------------------------------
        # LAYER 8 — PROJECT UNDERSTANDING
        # -------------------------------------------------

        understanding = {

            "engine": (
                "Xyfuss Project Understanding Engine"
            ),

            "version": "1.0",

            "timestamp": datetime.now().isoformat(),

            "project": {
                "path": project_path,
                "name": os.path.basename(
                    project_path
                ),
            },

            "project_scan": scan.get(
                "summary",
                {}
            ),

            "components": components,

            "relationships": {
                "imports": import_relationships,
            },

            "files": {
                "python": python_files,
                "configuration": configuration_files,
                "documentation": documentation_files,
            },

            "signals": signals,

            "next_investigations": [
                "Analyze repository dependencies.",
                "Map architecture between components.",
                "Identify important entry points.",
                "Identify project tests.",
                "Detect missing or weak components.",
            ],
        }

        self.last_understanding = understanding

        return understanding

    # =================================================
    # STATUS
    # =================================================

    def status(self):

        if self.last_understanding is None:

            return {
                "understood": False,
                "project": None,
            }

        return {
            "understood": True,
            "project": self.last_understanding[
                "project"
            ],
            "components": len(
                self.last_understanding[
                    "components"
                ]
            ),
            "relationships": len(
                self.last_understanding[
                    "relationships"
                ][
                    "imports"
                ]
            ),
            "signals": len(
                self.last_understanding[
                    "signals"
                ]
            ),
        }
