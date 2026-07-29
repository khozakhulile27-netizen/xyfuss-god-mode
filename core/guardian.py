from core.ownership import Ownership
from core.audit_log import AuditLog
from core.integrity import IntegrityChecker


class Guardian:

    def __init__(self):

        self.ownership = Ownership()
        self.audit = AuditLog()
        self.integrity = IntegrityChecker()


    def status(self):

        print("\n===== XYFUSS GUARDIAN STATUS =====")

        print("✓ Ownership System Active")
        print("✓ Audit Log Active")
        print("✓ Integrity Checker Active")


    def identity(self):

        self.ownership.show_identity()


    def history(self):

        self.audit.show_logs()


    def protect_file(self, file):

        self.integrity.track_file(file)

        self.audit.record(
            f"Protected file: {file}",
            "security"
        )


    def check_file(self, file):

        self.integrity.check_file(file)

        self.audit.record(
            f"Checked file: {file}",
            "security"
        )
