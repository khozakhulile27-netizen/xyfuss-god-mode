import json
import os
import tempfile
import uuid
from datetime import datetime


class TaskManager:

    VALID_PRIORITIES = {
        "high",
        "medium",
        "low",
    }

    VALID_STATUSES = {
        "pending",
        "in_progress",
        "completed",
    }

    def __init__(
        self,
        filename="tasks.json",
    ):
        self.filename = filename
        self.tasks = []
        self.load_tasks()

    # =================================================
    # STORAGE
    # =================================================

    def save_tasks(self):
        """
        Save tasks safely.

        A temporary file is written first and then
        moved into place so an interrupted write is
        less likely to corrupt tasks.json.
        """

        folder = os.path.dirname(
            self.filename
        )

        directory = (
            folder
            if folder
            else "."
        )

        os.makedirs(
            directory,
            exist_ok=True,
        )

        descriptor, temporary_path = tempfile.mkstemp(
            dir=directory,
            prefix=".tasks_",
            suffix=".tmp",
        )

        try:
            with os.fdopen(
                descriptor,
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    self.tasks,
                    file,
                    indent=4,
                    ensure_ascii=False,
                )

            os.replace(
                temporary_path,
                self.filename,
            )

        except Exception:
            try:
                os.remove(
                    temporary_path
                )
            except OSError:
                pass

            raise

    def load_tasks(self):
        """
        Load tasks and upgrade older task records
        in memory without losing existing information.
        """

        if not os.path.exists(
            self.filename
        ):
            self.tasks = []
            return

        try:
            with open(
                self.filename,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            if not isinstance(
                data,
                list,
            ):
                raise ValueError(
                    "tasks.json must contain a list."
                )

            self.tasks = [
                self._normalize_task(task)
                for task in data
            ]

        except (
            OSError,
            json.JSONDecodeError,
            ValueError,
            TypeError,
        ) as error:

            print(
                f"⚠ Task loading failed: {error}"
            )

            self.tasks = []

    # =================================================
    # TASK NORMALIZATION
    # =================================================

    def _normalize_task(
        self,
        task,
    ):
        """
        Upgrade an old task to the new task structure.

        Old:

        {
            "task": "Build Xyfuss AI",
            "done": false
        }

        New fields are added without removing the
        original task information.
        """

        if not isinstance(
            task,
            dict,
        ):
            raise ValueError(
                "Each task must be an object."
            )

        title = str(
            task.get(
                "task",
                "",
            )
        ).strip()

        if not title:
            raise ValueError(
                "Task title cannot be empty."
            )

        priority = str(
            task.get(
                "priority",
                "medium",
            )
        ).strip().lower()

        if priority not in self.VALID_PRIORITIES:
            priority = "medium"

        done = bool(
            task.get(
                "done",
                False,
            )
        )

        status = str(
            task.get(
                "status",
                "completed"
                if done
                else "pending",
            )
        ).strip().lower()

        if status not in self.VALID_STATUSES:
            status = (
                "completed"
                if done
                else "pending"
            )

        progress = task.get(
            "progress",
            100 if status == "completed" else 0,
        )

        try:
            progress = int(
                progress
            )
        except (
            TypeError,
            ValueError,
        ):
            progress = (
                100
                if status == "completed"
                else 0
            )

        progress = max(
            0,
            min(
                100,
                progress,
            ),
        )

        if status == "completed":
            done = True
            progress = 100

        elif progress >= 100:
            status = "completed"
            done = True
            progress = 100

        else:
            done = False

        now = datetime.now().isoformat()

        created = task.get(
            "created",
            now,
        )

        updated = task.get(
            "updated",
            now,
        )

        history = task.get(
            "history",
            [],
        )

        if not isinstance(
            history,
            list,
        ):
            history = []

        customer_id = str(
            task.get(
                "customer_id",
                "",
            )
            or ""
        ).strip()

        task_id = str(
            task.get(
                "task_id",
                "",
            )
            or ""
        ).strip()

        if not task_id:
            task_id = str(uuid.uuid4())

        return {
            "task_id": task_id,
            "task": title,
            "priority": priority,
            "status": status,
            "progress": progress,
            "done": done,
            "created": created,
            "updated": updated,
            "history": history,
            "customer_id": customer_id,
        }

    # =================================================
    # VALIDATION
    # =================================================

    def validate_task(
        self,
        task,
    ):
        errors = []

        if not isinstance(
            task,
            dict,
        ):
            return {
                "valid": False,
                "errors": [
                    "Task must be an object."
                ],
            }

        if (
            not isinstance(
                task.get("task"),
                str,
            )
            or not task.get(
                "task",
                ""
            ).strip()
        ):
            errors.append(
                "Task title is required."
            )

        if task.get(
            "priority"
        ) not in self.VALID_PRIORITIES:
            errors.append(
                "Priority must be high, medium, or low."
            )

        if task.get(
            "status"
        ) not in self.VALID_STATUSES:
            errors.append(
                "Status is invalid."
            )

        progress = task.get(
            "progress"
        )

        if (
            not isinstance(
                progress,
                int,
            )
            or isinstance(
                progress,
                bool,
            )
            or not 0
            <= progress
            <= 100
        ):
            errors.append(
                "Progress must be an integer from 0 to 100."
            )

        if not isinstance(
            task.get("done"),
            bool,
        ):
            errors.append(
                "done must be a boolean."
            )

        if not isinstance(
            task.get("history"),
            list,
        ):
            errors.append(
                "history must be a list."
            )

        return {
            "valid": not errors,
            "errors": errors,
        }

    def validate_all(self):
        errors = []

        for number, task in enumerate(
            self.tasks,
            start=1,
        ):
            result = self.validate_task(
                task
            )

            if not result["valid"]:
                for error in result["errors"]:
                    errors.append(
                        f"Task {number}: {error}"
                    )

        return {
            "valid": not errors,
            "errors": errors,
        }

    # =================================================
    # ADD TASK — EXISTING FEATURE PRESERVED
    # =================================================

    def add_task(
        self,
        task=None,
        priority=None,
        save=True,
        customer_id=None,
    ):
        """
        Existing add-task behavior is preserved.

        Optional parameters also allow the Kernel to
        add tasks without changing the interactive CLI.
        """

        if task is None:
            task = input(
                "\nEnter a new task: "
            )

        task = str(
            task
        ).strip()

        if not task:
            print(
                "❌ Task cannot be empty."
            )
            return None

        if priority is None:
            priority = input(
                "Priority (High/Medium/Low): "
            )

        priority = str(
            priority
        ).strip().lower()

        if priority not in self.VALID_PRIORITIES:
            print(
                "❌ Invalid priority. "
                "Use High, Medium, or Low."
            )
            return None

        now = datetime.now().isoformat()

        customer_id = str(
            customer_id or ""
        ).strip()

        record = {
            "task_id": str(uuid.uuid4()),
            "task": task,
            "priority": priority,
            "status": "pending",
            "progress": 0,
            "done": False,
            "created": now,
            "updated": now,
            "customer_id": customer_id,
            "history": [
                {
                    "event": "created",
                    "timestamp": now,
                }
            ],
        }

        validation = self.validate_task(
            record
        )

        if not validation["valid"]:
            raise ValueError(
                "Invalid task: "
                + "; ".join(
                    validation["errors"]
                )
            )

        self.tasks.append(
            record
        )

        if save:
            self.save_tasks()

        print(
            "✅ Task added successfully."
        )

        return record

    # =================================================
    # VIEW TASKS — EXISTING FEATURE PRESERVED
    # =================================================

    def view_tasks(
        self,
    ):
        if not self.tasks:
            print(
                "\nNo tasks available."
            )
            return []

        print(
            "\n========== TASKS =========="
        )

        for i, task in enumerate(
            self.tasks,
            start=1,
        ):

            if task["status"] == "completed":
                symbol = "✅"

            elif task["status"] == "in_progress":
                symbol = "🔄"

            else:
                symbol = "⏳"

            print(
                f"{i}. "
                f"{symbol} "
                f"[{task['priority'].upper()}] "
                f"[{task['progress']}%] "
                f"{task['task']}"
            )

        return list(
            self.tasks
        )

    # =================================================
    # PROGRESS — NEW
    # =================================================

    def update_progress(
        self,
        number=None,
        progress=None,
        save=True,
    ):
        """
        Update progress from 0 to 100.

        0%      -> pending
        1-99%   -> in_progress
        100%    -> completed
        """

        self.view_tasks()

        if not self.tasks:
            return None

        if number is None:
            try:
                number = int(
                    input(
                        "\nTask number: "
                    )
                )
            except ValueError:
                print(
                    "❌ Invalid task number."
                )
                return None

        if progress is None:
            try:
                progress = int(
                    input(
                        "Progress (0-100): "
                    )
                )
            except ValueError:
                print(
                    "❌ Invalid progress."
                )
                return None

        if not 0 <= progress <= 100:
            print(
                "❌ Progress must be between 0 and 100."
            )
            return None

        try:
            task = self.tasks[
                number - 1
            ]
        except (
            IndexError,
            TypeError,
        ):
            print(
                "❌ Invalid task number."
            )
            return None

        previous_progress = task[
            "progress"
        ]

        task["progress"] = progress

        if progress == 100:
            task["status"] = "completed"
            task["done"] = True

        elif progress > 0:
            task["status"] = "in_progress"
            task["done"] = False

        else:
            task["status"] = "pending"
            task["done"] = False

        now = datetime.now().isoformat()

        task["updated"] = now

        task["history"].append(
            {
                "event": "progress_changed",
                "from": previous_progress,
                "to": progress,
                "timestamp": now,
            }
        )

        if save:
            self.save_tasks()

        print(
            f"✅ {task['task']} "
            f"is now {task['progress']}%."
        )

        return task

    # =================================================
    # COMPLETE TASK — EXISTING FEATURE PRESERVED
    # =================================================

    def complete_task(
        self,
    ):
        self.view_tasks()

        if not self.tasks:
            return None

        try:
            number = int(
                input(
                    "\nTask number to complete: "
                )
            )

            task = self.tasks[
                number - 1
            ]

        except (
            ValueError,
            IndexError,
        ):
            print(
                "❌ Invalid task number."
            )
            return None

        now = datetime.now().isoformat()

        task["progress"] = 100
        task["status"] = "completed"
        task["done"] = True
        task["updated"] = now

        task["history"].append(
            {
                "event": "completed",
                "timestamp": now,
            }
        )

        self.save_tasks()

        print(
            "✅ Task completed."
        )

        return task

    # =================================================
    # DELETE TASK — EXISTING FEATURE PRESERVED
    # =================================================

    def delete_task(
        self,
    ):
        self.view_tasks()

        if not self.tasks:
            return None

        try:
            number = int(
                input(
                    "\nTask number to delete: "
                )
            )

            deleted = self.tasks.pop(
                number - 1
            )

            self.save_tasks()

            print(
                f"🗑 Deleted: "
                f"{deleted['task']}"
            )

            return deleted

        except (
            ValueError,
            IndexError,
        ):
            print(
                "❌ Invalid task number."
            )

            return None

    # =================================================
    # SUGGESTIONS — NEW
    # =================================================

    def suggest_next_tasks(
        self,
        limit=3,
    ):
        """
        Return explainable suggestions.

        Ranking favors:
        1. high priority
        2. work already in progress
        3. existing progress
        """

        priority_score = {
            "high": 3,
            "medium": 2,
            "low": 1,
        }

        candidates = []

        for number, task in enumerate(
            self.tasks,
            start=1,
        ):

            if task["status"] == "completed":
                continue

            score = (
                priority_score.get(
                    task["priority"],
                    1,
                )
                * 100
            )

            if task["status"] == "in_progress":
                score += 25

            score += task.get(
                "progress",
                0,
            )

            candidates.append(
                {
                    "number": number,
                    "task": task["task"],
                    "priority": task["priority"],
                    "status": task["status"],
                    "progress": task["progress"],
                    "score": score,
                    "reason": self._suggestion_reason(
                        task
                    ),
                }
            )

        candidates.sort(
            key=lambda item: (
                -item["score"],
                item["number"],
            )
        )

        return candidates[
            :limit
        ]

    def _suggestion_reason(
        self,
        task,
    ):
        if (
            task["priority"]
            == "high"
            and task["status"]
            == "in_progress"
        ):
            return (
                "High priority and already in progress."
            )

        if task["priority"] == "high":
            return (
                "High priority unfinished task."
            )

        if task["status"] == "in_progress":
            return (
                "Already in progress; finishing it "
                "may be efficient."
            )

        if task["priority"] == "medium":
            return (
                "Medium priority unfinished task."
            )

        return (
            "Lower priority unfinished task."
        )

    def show_suggestions(
        self,
        limit=3,
    ):
        suggestions = self.suggest_next_tasks(
            limit=limit
        )

        print(
            "\n===== XYFUSS TASK SUGGESTIONS ====="
        )

        if not suggestions:
            print(
                "No unfinished tasks available."
            )

            return []

        for item in suggestions:

            print(
                f"\n{item['number']}. "
                f"[{item['priority'].upper()}] "
                f"[{item['progress']}%] "
                f"{item['task']}"
            )

            print(
                "Reason:",
                item["reason"],
            )

        return suggestions

    # =================================================
    # STATUS — NEW
    # =================================================

    def status(
        self,
    ):
        validation = self.validate_all()

        total = len(
            self.tasks
        )

        completed = sum(
            1
            for task in self.tasks
            if task["status"]
            == "completed"
        )

        in_progress = sum(
            1
            for task in self.tasks
            if task["status"]
            == "in_progress"
        )

        pending = sum(
            1
            for task in self.tasks
            if task["status"]
            == "pending"
        )

        return {
            "file_path": self.filename,
            "valid": validation["valid"],
            "errors": validation["errors"],
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "pending": pending,
        }

    def show_status(
        self,
    ):
        status = self.status()

        print(
            "\n===== XYFUSS TASK STATUS ====="
        )

        print(
            "Valid:",
            status["valid"]
        )

        print(
            "Total:",
            status["total"]
        )

        print(
            "Completed:",
            status["completed"]
        )

        print(
            "In Progress:",
            status["in_progress"]
        )

        print(
            "Pending:",
            status["pending"]
        )

        if status["errors"]:

            print(
                "\n===== TASK ERRORS ====="
            )

            for error in status["errors"]:
                print(
                    "✗",
                    error
                )
