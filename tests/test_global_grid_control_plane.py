import sqlite3
import tempfile
import unittest
from pathlib import Path

from core.approval_service import ApprovalService
from core.audit_log import AuditLog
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

    def test_legacy_database_migrates_approved_node_column(self):
        database = Path(self.temp.name) / "legacy-grid.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute("""
                CREATE TABLE grid_tasks (
                    task_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    state TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    approved_at REAL,
                    leased_by TEXT,
                    lease_until REAL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 3,
                    result_json TEXT,
                    UNIQUE(project_id, idempotency_key)
                )
            """)
        migrated = GlobalGridControlPlane(database)
        with migrated._connect() as db:
            columns = {row["name"] for row in db.execute("PRAGMA table_info(grid_tasks)")}
        self.assertIn("approved_node_id", columns)
        task = migrated.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="legacy-migration-1",
        )
        self.assertIsNone(task["approved_node_id"])

    def test_node_token_is_returned_once_and_authenticated(self):
        node = self.grid.register_node("android-phone")
        self.assertTrue(self.grid.authenticate_node(node["node_id"], node["token"]))
        self.assertFalse(self.grid.authenticate_node(node["node_id"], "wrong"))
        self.assertEqual(
            self.grid.heartbeat(node["node_id"], node["token"])["status"], "online"
        )
        self.assertNotIn(node["token"], str(self.grid.audit_events()))

    def test_revoking_node_cancels_its_active_leases(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "revoke-active-lease.sqlite3",
            dispatch_enabled=True,
        )
        worker = grid.register_node("worker-to-revoke")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={"dataset": "demo"},
            idempotency_key="revoke-active-lease-1",
        )
        grid.approve_task(task["task_id"], approved=True)
        claimed = grid.claim_task(worker["node_id"], worker["token"])
        self.assertEqual(claimed["state"], "leased")

        grid.revoke_node(worker["node_id"])

        with self.assertRaisesRegex(GlobalGridError, "authentication failed"):
            grid.acknowledge_task(
                worker["node_id"], worker["token"], task["task_id"],
                succeeded=True, result={"ok": True},
            )
        with grid._connect() as db:
            row = db.execute(
                "SELECT state, leased_by, lease_until FROM grid_tasks WHERE task_id=?",
                (task["task_id"],),
            ).fetchone()
        self.assertEqual(row["state"], "cancelled")
        self.assertIsNone(row["leased_by"])
        self.assertIsNone(row["lease_until"])
        self.assertTrue(any(
            event["event"] == "task.cancelled"
            and event["data"].get("reason") == "receiving_node_revoked"
            for event in grid.audit_events()
        ))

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

    def test_idempotency_key_reuse_with_different_request_is_rejected(self):
        original = self.grid.create_task(
            project_id="xyfuss", action="work.discover",
            payload={"query": "data cleaning"}, idempotency_key="stable-key",
        )
        with self.assertRaisesRegex(GlobalGridError, "different task request"):
            self.grid.create_task(
                project_id="xyfuss", action="work.discover",
                payload={"query": "shell access"}, idempotency_key="stable-key",
            )
        with self.assertRaisesRegex(GlobalGridError, "different task request"):
            self.grid.create_task(
                project_id="xyfuss", action="data.profile",
                payload={"query": "data cleaning"}, idempotency_key="stable-key",
            )
        unchanged = self.grid.create_task(
            project_id="xyfuss", action="work.discover",
            payload={"query": "data cleaning"}, idempotency_key="stable-key",
        )
        self.assertEqual(original["task_id"], unchanged["task_id"])
        self.assertEqual(
            len([event for event in self.grid.audit_events()
                 if event["event"] == "task.created"]), 1
        )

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

    def test_existing_approval_service_is_bound_to_exact_task_envelope(self):
        approvals = ApprovalService(file_path=str(Path(self.temp.name) / "approvals.json"))
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "approval-grid.sqlite3", approval_service=approvals
        )
        task = grid.create_task(
            project_id="xyfuss", action="work.discover",
            payload={"query": "verified work"}, idempotency_key="approval-bound-1",
        )
        node = grid.register_node("approval-bound-worker")
        request = grid.request_task_approval(task["task_id"], node_id=node["node_id"])
        decision = approvals.respond(request["token"], "accept")
        self.assertTrue(decision["approved"])
        approved = grid.approve_task_with_service(task["task_id"], request["approval_id"])
        self.assertEqual(approved["state"], "queued")

    def test_direct_approval_cannot_bypass_configured_approval_service(self):
        approvals = ApprovalService(file_path=str(Path(self.temp.name) / "approval-bypass.json"))
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "approval-bypass.sqlite3", approval_service=approvals
        )
        task = grid.create_task(
            project_id="xyfuss", action="work.discover", payload={"query": "safe"},
            idempotency_key="approval-bypass-1",
        )
        with self.assertRaisesRegex(GlobalGridError, "ApprovalService is configured"):
            grid.approve_task(task["task_id"], approved=True)
        self.assertEqual(grid.status()["tasks"]["awaiting_approval"], 1)

    def test_approval_for_another_task_cannot_authorize_task(self):
        approvals = ApprovalService(file_path=str(Path(self.temp.name) / "approvals-2.json"))
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "approval-grid-2.sqlite3", approval_service=approvals
        )
        first = grid.create_task(
            project_id="xyfuss", action="work.discover", payload={"query": "one"},
            idempotency_key="approval-bound-2a",
        )
        second = grid.create_task(
            project_id="xyfuss", action="work.discover", payload={"query": "two"},
            idempotency_key="approval-bound-2b",
        )
        node = grid.register_node("approval-mismatch-worker")
        request = grid.request_task_approval(first["task_id"], node_id=node["node_id"])
        approvals.respond(request["token"], "accept")
        with self.assertRaisesRegex(GlobalGridError, "does not match"):
            grid.approve_task_with_service(second["task_id"], request["approval_id"])


    def test_approval_is_bound_to_receiving_node(self):
        approvals = ApprovalService(file_path=str(Path(self.temp.name) / "node-bound.json"))
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "node-bound.sqlite3",
            dispatch_enabled=True,
            approval_service=approvals,
        )
        assigned = grid.register_node("assigned-worker")
        other = grid.register_node("other-worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={"dataset": "sample"},
            idempotency_key="node-bound-1",
        )
        request = grid.request_task_approval(task["task_id"], node_id=assigned["node_id"])
        approvals.respond(request["token"], "accept")
        approved = grid.approve_task_with_service(task["task_id"], request["approval_id"])
        self.assertEqual(approved["approved_node_id"], assigned["node_id"])
        self.assertIsNone(grid.claim_task(other["node_id"], other["token"]))
        claimed = grid.claim_task(assigned["node_id"], assigned["token"])
        self.assertEqual(claimed["task_id"], task["task_id"])

    def test_revoked_approved_node_cannot_claim_or_reassign_task(self):
        approvals = ApprovalService(file_path=str(Path(self.temp.name) / "node-revoked-after-approval.json"))
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "node-revoked-after-approval.sqlite3",
            dispatch_enabled=True,
            approval_service=approvals,
        )
        assigned = grid.register_node("assigned-before-revocation")
        other = grid.register_node("unassigned-worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="node-revoked-after-approval-1",
        )
        request = grid.request_task_approval(task["task_id"], node_id=assigned["node_id"])
        approvals.respond(request["token"], "accept")
        grid.approve_task_with_service(task["task_id"], request["approval_id"])
        grid.revoke_node(assigned["node_id"])
        with self.assertRaisesRegex(GlobalGridError, "authentication failed"):
            grid.claim_task(assigned["node_id"], assigned["token"])
        self.assertIsNone(grid.claim_task(other["node_id"], other["token"]))
        self.assertEqual(grid.status()["tasks"]["queued"], 1)

    def test_approval_cannot_target_unknown_or_revoked_node(self):
        approvals = ApprovalService(file_path=str(Path(self.temp.name) / "node-invalid.json"))
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "node-invalid.sqlite3", approval_service=approvals
        )
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="node-invalid-1",
        )
        with self.assertRaisesRegex(GlobalGridError, "unknown or revoked"):
            grid.request_task_approval(task["task_id"], node_id="node_missing")
        node = grid.register_node("revoked-worker")
        grid.revoke_node(node["node_id"])
        with self.assertRaisesRegex(GlobalGridError, "unknown or revoked"):
            grid.request_task_approval(task["task_id"], node_id=node["node_id"])


    def test_worker_can_renew_only_its_own_live_lease(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "renew-grid.sqlite3", dispatch_enabled=True
        )
        owner = grid.register_node("lease-owner")
        other = grid.register_node("lease-other")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="renew-lease-1",
        )
        grid.approve_task(task["task_id"], approved=True)
        claimed = grid.claim_task(owner["node_id"], owner["token"], lease_seconds=30)
        self.assertEqual(claimed["state"], "leased")
        renewed = grid.renew_task_lease(
            owner["node_id"], owner["token"], task["task_id"], lease_seconds=90
        )
        self.assertEqual(renewed["state"], "leased")
        with self.assertRaisesRegex(GlobalGridError, "another node"):
            grid.renew_task_lease(
                other["node_id"], other["token"], task["task_id"]
            )
        grid.revoke_node(owner["node_id"])
        with self.assertRaisesRegex(GlobalGridError, "authentication failed"):
            grid.renew_task_lease(
                owner["node_id"], owner["token"], task["task_id"]
            )
    def test_lease_renewal_persists_task_expiry(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "renew-expiry.sqlite3", dispatch_enabled=True
        )
        node = grid.register_node("expiry-worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="renew-expiry-1",
        )
        grid.approve_task(task["task_id"], approved=True)
        grid.claim_task(node["node_id"], node["token"])
        with grid._connect() as db:
            db.execute(
                "UPDATE grid_tasks SET expires_at=0 WHERE task_id=?",
                (task["task_id"],),
            )
        with self.assertRaisesRegex(GlobalGridError, "Task has expired"):
            grid.renew_task_lease(node["node_id"], node["token"], task["task_id"])
        self.assertEqual(grid.status()["tasks"]["expired"], 1)
    def test_worker_result_requires_matching_live_lease(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "ack-grid.sqlite3", dispatch_enabled=True
        )
        node = grid.register_node("worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={"dataset": "demo"},
            idempotency_key="ack-1",
        )
        grid.approve_task(task["task_id"], approved=True)
        claimed = grid.claim_task(node["node_id"], node["token"])
        done = grid.acknowledge_task(
            node["node_id"], node["token"], task["task_id"],
            succeeded=True, result={"evidence_ref": "local:test"},
        )
        self.assertEqual(done["state"], "succeeded")
        self.assertEqual(done["result"], {"evidence_ref": "local:test"})

    def test_worker_result_after_task_ttl_is_recorded_as_expired(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "ack-expiry.sqlite3", dispatch_enabled=True
        )
        node = grid.register_node("late-worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="ack-expiry-1",
        )
        grid.approve_task(task["task_id"], approved=True)
        claimed = grid.claim_task(node["node_id"], node["token"])
        self.assertIsNotNone(claimed["lease_until"])
        with grid._connect() as db:
            db.execute(
                "UPDATE grid_tasks SET expires_at=0 WHERE task_id=?",
                (task["task_id"],),
            )
        result = grid.acknowledge_task(
            node["node_id"], node["token"], task["task_id"],
            succeeded=True, result={"reported": True},
        )
        self.assertEqual(result["state"], "expired")
    def test_expired_lease_retry_is_audited_before_reassignment(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "lease-retry-audit.sqlite3", dispatch_enabled=True
        )
        node = grid.register_node("retry-worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="lease-retry-audit-1",
        )
        grid.approve_task(task["task_id"], approved=True)
        first = grid.claim_task(node["node_id"], node["token"])
        with grid._connect() as db:
            db.execute(
                "UPDATE grid_tasks SET lease_until=0 WHERE task_id=?",
                (task["task_id"],),
            )
        second = grid.claim_task(node["node_id"], node["token"])
        self.assertEqual(second["task_id"], first["task_id"])
        self.assertTrue(any(
            event["event"] == "task.lease_expired"
            for event in grid.audit_events()
        ))
    def test_exhausted_lease_attempts_become_failed(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "exhausted-grid.sqlite3", dispatch_enabled=True
        )
        node = grid.register_node("worker")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={},
            idempotency_key="exhausted-1", max_attempts=1,
        )
        grid.approve_task(task["task_id"], approved=True)
        grid.claim_task(node["node_id"], node["token"])
        with grid._connect() as db:
            db.execute(
                "UPDATE grid_tasks SET lease_until=0 WHERE task_id=?",
                (task["task_id"],),
            )
        self.assertIsNone(grid.claim_task(node["node_id"], node["token"]))
        status = grid.status()
        self.assertEqual(status["tasks"]["failed"], 1)
        self.assertTrue(any(
            event["event"] == "task.failed"
            and event["data"].get("reason") == "lease_attempts_exhausted"
            for event in grid.audit_events()
        ))

    def test_worker_cannot_acknowledge_another_nodes_lease(self):
        grid = GlobalGridControlPlane(
            Path(self.temp.name) / "ack-grid-2.sqlite3", dispatch_enabled=True
        )
        owner = grid.register_node("owner")
        other = grid.register_node("other")
        task = grid.create_task(
            project_id="xyfuss", action="data.profile", payload={}, idempotency_key="ack-2",
        )
        grid.approve_task(task["task_id"], approved=True)
        grid.claim_task(owner["node_id"], owner["token"])
        with self.assertRaisesRegex(GlobalGridError, "another node"):
            grid.acknowledge_task(
                other["node_id"], other["token"], task["task_id"],
                succeeded=True, result={},
            )
    def test_audit_outbox_replays_idempotently_to_existing_audit_log(self):
        grid = GlobalGridControlPlane(Path(self.temp.name) / "outbox.sqlite3")
        node = grid.register_node("audit-worker")
        audit = AuditLog(file_path=str(Path(self.temp.name) / "audit.json"))
        first = grid.flush_audit_outbox(audit)
        self.assertGreaterEqual(first["mirrored"], 1)
        self.assertEqual(first["pending"], 0)
        count = len(audit.logs)
        second = grid.flush_audit_outbox(audit)
        self.assertEqual(second["mirrored"], 0)
        self.assertEqual(len(audit.logs), count)
        self.assertTrue(any(
            item.get("category") == "global_grid"
            and item.get("data", {}).get("grid_event_id") == "global_grid:1"
            for item in audit.logs
        ))

    def test_audit_mirror_failure_is_recorded_and_kept_pending(self):
        grid = GlobalGridControlPlane(Path(self.temp.name) / "outbox-failure.sqlite3")
        grid.register_node("audit-failure-worker")
        audit_path = Path(self.temp.name) / "corrupt-audit.json"
        audit_path.write_text("{broken", encoding="utf-8")
        audit = AuditLog(file_path=str(audit_path))
        with self.assertRaisesRegex(RuntimeError, "could not be loaded safely"):
            grid.flush_audit_outbox(audit)
        self.assertGreater(grid.status()["audit_outbox_pending"], 0)
        with grid._connect() as db:
            row = db.execute(
                "SELECT last_error FROM grid_audit_outbox WHERE sequence=1"
            ).fetchone()
        self.assertIn("could not be loaded safely", row["last_error"])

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
