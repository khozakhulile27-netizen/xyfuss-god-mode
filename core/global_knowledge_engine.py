from datetime import datetime
from hashlib import sha256


class GlobalKnowledgeEngine:
    """
    Global knowledge discovery foundation for Xyfuss.

    This layer transforms discovered information into structured
    knowledge rather than copying source material.

    It does not yet perform external collection.
    It establishes the safe knowledge representation and
    deduplication foundation first.
    """

    VERSION = 1

    def __init__(self):
        self.knowledge = []
        self.last_record = None

    def create_record(
        self,
        topic,
        knowledge,
        source,
        category="general",
        relevance="",
        capability="",
        confidence="unknown",
    ):
        topic = str(topic).strip()
        knowledge = str(knowledge).strip()
        source = str(source).strip()

        if not topic:
            raise ValueError("topic is required.")

        if not knowledge:
            raise ValueError("knowledge is required.")

        if not source:
            raise ValueError("source is required.")

        fingerprint_source = (
            topic.lower()
            + "|"
            + knowledge.lower()
            + "|"
            + source.lower()
        )

        fingerprint = sha256(
            fingerprint_source.encode("utf-8")
        ).hexdigest()

        record = {
            "id": fingerprint[:16],
            "type": "global_knowledge",
            "topic": topic,
            "knowledge": knowledge,
            "source": source,
            "category": str(category),
            "relevance": str(relevance),
            "potential_capability": str(capability),
            "confidence": str(confidence),
            "verified": False,
            "discovered_at": datetime.now().isoformat(),
        }

        self.last_record = record

        return record

    def add_source(
        self,
        record,
        source,
        source_type="unknown",
        observed_at=None,
    ):
        """
        Attach provenance to a knowledge record.

        Sources are evidence inputs. They are not copied into
        the knowledge itself.
        """

        if not isinstance(record, dict):
            raise TypeError(
                "record must be a dictionary."
            )

        source = str(source).strip()

        if not source:
            raise ValueError(
                "source is required."
            )

        provenance = record.setdefault(
            "provenance",
            [],
        )

        source_entry = {
            "source": source,
            "source_type": str(source_type),
            "observed_at": (
                observed_at
                if observed_at is not None
                else datetime.now().isoformat()
            ),
        }

        if source_entry not in provenance:
            provenance.append(
                source_entry
            )

        return record

    def source_count(self, record):
        """
        Return the number of independent provenance entries.
        """

        if not isinstance(record, dict):
            raise TypeError(
                "record must be a dictionary."
            )

        return len(
            record.get("provenance", [])
        )

    def synthesize(
        self,
        topic,
        knowledge,
        sources,
        category="general",
        relevance="",
        capability="",
        confidence="unknown",
    ):
        """
        Create one derived knowledge record from multiple sources.

        The supplied sources become provenance. The resulting
        knowledge is a synthesized statement, not copied source text.
        """

        if not isinstance(sources, (list, tuple)):
            raise TypeError(
                "sources must be a list or tuple."
            )

        if not sources:
            raise ValueError(
                "At least one source is required."
            )

        record = self.create_record(
            topic=topic,
            knowledge=knowledge,
            source="multi-source synthesis",
            category=category,
            relevance=relevance,
            capability=capability,
            confidence=confidence,
        )

        record["synthesis"] = {
            "method": "multi_source",
            "source_count": len(sources),
        }

        for source in sources:
            if isinstance(source, dict):
                self.add_source(
                    record,
                    source=source.get(
                        "source",
                        "",
                    ),
                    source_type=source.get(
                        "source_type",
                        "unknown",
                    ),
                    observed_at=source.get(
                        "observed_at",
                    ),
                )
            else:
                self.add_source(
                    record,
                    source=source,
                )

        return record

    def is_duplicate(self, record):
        if not isinstance(record, dict):
            raise TypeError(
                "record must be a dictionary."
            )

        record_id = record.get("id")

        if not record_id:
            return False

        return any(
            item.get("id") == record_id
            for item in self.knowledge
        )

    def store(self, record):
        if not isinstance(record, dict):
            raise TypeError(
                "record must be a dictionary."
            )

        if self.is_duplicate(record):
            return {
                "stored": False,
                "duplicate": True,
                "record": record,
            }

        self.knowledge.append(record)
        self.last_record = record

        return {
            "stored": True,
            "duplicate": False,
            "record": record,
        }

    def status(self):
        return {
            "version": self.VERSION,
            "records": len(self.knowledge),
            "has_last_record": self.last_record is not None,
        }
