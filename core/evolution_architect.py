"""
XYFUSS EVOLUTION ARCHITECT

A read-only self-assessment layer that identifies development gaps,
prioritises future capabilities, and prepares bounded build plans.

This first implementation deliberately observes and plans only. It does
not write source files, execute shell commands, deploy, or change permissions.
"""
from datetime import datetime, timezone
from pathlib import Path

from core.repository_intelligence import RepositoryIntelligence


class EvolutionArchitect:
    """Turn repository evidence into an explainable evolution backlog."""

    def __init__(self, project_path=".", repository_intelligence=None):
        self.project_path = Path(project_path).resolve()
        self.repository_intelligence = (
            repository_intelligence or RepositoryIntelligence()
        )
        self.last_assessment = None

    @staticmethod
    def _utc_now():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def _inventory(self):
        ignored = {".git", ".venv", "venv", "__pycache__", "node_modules",
                   ".pytest_cache", "dist", "build", "backups"}
        files = set()
        for path in self.project_path.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(self.project_path)
            if any(part in ignored for part in relative.parts):
                continue
            files.add(relative.as_posix())
        return files

    @staticmethod
    def _recommendation(key, title, priority, evidence, reason, next_step,
                        category="engineering"):
        return {
            "id": key,
            "title": title,
            "priority": priority,
            "category": category,
            "evidence": evidence,
            "why_it_matters": reason,
            "proposed_next_step": next_step,
            "status": "recommended",
        }

    def assess(self):
        """Inspect the repository and return evidence-linked recommendations."""
        if not self.project_path.is_dir():
            raise ValueError(f"Project path does not exist: {self.project_path}")

        architecture = self.repository_intelligence.analyze(
            str(self.project_path)
        )
        files = self._inventory()
        scan = architecture.get("scan", {})
        recommendations = []

        test_files = [name for name in files
                      if name.startswith("tests/") and name.endswith(".py")]
        if not test_files:
            recommendations.append(self._recommendation(
                "test-foundation", "Establish an automated test foundation",
                "critical", ["No Python test files were found."],
                "Without repeatable tests, changes can silently break existing behaviour.",
                "Add focused tests around the kernel's most important user workflows."
            ))

        workflow_files = [name for name in files
                          if name.startswith(".github/workflows/")]
        if not workflow_files:
            recommendations.append(self._recommendation(
                "continuous-verification", "Add continuous integration verification",
                "high", ["No GitHub Actions workflow was found."],
                "Every proposed evolution should be compiled and tested automatically.",
                "Add a CI workflow for supported Python versions, compilation and tests."
            ))

        if not any(name.lower() in {"license", "license.md", "license.txt"}
                   for name in files):
            recommendations.append(self._recommendation(
                "license-clarity", "Clarify project licensing",
                "high", ["No repository licence file was found."],
                "A clear licence helps users, contributors and funders understand reuse rights.",
                "Choose and publish a licence only after the owner confirms the intended terms.",
                "governance"
            ))

        if not any(name.lower() in {"security.md", ".github/security.md"}
                   for name in files):
            recommendations.append(self._recommendation(
                "security-policy", "Publish a security reporting policy",
                "medium", ["No SECURITY.md policy was found."],
                "A responsible disclosure route helps protect users and the project.",
                "Create a security policy with a private reporting route and response expectations.",
                "security"
            ))

        if not any(name.lower() in {"requirements.txt", "pyproject.toml",
                                    "setup.py", "setup.cfg"} for name in files):
            recommendations.append(self._recommendation(
                "dependency-manifest", "Formalise dependency installation metadata",
                "high", ["No recognised Python dependency manifest was found."],
                "Reproducible environments make installation and technical assessment more reliable.",
                "Document and pin supported runtime dependencies."
            ))

        docs = [name for name in files
                if name.lower().endswith((".md", ".rst"))]
        if not docs:
            recommendations.append(self._recommendation(
                "technical-documentation", "Create technical operating documentation",
                "medium", ["No Markdown or reStructuredText documentation was found."],
                "Developers need a reliable explanation of architecture, setup and operating limits.",
                "Document the architecture, reproducible demo, configuration and recovery process."
            ))

        # Evidence-based platform-specific gap checks. Existing modules are
        # detected before proposing new ones, preventing duplicate subsystems.
        if not any("benchmark" in name.lower() for name in files):
            recommendations.append(self._recommendation(
                "capability-benchmark", "Create a repeatable capability benchmark",
                "high", ["No benchmark-named repository file was found."],
                "A repeatable benchmark can show whether XYFUSS improves across versions.",
                "Build labelled scenarios with expected outcomes, metrics and regression reports."
            ))

        if not any(name.startswith("data/evolution_assessments/") for name in files):
            recommendations.append(self._recommendation(
                "evolution-memory", "Persist and compare evolution assessments",
                "medium", ["No evolution assessment history was found."],
                "Comparing assessments helps distinguish new gaps from already-resolved work.",
                "Store timestamped assessment snapshots and mark recommendations resolved only with evidence."
            ))

        recommendations.sort(key=lambda item: (
            {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(
                item["priority"], 4
            ),
            item["id"],
        ))

        result = {
            "engine": "XYFUSS Evolution Architect",
            "version": "0.1.0",
            "project": str(self.project_path),
            "created_at": self._utc_now(),
            "repository_snapshot": {
                "python_files": scan.get("python_modules", 0),
                "test_files": scan.get("test_files", len(test_files)),
                "file_count": len(files),
                "architecture_groups": sorted(
                    architecture.get("architecture", {}).keys()
                ),
                "entry_points": architecture.get("entry_points", []),
            },
            "existing_systems_reused": [
                "RepositoryIntelligence",
                "ProjectUnderstandingEngine",
                "existing test suite and CI, when present",
                "EvolutionBuildCoordinator",
                "CodingWorkExecutor",
                "ApprovalService and AuditLog for controlled execution",
            ],
            "recommendations": recommendations,
            "limitations": [
                "This assessment is based on local repository structure and static evidence.",
                "It does not claim that a missing filename proves a capability is absent.",
                "It does not perform live internet research or modify files.",
                "A recommendation must be investigated before implementation.",
            ],
        }
        self.last_assessment = result
        return result

    def prepare_build_plan(self, recommendation_id):
        """Prepare a build plan for one recommendation; never execute it."""
        if not isinstance(recommendation_id, str) or not recommendation_id.strip():
            raise ValueError("A recommendation id is required.")
        assessment = self.last_assessment or self.assess()
        match = next((item for item in assessment["recommendations"]
                      if item["id"] == recommendation_id), None)
        if match is None:
            raise ValueError(f"Unknown or already absent recommendation: {recommendation_id}")
        return {
            "plan_id": "evolution-" + recommendation_id,
            "recommendation": match,
            "stages": [
                "Inspect existing implementation and dependencies.",
                "Define acceptance criteria and regression tests.",
                "Design the smallest compatible change.",
                "Implement on an isolated development branch.",
                "Run targeted tests and the full project verification suite.",
                "Review the diff, security impact and evidence.",
                "Integrate only after the configured approval and merge policy is satisfied.",
            ],
            "execution_status": "PLAN_ONLY",
            "files_modified": [],
            "approval_required_for": [
                "merging into the protected/default branch",
                "deploying or publishing externally",
                "spending money or using paid services",
                "accessing secrets or personal data",
                "irreversible or security-sensitive actions",
            ],
            "created_at": self._utc_now(),
        }

    def status(self):
        return {
            "engine": "XYFUSS Evolution Architect",
            "version": "0.1.0",
            "project_path": str(self.project_path),
            "assessment_available": self.last_assessment is not None,
            "mode": "read_only_assessment_and_build_planning",
        }
