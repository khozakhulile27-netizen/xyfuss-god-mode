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
                with open(
                    self.file_path,
                    "r",
                    encoding="utf-8"
                ) as file:
                    data = json.load(file)

                if isinstance(data, dict):
                    self.records = data
                else:
                    self.records = {}

            except (
                OSError,
                json.JSONDecodeError
            ):
                self.records = {}

    def save(self):

        folder = os.path.dirname(
            self.file_path
        )

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        with open(
            self.file_path,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                self.records,
                file,
                indent=4
            )

    def create_hash(self, file):

        sha = hashlib.sha256()

        with open(file, "rb") as stream:

            while True:

                data = stream.read(4096)

                if not data:
                    break

                sha.update(data)

        return sha.hexdigest()

    def track_file(self, file):

        if not os.path.exists(file):

            print(
                "File not found:",
                file
            )

            return False

        if not os.path.isfile(file):

            print(
                "Path is not a file:",
                file
            )

            return False

        try:

            file_hash = self.create_hash(
                file
            )

            self.records[file] = file_hash

            self.save()

            print(
                "Tracked:",
                file
            )

            return True

        except OSError as error:

            print(
                f"Could not track file: {error}"
            )

            return False

    def check_file(self, file):

        if file not in self.records:

            print(
                "File not tracked yet:",
                file
            )

            return False

        if not os.path.exists(file):

            print(
                "⚠ File missing:",
                file
            )

            return False

        if not os.path.isfile(file):

            print(
                "⚠ Path is no longer a file:",
                file
            )

            return False

        try:

            current = self.create_hash(
                file
            )

            expected = self.records[file]

            if current == expected:

                print(
                    "✓ File unchanged:",
                    file
                )

                return True

            print(
                "⚠ File changed:",
                file
            )

            return False

        except OSError as error:

            print(
                f"Integrity check failed: {error}"
            )

            return False
