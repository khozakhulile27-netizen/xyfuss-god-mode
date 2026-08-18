"""
=========================================================
XYFUSS PROBLEM INTELLIGENCE
=========================================================

Purpose
-------
Turn a reported technical problem into a structured
investigation plan.

This layer does NOT modify project files.

Pipeline:

Problem
    ↓
Classify
    ↓
Understand project
    ↓
Identify relevant components
    ↓
Trace dependencies
    ↓
Collect evidence
    ↓
Generate hypotheses
    ↓
Prioritize investigation

Design principle:
Understand before changing.
"""

import re
from datetime import datetime

from core.project_understanding import ProjectUnderstandingEngine
from core.repository_intelligence import RepositoryIntelligence


class ProblemIntelligence:

    VERSION = "1.0"

    def __init__(self):
        self.project_understanding = (
            ProjectUnderstandingEngine()
        )

        self.repository_intelligence = (
            RepositoryIntelligence()
        )

        self.last_investigation = None

    # =================================================
    # PROBLEM CLASSIFICATION
    # =================================================

    def classify_problem(self, problem):

        text = str(problem).strip().lower()

        categories = []

        patterns = {
            "syntax": [
                "syntax error",
                "indentation",
                "syntax",
            ],
            "runtime": [
                "crash",
                "exception",
                "traceback",
                "runtime",
                "error",
                "failed",
            ],
            "dependency": [
                "dependency",
                "import",
                "module not found",
                "package",
                "library",
            ],
            "performance": [
                "slow",
                "performance",
                "memory",
                "timeout",
                "latency",
            ],
            "data": [
                "data",
                "database",
                "json",
                "csv",
                "corrupt",
            ],
            "security": [
                "security",
                "vulnerability",
                "permission",
                "authentication",
                "authorization",
            ],
            "architecture": [
                "architecture",
                "design",
                "integration",
                "pipeline",
                "service",
            ],
            "testing": [
                "test",
                "testing",
                "regression",
            ],
        }

        for category, keywords in patterns.items():
            if any(
                keyword in text
                for keyword in keywords
            ):
                categories.append(category)

        if not categories:
            categories.append("general")

        return categories

    # =================================================
    # EXTRACT TECHNICAL SIGNALS
    # =================================================

    def extract_signals(self, problem):

        text = str(problem)

        signals = {
            "file_paths": [],
            "python_modules": [],
            "error_types": [],
            "keywords": [],
        }

        # Possible paths.
        path_pattern = (
            r"(?:[\w.-]+/)+[\w.-]+"
            r"|[\w.-]+\.py"
        )

        signals["file_paths"] = sorted(
            set(
                re.findall(
                    path_pattern,
                    text
                )
            )
        )

        # Python module references.
        module_pattern = (
            r"\b[a-zA-Z_]\w*"
            r"(?:\.[a-zA-Z_]\w*)+\b"
        )

        signals["python_modules"] = sorted(
            set(
                re.findall(
                    module_pattern,
                    text
                )
            )
        )

        # Common Python error classes.
        error_pattern = (
            r"\b[A-Z][A-Za-z]+Error\b"
            r"|\b[A-Z][A-Za-z]+Exception\b"
        )

        signals["error_types"] = sorted(
            set(
                re.findall(
                    error_pattern,
                    text
                )
            )
        )

        signals["keywords"] = sorted(
            set(
                word
                for word in re.findall(
                    r"\b[a-zA-Z_]{4,}\b",
                    text.lower()
                )
                if word not in {
                    "this",
                    "that",
                    "with",
                    "from",
                    "when",
                    "does",
                    "have",
                    "what",
                    "where",
                    "there",
                }
            )
        )

        return signals

    # =================================================
    # FIND RELEVANT COMPONENTS
    # =================================================

    def find_relevant_components(
        self,
        problem,
        understanding,
    ):

        text = str(problem).lower()

        relevant = []

        components = understanding.get(
            "components",
            []
        )

        for component in components:

            path = str(
                component.get(
                    "path",
                    ""
                )
            )

            name = path.lower()

            score = 0
            reasons = []

            path_tokens = re.findall(
                r"[a-zA-Z_][a-zA-Z0-9_]*",
                name
            )

            for token in path_tokens:

                if len(token) < 4:
                    continue

                if token in text:

                    score += 3

                    reasons.append(
                        "problem mentions "
                        + token
                    )

            if score > 0:

                relevant.append({
                    "path": path,
                    "score": score,
                    "reasons": sorted(
                        set(reasons)
                    ),
                })

        relevant.sort(
            key=lambda item: (
                -item["score"],
                item["path"],
            )
        )

        return relevant[:25]

    # =================================================
    # BUILD HYPOTHESES
    # =================================================

    def build_hypotheses(
        self,
        categories,
        signals,
        repository,
    ):

        hypotheses = []

        if "syntax" in categories:
            hypotheses.append(
                "A source file may contain invalid "
                "Python syntax or indentation."
            )

        if "runtime" in categories:
            hypotheses.append(
                "A runtime execution path may be "
                "reaching an unexpected failure."
            )

        if "dependency" in categories:
            hypotheses.append(
                "An internal or external dependency "
                "may be unavailable or incompatible."
            )

        if "performance" in categories:
            hypotheses.append(
                "A high-cost execution path or "
                "resource bottleneck may exist."
            )

        if "architecture" in categories:
            hypotheses.append(
                "A component boundary or integration "
                "may be incorrectly connected."
            )

        if signals["error_types"]:
            hypotheses.append(
                "The reported exception type should "
                "be traced to its originating call path."
            )

        if repository.get(
            "isolated_modules"
        ):
            hypotheses.append(
                "Some modules may be disconnected "
                "from the active execution architecture."
            )

        if not hypotheses:
            hypotheses.append(
                "The problem requires broader evidence "
                "collection before a reliable hypothesis "
                "can be selected."
            )

        return hypotheses

    # =================================================
    # INVESTIGATION
    # =================================================

    def investigate(
        self,
        problem,
        project_path=".",
    ):

        problem = str(problem).strip()

        if not problem:
            raise ValueError(
                "Problem description cannot be empty."
            )

        understanding = (
            self.project_understanding.understand(
                project_path
            )
        )

        repository = (
            self.repository_intelligence.analyze(
                project_path
            )
        )

        categories = self.classify_problem(
            problem
        )

        signals = self.extract_signals(
            problem
        )

        relevant_components = (
            self.find_relevant_components(
                problem,
                understanding,
            )
        )

        hypotheses = self.build_hypotheses(
            categories,
            signals,
            repository,
        )

        priorities = [
            "Inspect relevant project components.",
            "Trace their dependency relationships.",
            "Collect direct evidence from the affected execution path.",
            "Test the strongest hypothesis.",
            "Verify the result before proposing a modification.",
        ]

        result = {
            "engine": (
                "Xyfuss Problem Intelligence"
            ),
            "version": self.VERSION,
            "timestamp": datetime.now().isoformat(),

            "problem": {
                "description": problem,
                "categories": categories,
            },

            "signals": signals,

            "project": {
                "path": understanding[
                    "project"
                ]["path"],
                "name": understanding[
                    "project"
                ]["name"],
            },

            "project_understanding": {
                "components": len(
                    understanding.get(
                        "components",
                        []
                    )
                ),
                "relationships": len(
                    understanding.get(
                        "relationships",
                        {}
                    ).get(
                        "imports",
                        []
                    )
                ),
            },

            "repository": {
                "internal_dependencies": repository[
                    "dependencies"
                ]["internal_count"],

                "external_dependencies": repository[
                    "dependencies"
                ]["external_count"],

                "entry_points": repository[
                    "entry_points"
                ],
            },

            "relevant_components":
                relevant_components,

            "hypotheses":
                hypotheses,

            "investigation_priorities":
                priorities,
        }

        self.last_investigation = result

        return result

    # =================================================
    # STATUS
    # =================================================

    def status(self):

        if self.last_investigation is None:
            return {
                "investigated": False,
                "problem": None,
            }

        return {
            "investigated": True,
            "problem": self.last_investigation[
                "problem"
            ],
            "categories": self.last_investigation[
                "problem"
            ]["categories"],
            "relevant_components": len(
                self.last_investigation[
                    "relevant_components"
                ]
            ),
            "hypotheses": len(
                self.last_investigation[
                    "hypotheses"
                ]
            ),
        }
