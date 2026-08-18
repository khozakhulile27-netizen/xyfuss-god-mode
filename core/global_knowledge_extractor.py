from datetime import datetime


class GlobalKnowledgeExtractor:
    """
    Extracts structured insights from cleaned external observations.

    This layer does not decide whether an insight is true.
    Evidence evaluation and multi-source synthesis happen later.
    """

    VERSION = 1

    def __init__(self):
        self.insights = []
        self.last_insight = None

    def extract(
        self,
        observation,
        topic,
        insight,
        importance="medium",
        capability="",
    ):
        """
        Convert one cleaned observation into a structured insight.
        """

        if not isinstance(observation, dict):
            raise TypeError(
                "observation must be a dictionary."
            )

        topic = str(topic).strip()
        insight = str(insight).strip()

        if not topic:
            raise ValueError(
                "topic is required."
            )

        if not insight:
            raise ValueError(
                "insight is required."
            )

        source = observation.get(
            "source",
            {},
        )

        record = {
            "type": "global_knowledge_insight",
            "topic": topic,
            "insight": insight,
            "importance": str(importance),
            "potential_capability": str(capability),
            "source": source,
            "status": "UNVERIFIED",
            "extracted_at": datetime.now().isoformat(),
        }

        self.insights.append(record)
        self.last_insight = record

        return record

    def validate_structure(self, insight):
        """
        Verify that an insight contains the information required
        for downstream evidence evaluation.
        """

        if not isinstance(insight, dict):
            raise TypeError(
                "insight must be a dictionary."
            )

        required = [
            "topic",
            "insight",
            "source",
            "potential_capability",
        ]

        missing = [
            field
            for field in required
            if not insight.get(field)
        ]

        valid = not missing

        if valid:
            insight["status"] = "READY_FOR_EVALUATION"
        else:
            insight["status"] = "INCOMPLETE"

        return {
            "valid": valid,
            "missing": missing,
            "insight": insight,
        }

    def status(self):
        return {
            "version": self.VERSION,
            "insights": len(self.insights),
            "has_last_insight": self.last_insight is not None,
        }
