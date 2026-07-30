from core.ownership import Ownership
from core.audit_log import AuditLog
from core.integrity import IntegrityChecker


class Guardian:

    def __init__(
        self,
        audit_log=None,
        integrity=None,
        ownership=None
    ):

        self.ownership = (
            ownership
            if ownership is not None
            else Ownership()
        )

        self.audit = (
            audit_log
            if audit_log is not None
            else AuditLog()
        )

        self.integrity = (
            integrity
            if integrity is not None
            else IntegrityChecker()
        )

    def status(self):

        print(
            "\n===== XYFUSS GUARDIAN STATUS ====="
        )

        print(
            "✓ Ownership System Active"
        )

        print(
            "✓ Audit Log Active"
        )

        print(
            "✓ Integrity Checker Active"
        )

    def identity(self):

        self.ownership.show_identity()

    def history(self):

        self.audit.show_logs()

    def protect_file(self, file):

        result = self.integrity.track_file(
            file
        )

        self.audit.record(
            f"Protected file: {file}",
            "security",
            {
                "file": file,
                "success": result
            }
        )

        return result

    def check_file(self, file):

        result = self.integrity.check_file(
            file
        )

        self.audit.record(
            f"Checked file: {file}",
            "security",
            {
                "file": file,
                "passed": result
            }
        )

        return result
