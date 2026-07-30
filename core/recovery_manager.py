import os
from datetime import datetime


class RecoveryManager:

    def __init__(
        self,
        backup_manager=None,
        stability_manager=None,
    ):
        self.backup_manager = backup_manager
        self.stability_manager = stability_manager
        self.current_recovery_point = None

    # -------------------------------------------------
    # SERVICES
    # -------------------------------------------------

    def set_services(
        self,
        backup_manager=None,
        stability_manager=None,
    ):

        if backup_manager is not None:
            self.backup_manager = backup_manager

        if stability_manager is not None:
            self.stability_manager = stability_manager

    # -------------------------------------------------
    # CREATE RECOVERY POINT
    # -------------------------------------------------

    def create_recovery_point(
        self,
        reason="manual_recovery_point",
        update_last_known_good=True,
    ):

        if self.backup_manager is None:
            print(
                "Recovery Manager: Backup Manager unavailable."
            )
            return None

        snapshot = self.backup_manager.create_snapshot(
            reason
        )

        if snapshot is None:
            print(
                "Recovery point creation failed."
            )
            return None

        point = {
            "snapshot": snapshot,
            "reason": reason,
            "created": datetime.now().isoformat(),
        }

        self.current_recovery_point = point

        if (
            update_last_known_good
            and self.stability_manager is not None
        ):
            self.stability_manager.set_recovery_point(
                point
            )

        print(
            "\n===== RECOVERY POINT READY ====="
        )
        print(
            "Snapshot:",
            snapshot
        )

        return point

    # -------------------------------------------------
    # GET RECOVERY POINT
    # -------------------------------------------------

    def get_recovery_point(self):

        if self.current_recovery_point is not None:
            return self.current_recovery_point

        if self.stability_manager is not None:

            point = (
                self.stability_manager
                .get_recovery_point()
            )

            if point is not None:
                self.current_recovery_point = point

        return self.current_recovery_point

    # -------------------------------------------------
    # VERIFY SNAPSHOT
    # -------------------------------------------------

    def verify_recovery_point(
        self,
        snapshot=None
    ):

        if self.backup_manager is None:
            print(
                "Recovery Manager: Backup Manager unavailable."
            )
            return False

        if snapshot is None:

            point = self.get_recovery_point()

            if point is not None:
                snapshot = point.get(
                    "snapshot"
                )

        if not snapshot:
            print(
                "No recovery point is available."
            )
            return False

        verified = self.backup_manager.verify_snapshot(
            snapshot
        )

        if verified:
            print(
                "✓ Recovery point verified"
            )
        else:
            print(
                "✗ Recovery point verification failed"
            )

        return verified

    # -------------------------------------------------
    # RECOVERY READINESS
    # -------------------------------------------------

    def recovery_readiness(self):

        point = self.get_recovery_point()

        if not point:
            return {
                "ready": False,
                "reason": "No recovery point available.",
                "snapshot": None,
            }

        snapshot = point.get(
            "snapshot"
        )

        if not snapshot:
            return {
                "ready": False,
                "reason": "Recovery point has no snapshot.",
                "snapshot": None,
            }

        if not os.path.exists(snapshot):
            return {
                "ready": False,
                "reason": "Recovery snapshot does not exist.",
                "snapshot": snapshot,
            }

        verified = self.verify_recovery_point(
            snapshot
        )

        if not verified:
            return {
                "ready": False,
                "reason": "Recovery snapshot verification failed.",
                "snapshot": snapshot,
            }

        return {
            "ready": True,
            "reason": "Verified recovery point is available.",
            "snapshot": snapshot,
        }

    # -------------------------------------------------
    # SHOW READINESS
    # -------------------------------------------------

    def show_readiness(self):

        print(
            "\n===== RECOVERY READINESS ====="
        )

        result = self.recovery_readiness()

        print(
            "Ready:",
            result["ready"]
        )

        print(
            "Reason:",
            result["reason"]
        )

        if result.get("snapshot"):
            print(
                "Snapshot:",
                result["snapshot"]
            )

        return result

    # -------------------------------------------------
    # RESTORE
    # -------------------------------------------------

    def restore(
        self,
        snapshot=None,
        confirm=False
    ):

        if not confirm:
            print(
                "Recovery blocked."
            )
            print(
                "Explicit confirmation is required."
            )
            return False

        if self.backup_manager is None:
            print(
                "Recovery Manager: Backup Manager unavailable."
            )
            return False

        if snapshot is None:

            point = self.get_recovery_point()

            if point is not None:
                snapshot = point.get(
                    "snapshot"
                )

        if not snapshot:
            print(
                "No recovery snapshot available."
            )
            return False

        if not self.verify_recovery_point(
            snapshot
        ):
            print(
                "Recovery aborted: snapshot verification failed."
            )
            return False

        print(
            "\n===== RESTORING RECOVERY POINT ====="
        )

        result = self.backup_manager.restore_snapshot(
            snapshot
        )

        if not result:
            print(
                "✗ Restore failed."
            )
            return False

        print(
            "✓ Restore completed"
        )

        return True

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):

        print(
            "\n===== XYFUSS RECOVERY STATUS ====="
        )

        point = self.get_recovery_point()

        if not point:
            print(
                "No recovery point registered."
            )
            return

        snapshot = point.get(
            "snapshot"
        )

        print(
            "Snapshot:",
            snapshot
        )

        print(
            "Reason:",
            point.get(
                "reason",
                ""
            )
        )

        print(
            "Created:",
            point.get(
                "created",
                ""
            )
        )

        print(
            "Exists:",
            bool(
                snapshot
                and os.path.exists(snapshot)
            )
        )

        self.show_readiness()
