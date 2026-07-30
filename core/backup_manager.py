import json
import os
import shutil
import tarfile
from datetime import datetime


class BackupManager:

    def __init__(
        self,
        backup_folder="backups",
        project_root="."
    ):
        self.backup_folder = os.path.abspath(
            backup_folder
        )

        self.project_root = os.path.abspath(
            project_root
        )

        os.makedirs(
            self.backup_folder,
            exist_ok=True
        )

    # -------------------------------------------------
    # BACKUP ONE FILE
    # -------------------------------------------------

    def backup_file(self, file_path):

        source = os.path.abspath(file_path)

        if not os.path.exists(source):
            print("File not found.")
            return False

        if not os.path.isfile(source):
            print("Path is not a file.")
            return False

        name = os.path.basename(source)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        backup_name = (
            f"{name}_{timestamp}"
        )

        destination = os.path.join(
            self.backup_folder,
            backup_name
        )

        try:

            shutil.copy2(
                source,
                destination
            )

            print(
                "Backup created:"
            )

            print(destination)

            return True

        except OSError as error:

            print(
                f"Backup failed: {error}"
            )

            return False

    # -------------------------------------------------
    # CREATE PROJECT SNAPSHOT
    # -------------------------------------------------

    def create_snapshot(
        self,
        reason="manual"
    ):

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        safe_reason = (
            reason.strip()
            .lower()
            .replace(" ", "_")
        )

        if not safe_reason:
            safe_reason = "manual"

        snapshot_name = (
            f"snapshot_{timestamp}_{safe_reason}"
        )

        archive_name = (
            f"{snapshot_name}.tar.gz"
        )

        archive_path = os.path.join(
            self.backup_folder,
            archive_name
        )

        metadata_path = os.path.join(
            self.backup_folder,
            f"{snapshot_name}.json"
        )

        try:

            with tarfile.open(
                archive_path,
                "w:gz"
            ) as archive:

                for root, dirs, files in os.walk(
                    self.project_root
                ):

                    relative_root = os.path.relpath(
                        root,
                        self.project_root
                    )

                    # Never include these directories.
                    dirs[:] = [
                        directory
                        for directory in dirs
                        if directory not in {
                            ".git",
                            "__pycache__",
                            "backups",
                        }
                    ]

                    for filename in files:

                        source = os.path.join(
                            root,
                            filename
                        )

                        relative_path = os.path.relpath(
                            source,
                            self.project_root
                        )

                        if (
                            "__pycache__"
                            in relative_path.split(
                                os.sep
                            )
                        ):
                            continue

                        archive.add(
                            source,
                            arcname=relative_path
                        )

            metadata = {
                "type": "project_snapshot",
                "name": snapshot_name,
                "reason": reason,
                "created": datetime.now().isoformat(),
                "project_root": self.project_root,
                "archive": archive_name,
            }

            with open(
                metadata_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    metadata,
                    file,
                    indent=4
                )

            print(
                "\n===== SNAPSHOT CREATED ====="
            )

            print(
                f"Reason: {reason}"
            )

            print(
                f"Archive: {archive_path}"
            )

            return archive_path

        except (
            OSError,
            tarfile.TarError
        ) as error:

            if os.path.exists(
                archive_path
            ):
                os.remove(
                    archive_path
                )

            print(
                f"Snapshot failed: {error}"
            )

            return None

    # -------------------------------------------------
    # LIST ALL BACKUPS
    # -------------------------------------------------

    def list_backups(self):

        print(
            "\n===== XYFUSS BACKUPS ====="
        )

        files = sorted(
            os.listdir(
                self.backup_folder
            )
        )

        if not files:
            print(
                "No backups found."
            )
            return

        for file in files:
            print(
                "-",
                file
            )

    # -------------------------------------------------
    # LIST PROJECT SNAPSHOTS
    # -------------------------------------------------

    def list_snapshots(self):

        print(
            "\n===== XYFUSS RESTORE POINTS ====="
        )

        snapshots = sorted(
            file
            for file in os.listdir(
                self.backup_folder
            )
            if file.startswith(
                "snapshot_"
            )
            and file.endswith(
                ".tar.gz"
            )
        )

        if not snapshots:

            print(
                "No restore points found."
            )

            return

        for snapshot in snapshots:
            print(
                "-",
                snapshot
            )

    # -------------------------------------------------
    # VERIFY SNAPSHOT
    # -------------------------------------------------

    def verify_snapshot(
        self,
        snapshot_path
    ):

        snapshot_path = os.path.abspath(
            snapshot_path
        )

        if not os.path.exists(
            snapshot_path
        ):
            print(
                "Snapshot not found."
            )
            return False

        try:

            with tarfile.open(
                snapshot_path,
                "r:gz"
            ) as archive:

                members = archive.getmembers()

                # Safety check against path traversal.
                for member in members:

                    member_path = os.path.abspath(
                        os.path.join(
                            self.project_root,
                            member.name
                        )
                    )

                    if not (
                        member_path == self.project_root
                        or member_path.startswith(
                            self.project_root
                            + os.sep
                        )
                    ):

                        print(
                            "Unsafe snapshot detected."
                        )

                        return False

            print(
                "Snapshot verification passed."
            )

            return True

        except (
            OSError,
            tarfile.TarError
        ) as error:

            print(
                f"Snapshot verification failed: "
                f"{error}"
            )

            return False

    # -------------------------------------------------
    # RESTORE PROJECT SNAPSHOT
    # -------------------------------------------------

    def restore_snapshot(
        self,
        snapshot_path
    ):

        snapshot_path = os.path.abspath(
            snapshot_path
        )

        if not self.verify_snapshot(
            snapshot_path
        ):
            return False

        try:

            with tarfile.open(
                snapshot_path,
                "r:gz"
            ) as archive:

                members = archive.getmembers()

                for member in members:

                    destination = os.path.abspath(
                        os.path.join(
                            self.project_root,
                            member.name
                        )
                    )

                    if not (
                        destination == self.project_root
                        or destination.startswith(
                            self.project_root
                            + os.sep
                        )
                    ):

                        print(
                            "Unsafe restore path detected."
                        )

                        return False

                archive.extractall(
                    self.project_root,
                    filter="data"
                )

            print(
                "\n===== RESTORE COMPLETE ====="
            )

            print(
                snapshot_path
            )

            return True

        except (
            OSError,
            tarfile.TarError
        ) as error:

            print(
                f"Restore failed: {error}"
            )

            return False
