import tempfile
import unittest
from pathlib import Path

from core.approval_service import ApprovalService
from core.evolution_build_coordinator import EvolutionBuildCoordinator


class FakeArchitect:
    last_assessment = {
        "recommendations": [
            {
                "id": "security-policy",
                "title": "Add a security reporting policy",
                "priority": "medium",
            }
        ]
    }

    def assess(self):
        return self.last_assessment


class FakeCodingExecutor:
    def __init__(self, workspace_path):
        self.workspace_path = Path(workspace_path).resolve()
        self.calls = []

    def run(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "status": "COMPLETED_VERIFIED",
            "execution": True,
            "verification": {"success": True},
            "tests": {"success": True},
        }


class EvolutionBuildCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.workspace = root / "runtime_workspace"
        self.workspace.mkdir()
        self.project = self.workspace / "project"
        self.project.mkdir()
        (self.project / "tests").mkdir()
        self.target = self.project / "module.py"
        self.target.write_text("VALUE = 1\n", encoding="utf-8")
        self.approvals = ApprovalService(
            file_path=str(root / "approvals.json")
        )
        self.executor = FakeCodingExecutor(self.workspace)
        self.coordinator = EvolutionBuildCoordinator(
            evolution_architect=FakeArchitect(),
            coding_work_executor=self.executor,
            approval_service=self.approvals,
        )

    def tearDown(self):
        self.temp.cleanup()

    def prepare(self):
        return self.coordinator.prepare_change(
            recommendation_id="security-policy",
            problem="Update the module constant as a controlled test change.",
            project_path=str(self.project),
            target_file="module.py",
            old_text="VALUE = 1",
            new_text="VALUE = 2",
        )

    def test_prepare_change_requests_human_approval_without_execution(self):
        result = self.prepare()
        self.assertEqual(result["status"], "AWAITING_HUMAN_APPROVAL")
        self.assertFalse(result["execution_started"])
        self.assertEqual(len(self.executor.calls), 0)

    def test_execution_is_blocked_until_approval(self):
        result = self.prepare()
        execution = self.coordinator.execute_approved_change(
            result["approval_id"]
        )
        self.assertEqual(execution["status"], "APPROVAL_REQUIRED")
        self.assertEqual(len(self.executor.calls), 0)


    def test_foreign_approval_token_cannot_be_used_for_evolution(self):
        result = self.prepare()
        decision = self.coordinator.decide("not-the-approval-token", "accept")
        self.assertEqual(decision["status"], "invalid")
        execution = self.coordinator.execute_approved_change(
            result["approval_id"]
        )
        self.assertEqual(execution["status"], "APPROVAL_REQUIRED")
        self.assertEqual(len(self.executor.calls), 0)

    def test_declined_change_never_executes(self):
        result = self.prepare()
        self.coordinator.decide(result["approval_token"], "decline")
        execution = self.coordinator.execute_approved_change(
            result["approval_id"]
        )
        self.assertEqual(execution["status"], "APPROVAL_REQUIRED")
        self.assertEqual(len(self.executor.calls), 0)

    def test_approved_change_is_delegated_to_existing_coding_executor(self):
        result = self.prepare()
        decision = self.coordinator.decide(
            result["approval_token"], "accept"
        )
        self.assertTrue(decision["approved"])
        execution = self.coordinator.execute_approved_change(
            result["approval_id"]
        )
        self.assertEqual(execution["status"], "COMPLETED_VERIFIED")
        self.assertEqual(len(self.executor.calls), 1)
        self.assertEqual(
            self.executor.calls[0]["target_file"], "module.py"
        )
        self.assertEqual(
            self.executor.calls[0]["approval"]["approval_id"],
            result["approval_id"],
        )
        self.assertEqual(
            self.executor.calls[0]["approval"]["action"],
            self.coordinator.ACTION,
        )

    def test_stale_target_is_rejected_after_approval(self):
        result = self.prepare()
        self.coordinator.decide(result["approval_token"], "accept")
        self.target.write_text("VALUE = 3\n", encoding="utf-8")
        execution = self.coordinator.execute_approved_change(
            result["approval_id"]
        )
        self.assertEqual(execution["status"], "STALE_PROPOSAL")
        self.assertEqual(len(self.executor.calls), 0)

    def test_outside_workspace_project_is_rejected(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        with self.assertRaises(ValueError):
            self.coordinator.prepare_change(
                recommendation_id="security-policy",
                problem="Change something safely.",
                project_path=str(outside),
                target_file="module.py",
                old_text="VALUE = 1",
                new_text="VALUE = 2",
            )

    def test_old_text_must_match_exactly_once(self):
        self.target.write_text(
            "VALUE = 1\nVALUE = 1\n", encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            self.prepare()


    def test_missing_provider_is_reported_without_execution(self):
        result = self.coordinator.prepare_from_provider(
            "security-policy", str(self.project)
        )
        self.assertEqual(result["status"], "PROVIDER_UNAVAILABLE")
        self.assertEqual(len(self.executor.calls), 0)

    def test_provider_proposal_still_requires_human_approval(self):
        class FakeProvider:
            def propose_change(self, context):
                self_context = context["recommendation"]["id"]
                self.source_context = context.get("source_context", {})
                return {
                    "problem": "Implement the recommendation " + self_context,
                    "target_file": "module.py",
                    "old_text": "VALUE = 1",
                    "new_text": "VALUE = 2",
                }

        self.coordinator.proposal_provider = FakeProvider()
        result = self.coordinator.prepare_from_provider(
            "security-policy", str(self.project)
        )
        self.assertEqual(result["status"], "AWAITING_HUMAN_APPROVAL")
        self.assertIn("module.py", self.coordinator.proposal_provider.source_context)
        self.assertEqual(
            self.coordinator.proposal_provider.source_context["module.py"],
            "VALUE = 1\\n",
        )
        self.assertEqual(len(self.executor.calls), 0)


    def test_test_path_cannot_escape_project(self):
        outside = Path(self.temp.name) / "outside-tests"
        outside.mkdir()
        with self.assertRaises(ValueError):
            self.coordinator.prepare_change(
                recommendation_id="security-policy",
                problem="Change something safely.",
                project_path=str(self.project),
                target_file="module.py",
                old_text="VALUE = 1",
                new_text="VALUE = 2",
                test_path="../outside-tests",
            )


    def test_approval_is_bound_to_full_target_snapshot(self):
        result = self.prepare()
        self.coordinator.decide(result["approval_token"], "accept")
        self.target.write_text("VALUE = 1\\n# unrelated edit\\n", encoding="utf-8")
        execution = self.coordinator.execute_approved_change(
            result["approval_id"]
        )
        self.assertEqual(execution["status"], "STALE_PROPOSAL")
        self.assertEqual(len(self.executor.calls), 0)

    def test_symlink_target_is_rejected(self):
        other = self.project / "other.py"
        other.write_text("VALUE = 1\\n", encoding="utf-8")
        link = self.project / "linked.py"
        link.symlink_to(other)
        with self.assertRaises(ValueError):
            self.coordinator.prepare_change(
                recommendation_id="security-policy",
                problem="Change something safely.",
                project_path=str(self.project),
                target_file="linked.py",
                old_text="VALUE = 1",
                new_text="VALUE = 2",
            )

    def test_unknown_recommendation_is_rejected(self):
        with self.assertRaises(ValueError):
            self.coordinator.prepare_change(
                recommendation_id="not-in-assessment",
                problem="Change something safely.",
                project_path=str(self.project),
                target_file="module.py",
                old_text="VALUE = 1",
                new_text="VALUE = 2",
            )


if __name__ == "__main__":
    unittest.main()
