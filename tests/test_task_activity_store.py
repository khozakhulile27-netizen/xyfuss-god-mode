import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from core.task_activity_store import TaskActivityError, TaskActivityStore


class TestTaskActivityStore(unittest.TestCase):
    def test_activity_store_permissions_are_owner_only_on_posix(self):
        if os.name != "posix":
            self.skipTest("POSIX file permissions are not available")
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            self.assertEqual(stat.S_IMODE(store.path.stat().st_mode), 0o600)

    def make_store(self, directory):
        return TaskActivityStore(str(Path(directory) / "task_activity.jsonl"))

    def append(self, store, **overrides):
        values = {
            "event_id": "event-001",
            "task_id": "task-001",
            "tenant_id": "tenant-a",
            "event_type": "task.accepted",
            "actor_type": "representative",
            "actor_id": "central_intelligence",
            "stage": "intake",
            "status": "completed",
            "public_summary": "Xyfuss accepted the request.",
            "correlation_id": "correlation-001",
        }
        values.update(overrides)
        return store.append_event(**values)

    def test_events_persist_and_replay_in_sequence(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            first = self.append(store)
            second = self.append(
                store,
                event_id="event-002",
                event_type="plan.created",
                stage="planning",
                status="completed",
                public_summary="A task plan was created.",
            )

            reloaded = self.make_store(directory)
            events = reloaded.list_events(
                task_id="task-001",
                tenant_id="tenant-a",
            )

            self.assertEqual(first["sequence"], 1)
            self.assertEqual(second["sequence"], 2)
            self.assertEqual([item["event_id"] for item in events], [
                "event-001", "event-002"
            ])

    def test_replay_supports_sequence_cursor(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            self.append(store)
            self.append(
                store,
                event_id="event-002",
                event_type="evidence.verification.completed",
                stage="verification",
                public_summary="Evidence review completed.",
            )

            events = store.list_events(
                task_id="task-001",
                tenant_id="tenant-a",
                after_sequence=1,
            )
            self.assertEqual([item["sequence"] for item in events], [2])

    def test_duplicate_event_id_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            first = self.append(store)
            duplicate = self.append(store)
            self.assertEqual(first, duplicate)
            self.assertEqual(len(store.list_events(
                task_id="task-001",
                tenant_id="tenant-a",
            )), 1)

    def test_duplicate_event_id_with_changed_content_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            self.append(store)
            with self.assertRaises(TaskActivityError):
                self.append(store, public_summary="Changed content.")

    def test_tenant_scope_prevents_cross_tenant_event_reads(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            self.append(store)
            self.assertEqual(store.list_events(
                task_id="task-001",
                tenant_id="tenant-b",
            ), [])

    def test_client_visibility_hides_owner_only_events(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            self.append(store, visibility="client")
            self.append(
                store,
                event_id="event-002",
                event_type="owner.review.started",
                actor_type="human",
                actor_id="owner",
                stage="owner_review",
                status="started",
                public_summary="Private owner review started.",
                visibility="owner_only",
            )

            client_events = store.list_events(
                task_id="task-001",
                tenant_id="tenant-a",
            )
            owner_events = store.list_events(
                task_id="task-001",
                tenant_id="tenant-a",
                allowed_visibility=("client", "owner_only"),
            )
            self.assertEqual(len(client_events), 1)
            self.assertEqual(len(owner_events), 2)

    def test_invalid_event_fields_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            with self.assertRaises(TaskActivityError):
                self.append(store, status="pretend_complete")
            with self.assertRaises(TaskActivityError):
                self.append(store, event_id="bad id")

    def test_activity_store_permissions_are_owner_only_on_posix(self):
        import os
        if os.name != "posix":
            self.skipTest("POSIX file permissions are not available")
        with tempfile.TemporaryDirectory() as directory:
            store = self.make_store(directory)
            self.assertEqual(
                stat.S_IMODE(store.path.stat().st_mode),
                0o600,
            )

    def test_malformed_storage_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "task_activity.jsonl"
            path.write_text("{broken json\n", encoding="utf-8")
            store = TaskActivityStore(str(path))
            with self.assertRaises(RuntimeError):
                store.list_events(
                    task_id="task-001",
                    tenant_id="tenant-a",
                )


if __name__ == "__main__":
    unittest.main()
