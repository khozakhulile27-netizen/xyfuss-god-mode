import json
import tempfile
import unittest
from pathlib import Path

from tasks.task_manager import TaskManager


class TestTaskManager(unittest.TestCase):

    def test_task_persists_with_priority_and_progress(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tasks_path = Path(temp_dir) / "tasks.json"

            manager = TaskManager(filename=str(tasks_path))

            task = manager.add_task(
                task="Build Xyfuss task intelligence",
                priority="high",
            )

            self.assertTrue(tasks_path.exists())
            self.assertEqual(task["priority"], "high")
            self.assertEqual(task["progress"], 0)
            self.assertEqual(task["status"], "pending")
            self.assertFalse(task["done"])

            reloaded = TaskManager(filename=str(tasks_path))

            self.assertEqual(len(reloaded.tasks), 1)
            self.assertEqual(
                reloaded.tasks[0]["task"],
                "Build Xyfuss task intelligence",
            )
            self.assertEqual(
                reloaded.tasks[0]["priority"],
                "high",
            )


    def test_priority_validation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tasks_path = Path(temp_dir) / "tasks.json"

            manager = TaskManager(filename=str(tasks_path))

            self.assertIsNone(
                manager.add_task(
                    task="Invalid priority task",
                    priority="urgent",
                )
            )

            self.assertEqual(len(manager.tasks), 0)


    def test_progress_tracking_updates_status(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tasks_path = Path(temp_dir) / "tasks.json"

            manager = TaskManager(filename=str(tasks_path))

            task = manager.add_task(
                task="Test progress tracking",
                priority="medium",
            )

            task_number = 1

            updated = manager.update_progress(
                number=task_number,
                progress=50,
            )

            self.assertEqual(updated["progress"], 50)
            self.assertEqual(updated["status"], "in_progress")
            self.assertFalse(updated["done"])

            updated = manager.update_progress(
                number=task_number,
                progress=100,
            )

            self.assertEqual(updated["progress"], 100)
            self.assertEqual(updated["status"], "completed")
            self.assertTrue(updated["done"])

            self.assertGreaterEqual(
                len(updated["history"]),
                3,
            )


    def test_progress_persists_after_reload(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tasks_path = Path(temp_dir) / "tasks.json"

            manager = TaskManager(filename=str(tasks_path))

            manager.add_task(
                task="Persistent progress test",
                priority="high",
            )

            manager.update_progress(
                number=1,
                progress=40,
            )

            reloaded = TaskManager(filename=str(tasks_path))

            self.assertEqual(
                reloaded.tasks[0]["progress"],
                40,
            )
            self.assertEqual(
                reloaded.tasks[0]["status"],
                "in_progress",
            )


    def test_suggestions_prioritize_high_priority_and_progress(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tasks_path = Path(temp_dir) / "tasks.json"

            manager = TaskManager(filename=str(tasks_path))

            manager.add_task(
                task="Low priority task",
                priority="low",
            )

            manager.add_task(
                task="High priority task",
                priority="high",
            )

            manager.add_task(
                task="Medium task already in progress",
                priority="medium",
            )

            manager.update_progress(
                number=3,
                progress=50,
            )

            suggestions = manager.suggest_next_tasks(limit=3)

            self.assertEqual(len(suggestions), 3)

            self.assertEqual(
                suggestions[0]["task"],
                "High priority task",
            )

            self.assertEqual(
                suggestions[1]["task"],
                "Medium task already in progress",
            )

            self.assertEqual(
                suggestions[2]["task"],
                "Low priority task",
            )


    def test_completed_tasks_are_not_suggested(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tasks_path = Path(temp_dir) / "tasks.json"

            manager = TaskManager(filename=str(tasks_path))

            manager.add_task(
                task="Completed task",
                priority="high",
            )

            manager.add_task(
                task="Remaining task",
                priority="low",
            )

            manager.update_progress(
                number=1,
                progress=100,
            )

            suggestions = manager.suggest_next_tasks()

            self.assertEqual(len(suggestions), 1)
            self.assertEqual(
                suggestions[0]["task"],
                "Remaining task",
            )


    def test_task_status_is_valid(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tasks_path = Path(temp_dir) / "tasks.json"

            manager = TaskManager(filename=str(tasks_path))

            manager.add_task(
                task="Status validation task",
                priority="medium",
            )

            manager.update_progress(
                number=1,
                progress=25,
            )

            status = manager.status()

            self.assertTrue(status["valid"])
            self.assertEqual(status["total"], 1)
            self.assertEqual(status["in_progress"], 1)
            self.assertEqual(status["pending"], 0)
            self.assertEqual(status["completed"], 0)


if __name__ == "__main__":
    unittest.main()
