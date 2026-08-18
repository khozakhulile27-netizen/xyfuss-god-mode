from datetime import datetime


class GlobalDiscoveryCoordinator:
    """
    Coordinates Xyfuss global knowledge discovery.

    Connects:
        discovery requests
        -> source network
        -> relevant source families
        -> discovery jobs

    This layer does not collect external content, evaluate evidence,
    or write knowledge into memory.
    """

    VERSION = 1

    def __init__(
        self,
        discovery,
        source_network,
        adapter,
    ):
        self.discovery = discovery
        self.source_network = source_network
        self.adapter = adapter

        self.runs = []
        self.last_run = None

    def coordinate_gap(
        self,
        gap,
        categories=None,
        priority=None,
    ):
        """
        Convert a validated knowledge gap into a controlled
        global discovery run.

        The knowledge gap determines what Xyfuss needs to learn.
        The existing coordinate() method remains responsible for
        source routing and discovery job creation.
        """

        if not isinstance(gap, dict):
            raise TypeError("gap must be a dictionary.")

        capability = str(
            gap.get("capability", "")
        ).strip()

        desired_outcome = str(
            gap.get("desired_outcome", "")
        ).strip()

        if not capability:
            raise ValueError(
                "Knowledge gap capability is required."
            )

        if not desired_outcome:
            raise ValueError(
                "Knowledge gap desired outcome is required."
            )

        if not categories:
            categories = [
                capability,
            ]

        selected_priority = priority

        if selected_priority is None:
            selected_priority = gap.get(
                "importance",
                "normal",
            )

        return self.coordinate(
            topic=capability,
            objective=desired_outcome,
            categories=categories,
            priority=selected_priority,
        )

    def coordinate(
        self,
        topic,
        objective,
        categories=None,
        priority="normal",
    ):
        """
        Create a controlled global discovery run.

        The coordinator determines which registered source families
        are relevant and creates discovery jobs for those sources.
        """

        request = self.discovery.create_request(
            topic=topic,
            objective=objective,
            categories=categories or [],
            priority=priority,
        )

        selected_families = []

        for category in request["categories"]:
            families = self.source_network.find_for_capability(
                category
            )

            for family in families:
                if family not in selected_families:
                    selected_families.append(family)

        sources = []

        for family in selected_families:
            for source_type in family.get(
                "source_types",
                [],
            ):
                sources.append(
                    {
                        "name": family["name"],
                        "source_type": source_type,
                        "description": family.get(
                            "description",
                            "",
                        ),
                        "public": True,
                    }
                )

        jobs = self.adapter.build_jobs(
            request=request,
            sources=sources,
        )

        run = {
            "type": "global_discovery_run",
            "request": request,
            "selected_families": selected_families,
            "source_count": len(sources),
            "job_count": len(jobs),
            "jobs": jobs,
            "created_at": datetime.now().isoformat(),
        }

        self.runs.append(run)
        self.last_run = run

        return run

    def status(self):
        return {
            "version": self.VERSION,
            "runs": len(self.runs),
            "has_last_run": self.last_run is not None,
        }
