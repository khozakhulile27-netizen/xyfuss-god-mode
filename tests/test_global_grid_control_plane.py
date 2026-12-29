import tempfile
import unittest
from pathlib import Path

from core.global_grid.control_plane import (
    ALLOWED_ACTIONS,
    GlobalGridControlPlane,
    GlobalGridError,
)


class TestGlobalGridControlPlane(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.grid = GlobalGridControlPlane(Path(self.temp.name) / "grid.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def test_node_token_is_returned_once_and_authenticated(self):
        node = self.grid.register_node("android-phone")
        self.assertTrue(self.grid.authenticate_node(node["node_id"], node["token"]))
        self.assertFalse(self.grid.authenticate_node(node["node_id"], "wrong"))
        self.assertEqual(
            self.grid.heartbeat(node["node_id"], node["token"])["status"], "online"
        )
        self.assertNotIn(node["token"], str(self.grid.audit_events()))

    def test_revoked_node_cannot_heartbeat(self):
        node = self.grid.register_node("worker-1")
        self.grid.revoke_node(node["node_id"])
        with self.assertRaises(GlobalGridError):
            self.grid.heartbeat(node["node_id"], node["token"])
        self.assertFalse(self.grid.authenticate_node(node["node_id"], node["token"]))

    def test_task_requires_allowlisted_action_and_valid_payload(self):
        with self.assertRaises(GlobalGridError):
            self.grid.create_task(
                project_id="xyfuss", action="shell.execute", payload={},
                idempotency_key="one",
            )
        with self.assertRaises(GlobalGridError):
            self.grid.create_task(
                project_id="xyfuss", action=next(iter(ALLOWED_ACTIONS)),
                payload="not-an-object", idempotency_key="two",
            )

    def test_tasks_start_awaiting_approval_and_idempotency_prevents_duplicates(self):
        kwargs = dict(
            project_id="xyfuss", action="work.discover",
            payload={"query": "data cleaning"}, idempotency_key="request-1",
        )
        first = self.grid.create_task(**kwargs)
        second = self.grid.create_task(**kwargs)
        self.assertEqual(first["task_id"], second["task_id"])
        self.assertEqual(first["state"], "awaiting_approval")
        self.assertEqual(len([e for e in self.grid.audit_events()
                              if e["event"] == "task.created"]), 1)

    def test_dispatch_is_disabled_by_default_even_after_approval(self):
        node = self.grid.register_node("phone")
        task = self.grid.create_task(
            project_id="xyfuss", action="work.discover", payload={"query": "python"},
            idempotency_key="dispatch-test",
        )
        self.grid.approve_task(task["task_id"], approved=True)
        with self.assertRaisesRegex(GlobalGridError, "dispatch is disabled"):
            self.grid.claim_task(node["node_id"], node["token"])

    def test_approved_task_can_be_leased_only_when_dispatch_enabled(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "dispatch.sqlite3", dispatch_enabled=True
        )
        node = grid.register_node("trusted-worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={"dataset": "demo"},
            idempotency_key="profile-1",
        )
        grid.approve_task(task["task_id"], approved=True)
        claimed = grid.claim_task(node["node_id"], node["token"])
        self.assertEqual(claimed["task_id"], task["task_id"])
        self.assertEqual(claimed["state"], "leased")
        self.assertEqual(claimed["attempts"], 1)

    def test_cancellation_is_terminal(self):
        task = self.grid.create_task(
            project_id="xyfuss", action="kaggle.inspect", payload={},
            idempotency_key="cancel-me",
        )
        cancelled = self.grid.cancel_task(task["task_id"])
        self.assertEqual(cancelled["state"], "cancelled")
        with self.assertRaises(GlobalGridError):
            self.grid.cancel_task(task["task_id"])

    def test_persistence_survives_reopening_database(self):
        task = self.grid.create_task(
            project_id="xyfuss", action="work.discover", payload={"query": "jobs"},
            idempotency_key="persist-1",
        )
        reopened = GlobalGridControlPlane(Path(self.temp.name) / "grid.sqlite3")
        self.assertEqual(reopened.status()["tasks"]["awaiting_approval"], 1)
        self.assertEqual(
            reopened.audit_events()[-1]["subject_id"], task["task_id"]
        )


if __name__ == "__main__":
    unittest.main()
