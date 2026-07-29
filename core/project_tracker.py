import json
import os
from datetime import datetime


class ProjectTracker:

    def __init__(self, file_path="data/project_status.json"):
        self.file_path = file_path
        self.project = {
            "name": "Xyfuss God Mode",
            "status": "Building",
            "completed": [],
            "current_tasks": [],
            "last_update": ""
        }

        self.load()


    def load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r") as file:
                    self.project = json.load(file)
            except:
                pass


    def save(self):
        folder = os.path.dirname(self.file_path)

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        with open(self.file_path, "w") as file:
            json.dump(self.project, file, indent=4)


    def complete(self, item):
        self.project["completed"].append(item)
        self.project["last_update"] = str(datetime.now())
        self.save()

        print(f"Completed: {item}")


    def add_task(self, task):
        self.project["current_tasks"].append(task)
        self.save()

        print(f"Task added: {task}")


    def status(self):
        print("\n===== XYFUSS PROJECT STATUS =====")

        print("Project:", self.project["name"])
        print("Status:", self.project["status"])

        print("\nCompleted:")
        for item in self.project["completed"]:
            print("✓", item)

        print("\nCurrent Tasks:")
        for task in self.project["current_tasks"]:
            print("→", task)

        print("\nLast Update:")
        print(self.project["last_update"])
