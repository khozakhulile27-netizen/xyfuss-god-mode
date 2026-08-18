from datetime import datetime


class GlobalDiscoveryProcessor:
    """
    Converts discovery observations into structured findings.

    This layer does not automatically trust information and does not
    write to memory. It prepares information for later validation,
    synthesis, and evidence evaluation.
    """

    VERSION = 1

    def __init__(self):
        self.findings = []
        self.last_finding = None

    def process(
        self,
        job,
        observation,
        title,
        evidence_type="unknown",
        confidence="unknown",
        capability="",
    ):
        """
        Convert one discovery observation into a structured finding.
        """

        if not isinstance(job, dict):
            raise TypeError("job must be a dictionary.")

        if not isinstance(observation, dict):
            raise TypeError("observation must be a dictionary.")

        title = str(title).strip()

        if not title:
            raise ValueError("Finding title is required.")

        summary = str(
            observation.get("summary", "")
        ).strip()

        if not summary:
            raise ValueError(
                "Observation summary is required."
            )

        source = job.get("source", {})

        finding = {
            "type": "global_discovery_finding",
            "title": title,
            "summary": summary,
            "topic": job.get("topic", ""),
            "objective": job.get("objective", ""),
            "source": {
                "name": source.get("name", ""),
                "source_type": source.get(
                    "source_type",
                    "unknown",
                ),
            },
            "evidence_type": str(evidence_type),
            "confidence": str(confidence),
            "potential_capability": str(capability),
            "status": "UNVALIDATED",
            "processed_at": datetime.now().isoformat(),
        }

        self.findings.append(finding)
        self.last_finding = finding

        return finding

    def validate_structure(self, finding):
        """
        Check whether a finding contains the minimum information
        required for downstream validation.
        """

        if not isinstance(finding, dict):
            raise TypeError(
                "finding must be a dictionary."
            )

        required = [
            "title",
            "summary",
            "topic",
            "source",
            "evidence_type",
        ]

        missing = [
            field
            for field in required
            if not finding.get(field)
        ]

        valid = not missing

        if valid:
            finding["status"] = "STRUCTURALLY_VALID"
        else:
            finding["status"] = "INCOMPLETE"

        return {
            "valid": valid,
            "missing": missing,
            "finding": finding,
        }

    def status(self):
        return {
            "version": self.VERSION,
            "findings": len(self.findings),
            "has_last_finding": self.last_finding is not None,
        }
