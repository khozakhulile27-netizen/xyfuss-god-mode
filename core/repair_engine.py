from pathlib import Path
from datetime import datetime
from copy import deepcopy


class RepairEngine:
    """
    Controlled repair layer for Xyfuss.

    Responsibilities:
    - receive a diagnosed problem
    - build a repair proposal
    - validate the proposed target
    - keep an audit trail
    - prepare execution through the Execution Engine

    Destructive or irreversible changes require explicit approval.
    """

    VERSION = 1

    def __init__(self, project_path="."):
        self.project_path = Path(project_path).resolve()

        self.state = {
            "prepared": False,
            "approved": False,
            "executed": False,
            "verified": False,
        }

        self.last_repair = None
        self.audit_log = []

    def prepare(
        self,
        problem,
        target_file,
        proposed_change,
        reason="",
    ):
        """
        Prepare a repair proposal without modifying files.
        """

        target = (self.project_path / target_file).resolve()

        if not self._inside_project(target):
            raise ValueError(
                "Repair target must remain inside the project."
            )

        if not target.exists():
            raise FileNotFoundError(
                f"Repair target does not exist: {target_file}"
            )

        repair = {
            "problem": str(problem),
            "target_file": str(target.relative_to(self.project_path)),
            "proposed_change": str(proposed_change),
            "reason": str(reason),
            "prepared_at": datetime.now().isoformat(),
            "status": "PROPOSED",
        }

        self.last_repair = repair
        self.state["prepared"] = True
        self.state["approved"] = False
        self.state["executed"] = False
        self.state["verified"] = False

        self._audit(
            "REPAIR_PROPOSED",
            repair,
        )

        return dict(repair)

    def approve(self):
        """
        Explicitly approve the current repair proposal.
        """

        if not self.last_repair:
            raise RuntimeError(
                "No repair proposal is available."
            )

        self.last_repair["status"] = "APPROVED"
        self.state["approved"] = True

        self._audit(
            "REPAIR_APPROVED",
            self.last_repair,
        )

        return self.last_repair

    def mark_executed(self, execution_result):
        """
        Record the result of an execution performed by
        the Execution Engine.
        """

        if not self.state["approved"]:
            raise PermissionError(
                "Repair must be explicitly approved before execution."
            )

        if not isinstance(execution_result, dict):
            raise TypeError(
                "Execution result must be a dictionary."
            )

        success = bool(
            execution_result.get("success", False)
        )

        self.state["executed"] = True

        self.last_repair["execution"] = execution_result
        self.last_repair["status"] = (
            "EXECUTED"
            if success
            else "EXECUTION_FAILED"
        )

        self._audit(
            "REPAIR_EXECUTED",
            self.last_repair,
        )

        return self.last_repair

    def verify(self, verification_result):
        """
        Record independent verification.
        """

        if not self.state["executed"]:
            raise RuntimeError(
                "Repair must be executed before verification."
            )

        if not isinstance(verification_result, dict):
            raise TypeError(
                "Verification result must be a dictionary."
            )

        verified = bool(
            verification_result.get("success", False)
        )

        self.state["verified"] = verified

        self.last_repair["verification"] = verification_result
        self.last_repair["status"] = (
            "VERIFIED"
            if verified
            else "VERIFICATION_FAILED"
        )

        self._audit(
            "REPAIR_VERIFIED",
            self.last_repair,
        )

        return self.last_repair

    def _inside_project(self, target):
        try:
            target.relative_to(self.project_path)
            return True
        except ValueError:
            return False

    def _audit(self, event, data):
        self.audit_log.append(
            {
                "event": event,
                "timestamp": datetime.now().isoformat(),
                "data": deepcopy(data),
            }
        )

    def audit(self):
        return list(self.audit_log)

    def status(self):
        return {
            "version": self.VERSION,
            "project_path": str(self.project_path),
            "state": dict(self.state),
            "has_repair": self.last_repair is not None,
            "audit_events": len(self.audit_log),
        }
