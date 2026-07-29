import hashlib
import json
import os


class IntegrityChecker:

    def __init__(self, file_path="data/integrity.json"):
        self.file_path = file_path
        self.records = {}
        self.load()


    def load(self):

        if os.path.exists(self.file_path):

            try:
                with open(self.file_path, "r") as file:
                    self.records = json.load(file)

            except:
                self.records = {}


    def save(self):

        folder = os.path.dirname(self.file_path)

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        with open(self.file_path, "w") as file:
            json.dump(self.records, file, indent=4)


    def create_hash(self, file):

        sha = hashlib.sha256()

        with open(file, "rb") as f:
            while True:

                data = f.read(4096)

                if not data:
                    break

                sha.update(data)

        return sha.hexdigest()


    def track_file(self, file):

        if not os.path.exists(file):
            print("File not found.")
            return

        file_hash = self.create_hash(file)

        self.records[file] = file_hash

        self.save()

        print("Tracked:", file)


    def check_file(self, file):

        if file not in self.records:
            print("File not tracked yet.")
            return

        current = self.create_hash(file)

        if current == self.records[file]:
            print("✓ File unchanged:", file)

        else:
            print("⚠ File changed:", file)
