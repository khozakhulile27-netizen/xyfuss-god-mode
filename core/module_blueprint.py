import json
import os


class ModuleBlueprint:

    def __init__(self, file_path="data/modules.json"):

        self.file_path = file_path
        self.modules = {}

        self.load()


    def load(self):

        if os.path.exists(self.file_path):

            try:
                with open(self.file_path, "r") as file:
                    self.modules = json.load(file)

            except:
                self.modules = {}


    def show(self):

        print("\n===== XYFUSS MODULE BLUEPRINT =====")


        planned = []
        completed = []


        for name, info in self.modules.items():

            if info["status"] == "completed":
                completed.append(name)

            else:
                planned.append(name)


        print("\nCompleted:")

        if completed:

            for item in completed:
                print("✓", item)

        else:
            print("None")


        print("\nPlanned:")

        for item in planned:
            print("○", item)


        print("\nDetails:")

        for name, info in self.modules.items():

            print("\nModule:", name)
            print("Purpose:", info["purpose"])
            print("Status:", info["status"])
