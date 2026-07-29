import json
import os
from datetime import datetime


class Ownership:

    def __init__(self, file_path="data/ownership.json"):

        self.file_path = file_path

        self.identity = {
            "project": "Xyfuss God Mode",
            "creator": "Sidney",
            "version": "0.1",
            "created": str(datetime.now()),
            "description": "AI engineering ecosystem"
        }

        self.load()


    def load(self):

        if os.path.exists(self.file_path):

            try:
                with open(self.file_path, "r") as file:
                    self.identity = json.load(file)

            except:
                pass


    def save(self):

        folder = os.path.dirname(self.file_path)

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        with open(self.file_path, "w") as file:
            json.dump(self.identity, file, indent=4)


    def show_identity(self):

        print("\n===== XYFUSS IDENTITY =====")

        for key, value in self.identity.items():
            print(f"{key}: {value}")


    def update(self, key, value):

        self.identity[key] = value
        self.save()

        print(f"Updated: {key}")
