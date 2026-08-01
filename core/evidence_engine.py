from datetime import datetime
import uuid


class EvidenceEngine:

    """
    Xyfuss Evidence Engine

    Purpose:
    Transform observations into structured evidence records.

    The Evidence Engine does not make decisions.
    It helps Xyfuss understand:
    - What happened?
    - What supports the conclusion?
    - How confident are we?
    - Has it been verified?
    """

    def __init__(self, registry):

        self.registry = registry

        self.records = []

        self.confidence_levels = {
            "HIGH",
            "MEDIUM",
            "LOW",
        }

        self.classifications = {
            "observation",
            "evidence",
            "assumption",
            "unknown",
            "prediction",
        }


    # ================================================
    # CREATE EVIDENCE RECORD
    # ================================================

    def create_record(
        self,
        source,
        observation,
        classification="observation",
        confidence="LOW",
        supporting_evidence=None,
        verification=None,
        related_decision=None,
        outcome=None,
    ):

        classification = classification.lower()
        confidence = confidence.upper()

        if classification not in self.classifications:

            raise ValueError(
                f"Invalid classification: {classification}"
            )

        if confidence not in self.confidence_levels:

            raise ValueError(
                f"Invalid confidence: {confidence}"
            )

        record = {

            "id": str(uuid.uuid4()),

            "timestamp": (
                datetime.now().isoformat()
            ),

            "source": source,

            "observation": observation,

            "classification": classification,

            "confidence": confidence,

            "supporting_evidence": (
                supporting_evidence
                if supporting_evidence
                else []
            ),

            "verification": verification,

            "related_decision": related_decision,

            "outcome": outcome,
        }


        self.records.append(record)

        return record



    # ================================================
    # GET RECORDS
    # ================================================

    def get_records(self):

        return self.records



    # ================================================
    # SHOW EVIDENCE
    # ================================================

    def show_records(self):

        print(
            "\n===== XYFUSS EVIDENCE RECORDS ====="
        )

        if not self.records:

            print(
                "No evidence records available."
            )

            return


        for record in self.records:

            print("\n----------------------------")

            print(
                "ID:",
                record["id"]
            )

            print(
                "Source:",
                record["source"]
            )

            print(
                "Observation:",
                record["observation"]
            )

            print(
                "Classification:",
                record["classification"]
            )

            print(
                "Confidence:",
                record["confidence"]
            )

            print(
                "Verification:",
                record["verification"]
            )



    # ================================================
    # SERVICE DISCOVERY
    # ================================================

    def available_sources(self):

        if not self.registry:

            return []


        services = getattr(
            self.registry,
            "services",
            {}
        )


        return list(
            services.keys()
        )



    # ================================================
    # STATUS
    # ================================================

    def status(self):

        return {

            "records": len(
                self.records
            ),

            "confidence_levels": list(
                self.confidence_levels
            ),

            "classifications": list(
                self.classifications
            ),

        }
