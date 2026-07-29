import json
import os
import shutil
from datetime import datetime


class BackupManager:

    def __init__(self, backup_folder="backups"):
        self.backup_folder = backup_folder

        if not os.path.exists(self.backup_folder):
            os.makedirs(self.backup_folder)


    def backup_file(self, file_path):

        if not os.path.exists(file_path):
            print("File not found.")
            return

        name = os.path.basename(file_path)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        backup_name = f"{name}_{timestamp}"

        destination = os.path.join(
            self.backup_folder,
            backup_name
        )

        shutil.copy(file_path, destination)

        print("Backup created:")
        print(destination)


    def list_backups(self):

        print("\n===== XYFUSS BACKUPS =====")

        files = os.listdir(self.backup_folder)

        if not files:
            print("No backups found.")
            return

        for file in files:
            print("-", file)
