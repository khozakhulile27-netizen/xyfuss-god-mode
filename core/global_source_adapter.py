from datetime import datetime


class GlobalSourceAdapter:
    """
    Adapter foundation for Xyfuss global knowledge discovery.

    This layer does not directly collect external information.
    It converts discovery requests and registered sources into
    controlled discovery jobs.

    Actual external connectors can be added later without changing
    the discovery, evidence, synthesis, or memory layers.
    """

    VERSION = 1

    def __init__(self):
        self.jobs = []
        self.last_job = None

    def create_job(
        self,
        request,
        source,
    ):
        """
        Create a controlled discovery job for one registered source.
        """

        if not isinstance(request, dict):
            raise TypeError("request must be a dictionary.")

        if not isinstance(source, dict):
            raise TypeError("source must be a dictionary.")

        topic = str(
            request.get("topic", "")
        ).strip()

        objective = str(
            request.get("objective", "")
        ).strip()

        source_name = str(
            source.get("name", "")
        ).strip()

        source_type = str(
            source.get("source_type", "")
        ).strip()

        if not topic:
            raise ValueError("Discovery request topic is required.")

        if not objective:
            raise ValueError(
                "Discovery request objective is required."
            )

        if not source_name:
            raise ValueError("Source name is required.")

        job = {
            "type": "global_discovery_job",
            "topic": topic,
            "objective": objective,
            "categories": list(
                request.get("categories", [])
            ),
            "priority": request.get(
                "priority",
                "normal",
            ),
            "source": {
                "name": source_name,
                "source_type": source_type,
                "public": bool(
                    source.get(
                        "public",
                        True,
                    )
                ),
            },
            "status": "READY",
            "created_at": datetime.now().isoformat(),
        }

        self.jobs.append(job)
        self.last_job = job

        return job

    def select_sources(
        self,
        request,
        sources,
    ):
        """
        Select registered sources that are potentially relevant.

        This is source routing only. It does not claim that a source
        contains useful information.
        """

        if not isinstance(request, dict):
            raise TypeError("request must be a dictionary.")

        if not isinstance(sources, (list, tuple)):
            raise TypeError(
                "sources must be a list or tuple."
            )

        categories = {
            str(category).strip().lower()
            for category in request.get(
                "categories",
                [],
            )
            if str(category).strip()
        }

        selected = []

        for source in sources:
            if not isinstance(source, dict):
                continue

            if not source.get("public", True):
                continue

            source_type = str(
                source.get(
                    "source_type",
                    "",
                )
            ).strip().lower()

            description = str(
                source.get(
                    "description",
                    "",
                )
            ).strip().lower()

            source_relevance = {
                "documentation": {
                    "software_engineering",
                    "reliability",
                    "artificial_intelligence",
                    "security",
                    "dependency_management",
                },
                "open_source": {
                    "software_engineering",
                    "reliability",
                    "artificial_intelligence",
                    "security",
                    "dependency_management",
                    "robotics",
                },
                "research": {
                    "software_engineering",
                    "reliability",
                    "artificial_intelligence",
                    "robotics",
                    "security",
                },
                "community": {
                    "software_engineering",
                    "reliability",
                    "artificial_intelligence",
                    "security",
                },
                "web": {
                    "general",
                    "software_engineering",
                    "reliability",
                    "artificial_intelligence",
                },
            }

            relevant_categories = source_relevance.get(
                source_type,
                set(),
            )

            if (
                not categories
                or source_type in categories
                or bool(categories.intersection(
                    relevant_categories
                ))
                or any(
                    category in description
                    for category in categories
                )
            ):
                selected.append(source)

        return selected

    def build_jobs(
        self,
        request,
        sources,
    ):
        """
        Build discovery jobs for all selected public sources.
        """

        selected = self.select_sources(
            request,
            sources,
        )

        jobs = [
            self.create_job(
                request=request,
                source=source,
            )
            for source in selected
        ]

        return jobs

    def status(self):
        return {
            "version": self.VERSION,
            "jobs": len(self.jobs),
            "has_last_job": self.last_job is not None,
        }
