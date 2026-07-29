import json
import os


class Memory:
    def __init__(self, file_path="data/memory.json"):
        self.file_path = file_path
        self.data = {}
        self.load()

    def load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r") as file:
                    self.data = json.load(file)
            except:
                self.data = {}
        else:
            self.data = {}

    def save(self):
        folder = os.path.dirname(self.file_path)

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        with open(self.file_path, "w") as file:
            json.dump(self.data, file, indent=4)

    def remember(self, key, value):
        self.data[key] = value
        self.save()
        print(f"\nRemembered: {key}")

    def recall(self, key):
        if key in self.data:
            print(f"\n{key}: {self.data[key]}")
        else:
            print("\nI don't know that yet.")

    def search(self, word):
        results = {}

        for key, value in self.data.items():
            if word.lower() in key.lower() or word.lower() in str(value).lower():
                results[key] = value

        if results:
            print("\n=== Search Results ===")
            for key, value in results.items():
                print(f"{key}: {value}")
        else:
            print("\nNo matching memories found.")

    def show_all(self):
        if not self.data:
            print("\nMemory is empty.")
            return

        print("\n=== Xyfuss Memory ===")

        for key, value in self.data.items():
            print(f"{key}: {value}")
