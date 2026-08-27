"""
=========================================================
XYFUSS REPOSITORY INTELLIGENCE
=========================================================

Purpose
-------
Understand how a software repository is connected.

This layer builds on:
- ProjectScanner
- FileAnalyzer
- CodeStructureEngine
- ProjectUnderstandingEngine

It does not modify the repository.

It discovers:
- internal dependencies
- external dependencies
- dependency relationships
- architecture groups
- important entry points
- highly connected modules
- isolated modules
- investigation priorities

Design principle
----------------
Understand the system before attempting to change it.
"""

import os
from collections import Counter, defaultdict

from core.project_scanner import ProjectScanner
from core.file_analyzer import FileAnalyzer
from core.code_structure import CodeStructureEngine
from core.project_understanding import ProjectUnderstandingEngine


class RepositoryIntelligence:

    def __init__(self):
        self.scanner = ProjectScanner()
        self.file_analyzer = FileAnalyzer()
        self.structure_engine = CodeStructureEngine()
        self.project_understanding = ProjectUnderstandingEngine()

        self.last_analysis = None

    # =================================================
    # MODULE NAME HELPERS
    # =================================================

    @staticmethod
    def _module_name(path):
        """
        Convert a Python file path into a probable module name.
        """

        path = path.replace(os.sep, "/")

        if path.endswith(".py"):
            path = path[:-3]

        if path.endswith("/__init__"):
            path = path[:-9]

        return path.replace("/", ".")

    @staticmethod
    def _normalise_module(module):
        return str(module).strip().lstrip(".")

    # =================================================
    # COMPONENT CLASSIFICATION
    # =================================================

    def _classify_component(self, relative_path):
        """
        Classify a repository Python component without changing
        the existing dependency or project-understanding analysis.
        """

        normalised = relative_path.replace(os.sep, "/")

        if (
            normalised.startswith("backups/")
            or normalised.startswith("xyfuss_backup")
            or normalised.endswith("_backup.py")
        ):
            return "backup"

        if normalised.startswith("tests/"):
            return "test"

        if normalised.startswith("core/"):
            return "production_core"

        if normalised.startswith("backend/"):
            return "production_backend"

        if normalised.startswith("ai/"):
            return "production_ai"

        if normalised.startswith("modules/"):
            return "production_module"

        if normalised.startswith("tasks/"):
            return "production_task"

        if normalised.startswith("knowledge/"):
            return "production_knowledge"

        if "/" not in normalised and normalised.endswith(".py"):
            if normalised in {
                "xyfuss.py",
                "xyfuss_kernel.py",
            }:
                return "production_entry"

            return "production_root"

        return "other"

    # =================================================
    # DEPENDENCY ANALYSIS
    # =================================================

    def _build_module_index(self, python_modules):
        """
        Build indexes allowing imports to be matched against
        repository Python modules.
        """

        index = {}

        for path in python_modules:
            module = self._module_name(path)
            index[module] = path

        return index

    def _resolve_internal_import(
        self,
        imported_module,
        module_index,
    ):
        """
        Determine whether an import points to another module
        inside the repository.
        """

        imported_module = self._normalise_module(
            imported_module
        )

        if imported_module in module_index:
            return module_index[imported_module]

        # Try progressively shorter module paths.
        parts = imported_module.split(".")

        for end in range(len(parts) - 1, 0, -1):
            candidate = ".".join(parts[:end])

            if candidate in module_index:
                return module_index[candidate]

        return None

    def _dependency_graph(
        self,
        project_path,
        python_modules,
    ):
        """
        Build internal and external dependency relationships.
        """

        module_index = self._build_module_index(
            python_modules
        )

        internal = []
        external = []

        incoming = Counter()
        outgoing = Counter()

        for relative_path in python_modules:

            full_path = os.path.join(
                project_path,
                relative_path
            )

            try:
                analysis = self.file_analyzer.analyze(
                    full_path
                )
            except Exception as exc:
                external.append({
                    "source": relative_path,
                    "module": None,
                    "error": str(exc),
                })
                continue

            source_module = self._module_name(
                relative_path
            )

            for item in analysis["analysis"].get(
                "imports",
                []
            ):

                if isinstance(item, dict):
                    imported_module = item.get(
                        "module",
                        ""
                    )
                elif isinstance(item, str):
                    imported_module = item
                else:
                    imported_module = ""


                if not imported_module:
                    continue

                target_path = self._resolve_internal_import(
                    imported_module,
                    module_index,
                )

                relationship = {
                    "source": source_module,
                    "source_file": relative_path,
                    "target": imported_module,
                    "target_file": target_path,
                    "type": (
                        item.get("type", "import")
                        if isinstance(item, dict)
                        else "import"
                    ),
                }

                if target_path is not None:
                    internal.append(relationship)

                    target_module = self._module_name(
                        target_path
                    )

                    outgoing[source_module] += 1
                    incoming[target_module] += 1

                else:
                    external.append(relationship)

        return {
            "internal": internal,
            "external": external,
            "incoming": dict(incoming),
            "outgoing": dict(outgoing),
        }

    # =================================================
    # ARCHITECTURE GROUPING
    # =================================================

    def _architecture_groups(self, python_modules):
        """
        Group modules by their top-level repository directory.
        """

        groups = defaultdict(list)

        for path in python_modules:

            normalised = path.replace(
                os.sep,
                "/"
            )

            parts = normalised.split("/")

            if len(parts) == 1:
                group = "root"
            else:
                group = parts[0]

            groups[group].append(path)

        return {
            group: sorted(files)
            for group, files in sorted(
                groups.items()
            )
        }

    # =================================================
    # ENTRY POINT DISCOVERY
    # =================================================

    def _entry_points(
        self,
        project_path,
        python_modules,
    ):
        """
        Identify probable executable or application entry points.
        """

        candidates = []

        known_names = {
            "main.py",
            "app.py",
            "server.py",
            "cli.py",
            "run.py",
            "start.py",
            "__main__.py",
            "xyfuss.py",
        }

        for relative_path in python_modules:

            filename = os.path.basename(
                relative_path
            ).lower()

            score = 0
            reasons = []

            if filename in known_names:
                score += 5
                reasons.append(
                    "recognised entry-point filename"
                )

            full_path = os.path.join(
                project_path,
                relative_path
            )

            try:
                with open(
                    full_path,
                    "r",
                    encoding="utf-8",
                    errors="ignore",
                ) as file:
                    text = file.read()

                if 'if __name__ == "__main__"' in text:
                    score += 5
                    reasons.append(
                        "contains Python main guard"
                    )

            except OSError:
                continue

            if score > 0:
                candidates.append({
                    "path": relative_path,
                    "score": score,
                    "reasons": reasons,
                })

        return sorted(
            candidates,
            key=lambda item: (
                -item["score"],
                item["path"],
            ),
        )

    # =================================================
    # CONNECTIVITY ANALYSIS
    # =================================================

    def _connectivity(
        self,
        python_modules,
        incoming,
        outgoing,
    ):
        """
        Identify central and isolated modules.
        """

        central = []
        isolated = []

        for path in python_modules:

            module = self._module_name(path)

            inbound = incoming.get(
                module,
                0
            )

            outbound = outgoing.get(
                module,
                0
            )

            item = {
                "module": module,
                "path": path,
                "incoming": inbound,
                "outgoing": outbound,
                "total_connections": (
                    inbound + outbound
                ),
            }

            if inbound + outbound == 0:
                isolated.append(item)

            central.append(item)

        central.sort(
            key=lambda item: (
                -item["total_connections"],
                item["module"],
            )
        )

        isolated.sort(
            key=lambda item: item["module"]
        )

        return {
            "most_connected": central[:20],
            "isolated": isolated,
        }

    # =================================================
    # INVESTIGATION PRIORITIES
    # =================================================

    def _investigation_priorities(
        self,
        scan,
        dependencies,
        entry_points,
        connectivity,
    ):
        priorities = []

        if not entry_points:
            priorities.append(
                "Identify how the repository is launched."
            )

        if not scan["summary"]["test_files"]:
            priorities.append(
                "Build or identify a repository test strategy."
            )

        if dependencies["internal"]:
            priorities.append(
                "Inspect high-connectivity internal modules."
            )

        if dependencies["external"]:
            priorities.append(
                "Classify external dependencies and runtime requirements."
            )

        if connectivity["isolated"]:
            priorities.append(
                "Investigate isolated modules and determine whether they are "
                "unused, experimental, or disconnected."
            )

        priorities.extend([
            "Map the most important execution paths.",
            "Identify architectural boundaries.",
            "Trace critical dependencies before making changes.",
        ])

        # Preserve order while removing duplicates.
        return list(dict.fromkeys(priorities))

    # =================================================
    # MAIN ANALYSIS
    # =================================================

    def analyze(self, project_path="."):
        """
        Analyze an entire repository.
        """

        project_path = os.path.abspath(
            project_path
        )

        project_understanding = self.project_understanding.understand(
            project_path
        )

        scan = self.scanner.scan(
            project_path
        )

        python_modules = scan.get(
            "python_modules",
            []
        )

        dependencies = self._dependency_graph(
            project_path,
            python_modules,
        )

        live_python_modules = [
            path
            for path in python_modules
            if self._classify_component(path)
            not in {"backup", "test"}
        ]

        live_dependencies = self._dependency_graph(
            project_path,
            live_python_modules,
        )

        architecture = self._architecture_groups(
            python_modules
        )

        classifications = {}

        for relative_path in python_modules:
            classification = self._classify_component(
                relative_path
            )

            classifications.setdefault(
                classification,
                []
            ).append(relative_path)

        classifications = {
            key: sorted(value)
            for key, value in sorted(
                classifications.items()
            )
        }

        entry_points = self._entry_points(
            project_path,
            python_modules,
        )

        connectivity = self._connectivity(
            python_modules,
            dependencies["incoming"],
            dependencies["outgoing"],
        )

        priorities = self._investigation_priorities(
            scan,
            dependencies,
            entry_points,
            connectivity,
        )

        result = {
            "engine": "Xyfuss Repository Intelligence",
            "version": "1.0",
            "project": {
                "name": os.path.basename(
                    project_path
                ),
                "path": project_path,
            },
            "project_understanding": project_understanding,
            "scan": scan["summary"],
            "dependencies": {
                "internal_count": len(
                    dependencies["internal"]
                ),
                "external_count": len(
                    dependencies["external"]
                ),
                "internal": dependencies["internal"],
                "external": dependencies["external"],
                "incoming": dependencies["incoming"],
                "outgoing": dependencies["outgoing"],
            },
            "live_dependencies": {
                "internal_count": len(
                    live_dependencies["internal"]
                ),
                "external_count": len(
                    live_dependencies["external"]
                ),
                "internal": live_dependencies["internal"],
                "external": live_dependencies["external"],
                "incoming": live_dependencies["incoming"],
                "outgoing": live_dependencies["outgoing"],
            },
            "architecture": architecture,
            "classifications": classifications,
            "entry_points": entry_points,
            "connectivity": connectivity,
            "investigation_priorities": priorities,
        }

        self.last_analysis = result

        return result

    # =================================================
    # CODE EXPLANATION
    # =================================================

    def explain_code(self, file_path, project_path="."):
        """
        Produce a structured explanation of a Python repository component.

        This method builds on the existing FileAnalyzer and
        CodeStructureEngine without modifying either one.
        """

        project_path = os.path.abspath(project_path)
        target_path = os.path.abspath(
            os.path.join(project_path, file_path)
        )

        if not os.path.isfile(target_path):
            raise ValueError(
                f"File does not exist: {target_path}"
            )

        analysis = self.file_analyzer.analyze(target_path)
        structure = self.structure_engine.analyze(target_path)

        python_analysis = analysis.get("analysis", {})

        classes = structure.get("classes", [])
        functions = structure.get("functions", [])
        imports = structure.get("imports", [])
        variables = structure.get("variables", [])

        explanation = {
            "file": file_path,
            "type": analysis["file"]["type"],
            "syntax_valid": analysis["analysis"].get(
                "syntax_valid",
                structure.get("syntax_valid", True),
            ),
            "purpose": (
                "Python source component containing "
                f"{len(classes)} classes and "
                f"{len(functions)} top-level functions."
            ),
            "imports": [
                item.get("module", "")
                for item in imports
                if item.get("module")
            ],
            "classes": [
                {
                    "name": item["name"],
                    "methods": [
                        method["name"]
                        for method in item.get("methods", [])
                    ],
                }
                for item in classes
            ],
            "functions": [
                {
                    "name": item["name"],
                    "arguments": item.get("arguments", []),
                    "calls": item.get("calls", []),
                }
                for item in functions
            ],
            "variables": [
                item.get("name")
                for item in variables
            ],
            "statistics": analysis.get(
                "statistics",
                {},
            ),
            "summary": structure.get(
                "summary",
                {},
            ),
            "source_analysis": {
                "imports": python_analysis.get(
                    "imports",
                    []
                ),
                "control_structures": python_analysis.get(
                    "control_structures",
                    {},
                ),
            },
        }

        return {
            "engine": "Xyfuss Repository Intelligence",
            "version": "1.0",
            "operation": "code_explanation",
            "project": {
                "name": os.path.basename(project_path),
                "path": project_path,
            },
            "explanation": explanation,
        }

    # =================================================
    # CHANGE IMPACT ANALYSIS
    # =================================================

    def analyze_change_impact(
        self,
        file_path,
        project_path=".",
    ):
        """
        Determine which repository modules may be affected
        when a Python component changes.

        Uses the existing dependency graph and does not modify
        repository files.
        """

        project_path = os.path.abspath(project_path)

        relative_path = os.path.normpath(file_path)

        if os.path.isabs(file_path):
            target_path = os.path.abspath(file_path)

            try:
                relative_path = os.path.relpath(
                    target_path,
                    project_path,
                )
            except ValueError:
                raise ValueError(
                    "Target file is outside the project."
                )

        target_path = os.path.abspath(
            os.path.join(
                project_path,
                relative_path,
            )
        )

        if not os.path.isfile(target_path):
            raise ValueError(
                f"File does not exist: {target_path}"
            )

        if not target_path.endswith(".py"):
            raise ValueError(
                "Change impact analysis currently supports "
                "Python files only."
            )

        scan = self.scanner.scan(project_path)

        python_modules = scan.get(
            "python_modules",
            [],
        )

        dependencies = self._dependency_graph(
            project_path,
            python_modules,
        )

        target_module = self._module_name(
            relative_path
        )

        direct_dependents = []

        for relationship in dependencies["internal"]:

            if relationship["target_file"] == relative_path:

                direct_dependents.append(
                    {
                        "module": relationship["source"],
                        "path": relationship["source_file"],
                        "type": relationship["type"],
                    }
                )

        direct_dependents.sort(
            key=lambda item: item["module"]
        )

        impacted_modules = []
        visited = {target_module}
        queue = [target_module]

        while queue:

            current = queue.pop(0)

            for relationship in dependencies["internal"]:

                if relationship["target"] != current:
                    continue

                source = relationship["source"]

                if source in visited:
                    continue

                visited.add(source)

                impacted_modules.append(
                    {
                        "module": source,
                        "path": relationship["source_file"],
                        "reason": (
                            f"depends on {current}"
                        ),
                    }
                )

                queue.append(source)

        impacted_modules.sort(
            key=lambda item: item["module"]
        )

        risk = "low"

        if len(impacted_modules) >= 10:
            risk = "high"
        elif len(impacted_modules) >= 3:
            risk = "medium"

        return {
            "engine": "Xyfuss Repository Intelligence",
            "version": "1.0",
            "operation": "change_impact_analysis",
            "project": {
                "name": os.path.basename(project_path),
                "path": project_path,
            },
            "target": {
                "file": relative_path,
                "module": target_module,
            },
            "impact": {
                "direct_dependents": direct_dependents,
                "direct_dependent_count": len(
                    direct_dependents
                ),
                "impacted_modules": impacted_modules,
                "impacted_module_count": len(
                    impacted_modules
                ),
                "risk": risk,
            },
        }

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        if self.last_analysis is None:
            return {
                "analyzed": False,
                "internal_dependencies": 0,
                "external_dependencies": 0,
                "entry_points": 0,
            }

        return {
            "analyzed": True,
            "project": self.last_analysis[
                "project"
            ],
            "internal_dependencies": self.last_analysis[
                "dependencies"
            ]["internal_count"],
            "external_dependencies": self.last_analysis[
                "dependencies"
            ]["external_count"],
            "entry_points": len(
                self.last_analysis[
                    "entry_points"
                ]
            ),
            "architecture_groups": len(
                self.last_analysis[
                    "architecture"
                ]
            ),
            "isolated_modules": len(
                self.last_analysis[
                    "connectivity"
                ]["isolated"]
            ),
        }
