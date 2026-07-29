import json


class TaskManager:
    def __init__(self):
        self.filename = "tasks.json"
        self.tasks = []
        self.load_tasks()

    def save_tasks(self):
        with open(self.filename, "w") as file:
            json.dump(self.tasks, file, indent=4)

    def load_tasks(self):
        try:
            with open(self.filename, "r") as file:
                self.tasks = json.load(file)
        except FileNotFoundError:
            self.tasks = []

    def add_task(self):
        task = input("\nEnter a new task: ")

        if task.strip() == "":
            print("❌ Task cannot be empty.")
            return

        priority = input("Priority (High/Medium/Low): ")

        self.tasks.append({
            "task": task,
            "priority": priority,
            "done": False
        })

        self.save_tasks()

        print("✅ Task added successfully.")

    def view_tasks(self):
        if not self.tasks:
            print("\nNo tasks available.")
            return

        print("\n========== TASKS ==========")

        for i, task in enumerate(self.tasks, start=1):
            status = "✅" if task["done"] else "⏳"
            priority = task.get("priority", "Normal")

            print(
                f"{i}. {status} [{priority}] {task['task']}"
            )

    def complete_task(self):
        self.view_tasks()

        if not self.tasks:
            return

        try:
            number = int(input("\nTask number to complete: "))

            self.tasks[number - 1]["done"] = True

            self.save_tasks()

            print("✅ Task completed.")

        except (ValueError, IndexError):
            print("❌ Invalid task number.")

    def delete_task(self):
        self.view_tasks()

        if not self.tasks:
            return

        try:
            number = int(input("\nTask number to delete: "))

            deleted = self.tasks.pop(number - 1)

            self.save_tasks()

            print(f"🗑 Deleted: {deleted['task']}")

        except (ValueError, IndexError):
            print("❌ Invalid task number.")
