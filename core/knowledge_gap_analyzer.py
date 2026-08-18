from datetime import datetime


class KnowledgeGapAnalyzer:
    """
    Identify knowledge gaps that may be useful for Xyfuss.

    This layer does not collect external information and does not
    automatically modify memory. It only converts known capabilities
    and known knowledge into structured research gaps.
    """

    VERSION = 1

    def __init__(self):
        self.gaps = []
        self.last_gap = None

    def analyze(
        self,
        capability,
        known_knowledge=None,
        desired_outcome="",
        importance="normal",
    ):
        capability = str(capability).strip()
        desired_outcome = str(desired_outcome).strip()

        if not capability:
            raise ValueError("capability is required.")

        if known_knowledge is None:
            known_knowledge = []

        if not isinstance(known_knowledge, (list, tuple)):
            raise TypeError(
                "known_knowledge must be a list or tuple."
            )

        normalized = [
            str(item).strip()
            for item in known_knowledge
            if str(item).strip()
        ]

        if normalized:
            gap_type = "knowledge_completion"
            reason = (
                "Existing knowledge is available, but additional "
                "information may improve the capability."
            )
        else:
            gap_type = "knowledge_missing"
            reason = (
                "No relevant knowledge was supplied for this "
                "capability."
            )

        gap = {
            "type": "knowledge_gap",
            "capability": capability,
            "known_knowledge": normalized,
            "desired_outcome": desired_outcome,
            "importance": str(importance).strip(),
            "gap_type": gap_type,
            "reason": reason,
            "status": "IDENTIFIED",
            "created_at": datetime.now().isoformat(),
        }

        self.gaps.append(gap)
        self.last_gap = gap

        return gap

    def validate(self, gap):
        if not isinstance(gap, dict):
            raise TypeError(
                "gap must be a dictionary."
            )

        required = [
            "capability",
            "gap_type",
            "reason",
            "status",
        ]

        missing = [
            field
            for field in required
            if not str(gap.get(field, "")).strip()
        ]

        return {
            "valid": not missing,
            "missing": missing,
        }

    def status(self):
        return {
            "version": self.VERSION,
            "gaps": len(self.gaps),
            "has_last_gap": self.last_gap is not None,
        }
