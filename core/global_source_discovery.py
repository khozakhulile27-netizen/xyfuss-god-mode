from datetime import datetime


class GlobalSourceDiscovery:
    """
    Source discovery foundation for Xyfuss.

    This layer describes and registers external information
    sources that may provide useful evidence.

    It does not copy source content and does not automatically
    trust discovered information.
    """

    VERSION = 1

    def __init__(self):
        self.sources = []
        self.last_source = None

    def register_source(
        self,
        name,
        source_type,
        description="",
        public=True,
    ):
        """
        Register an information source for future discovery.
        """

        name = str(name).strip()
        source_type = str(source_type).strip()

        if not name:
            raise ValueError("Source name is required.")

        if not source_type:
            raise ValueError("Source type is required.")

        source = {
            "name": name,
            "source_type": source_type,
            "description": str(description).strip(),
            "public": bool(public),
            "registered_at": datetime.now().isoformat(),
        }

        if not any(
            item["name"].lower() == name.lower()
            for item in self.sources
        ):
            self.sources.append(source)

        self.last_source = source

        return source

    def create_request(
        self,
        topic,
        objective,
        categories=None,
        priority="normal",
    ):
        """
        Create a structured request for external knowledge discovery.

        A request describes what Xyfuss wants to learn. It does not
        collect or trust information by itself.
        """

        topic = str(topic).strip()
        objective = str(objective).strip()

        if not topic:
            raise ValueError("Topic is required.")

        if not objective:
            raise ValueError("Objective is required.")

        if categories is None:
            categories = []

        if not isinstance(categories, (list, tuple)):
            raise TypeError(
                "categories must be a list or tuple."
            )

        request = {
            "topic": topic,
            "objective": objective,
            "categories": [
                str(category).strip()
                for category in categories
                if str(category).strip()
            ],
            "priority": str(priority).strip(),
            "created_at": datetime.now().isoformat(),
        }

        return request

    def create_finding(
        self,
        request,
        source,
        title,
        summary,
        url="",
        evidence_type="unknown",
        confidence="unknown",
    ):
        """
        Create a structured discovery finding.

        Findings preserve provenance and summaries without requiring
        Xyfuss to copy the original source content.
        """

        if not isinstance(request, dict):
            raise TypeError("request must be a dictionary.")

        title = str(title).strip()
        summary = str(summary).strip()
        source = str(source).strip()

        if not title:
            raise ValueError("Finding title is required.")

        if not summary:
            raise ValueError("Finding summary is required.")

        if not source:
            raise ValueError("Finding source is required.")

        finding = {
            "type": "discovery_finding",
            "request": {
                "topic": request.get("topic", ""),
                "objective": request.get("objective", ""),
                "categories": list(
                    request.get("categories", [])
                ),
                "priority": request.get(
                    "priority",
                    "normal",
                ),
            },
            "source": source,
            "title": title,
            "summary": summary,
            "url": str(url).strip(),
            "evidence_type": str(evidence_type).strip(),
            "confidence": str(confidence).strip(),
            "discovered_at": datetime.now().isoformat(),
        }

        return finding

    def validate_finding(self, finding):
        """
        Validate the minimum structure required for a discovery finding.

        Validation does not establish that the information is true.
        It only confirms that the finding contains usable provenance
        and discovery metadata.
        """

        if not isinstance(finding, dict):
            raise TypeError("finding must be a dictionary.")

        required = [
            "source",
            "title",
            "summary",
            "discovered_at",
        ]

        missing = [
            field
            for field in required
            if not str(finding.get(field, "")).strip()
        ]

        return {
            "valid": not missing,
            "missing": missing,
            "has_provenance": bool(
                str(finding.get("source", "")).strip()
            ),
            "has_summary": bool(
                str(finding.get("summary", "")).strip()
            ),
            "has_url": bool(
                str(finding.get("url", "")).strip()
            ),
        }

    def list_sources(self):
        """
        Return registered sources.
        """

        return list(self.sources)

    def status(self):
        return {
            "version": self.VERSION,
            "sources": len(self.sources),
            "has_last_source": self.last_source is not None,
        }
