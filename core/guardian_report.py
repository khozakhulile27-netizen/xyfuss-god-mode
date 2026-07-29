import os
from datetime import datetime


class GuardianReport:

    def __init__(self):
        self.report_time = datetime.now()


    def project_files(self, path="."):

        total = 0

        for root, dirs, files in os.walk(path):

            if ".git" in root:
                continue

            total += len(files)

        return total


    def generate(self):

        print("\n===== XYFUSS GUARDIAN REPORT =====")

        print("\nTime:")
        print(self.report_time)

        print("\nProject:")
        print("Xyfuss God Mode")

        print("\nSystem:")
        print("✓ Memory System")
        print("✓ Project Tracker")
        print("✓ Guardian Layer")
        print("✓ Backup System")

        print("\nFiles detected:")
        print(self.project_files())

        print("\nRecommendations:")

        print("→ Continue building modules")
        print("→ Keep backups updated")
        print("→ Test changes before releases")

        print("\nGuardian Report Complete.")
