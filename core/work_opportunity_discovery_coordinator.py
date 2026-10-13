from datetime import datetime


class WorkOpportunityDiscoveryCoordinator:
    """
    Coordinates the existing work-opportunity discovery components.

    Pipeline:

        search provider
            -> URL discovery
            -> normalized accepted results
            -> WorkOpportunityDiscovery
            -> WorkHunter / EvidenceEngine

    This component does not perform external search, page collection,
    legitimacy verification, application, contact, payment, or execution.
    """

    VERSION = 1

    def __init__(
        self,
        search_provider,
        url_discovery,
        work_discovery,
        search_providers=None,
    ):
        if search_provider is None:
            raise ValueError("search_provider is required.")

        if url_discovery is None:
            raise ValueError("url_discovery is required.")

        if work_discovery is None:
            raise ValueError("work_discovery is required.")

        self.search_provider = search_provider
        self.search_providers = dict(search_providers or {})
        self.search_providers.setdefault("default", search_provider)
        self.url_discovery = url_discovery
        self.work_discovery = work_discovery

        self.runs = []
        self.last_run = None

    def _select_search_provider(self, provider=None):
        """Select a registered search provider without changing the pipeline."""
        if provider is None:
            return self.search_provider

        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("provider must be a non-empty string.")

        provider_name = provider.strip()
        selected = self.search_providers.get(provider_name)

        if selected is None:
            raise ValueError(
                f"Unknown search provider: {provider_name}"
            )

        return selected

    def discover(self, query, **kwargs):
        """
        Run the complete search-to-investigation pipeline.

        The search provider owns external search.
        URL discovery owns normalization and deduplication.
        WorkOpportunityDiscovery owns page collection,
        evidence creation, observations, and WorkHunter handoff.
        """
        query = str(query or "").strip()

        if not query:
            raise ValueError("query is required.")

        provider_name = kwargs.pop("provider", None)
        selected_provider = self._select_search_provider(provider_name)

        try:
            search_result = self.url_discovery.search(
                selected_provider,
                query,
                **kwargs,
            )
        except Exception as exc:
            error_message = str(exc)
            run = {
                "status": "failed",
                "query": query,
                "provider": provider_name or "default",
                "searched_count": 0,
                "accepted_count": 0,
                "rejected_count": 0,
                "investigated_count": 0,
                "failure_count": 1,
                "investigations": [],
                "failures": [
                    {
                        "stage": "search",
                        "error": error_message,
                    }
                ],
                "error": error_message,
                "completed_at": datetime.now().isoformat(),
            }
            self.runs.append(run)
            self.last_run = run
            return run

        accepted = search_result.get("accepted", [])

        investigations = []
        failures = []

        for opportunity in accepted:
            try:
                result = self.work_discovery.discover_url(
                    url=opportunity["url"],
                    lane=(
                        opportunity["lane"]
                        if opportunity.get("lane") in self.work_discovery.work_hunter.VALID_LANES
                        else None
                    ),
                    title=opportunity["title"],
                    source_name=opportunity["source"],
                    source_type=opportunity["source_type"],
                    provider_description=opportunity.get(
                        "description",
                        "",
                    ),
                    category=opportunity.get("category"),
                    skills=opportunity.get("skills", []),
                    estimated_amount=opportunity.get(
                        "estimated_amount",
                        0,
                    ),
                    currency=opportunity.get(
                        "currency",
                        "ZAR",
                    ),
                    metadata=opportunity.get(
                        "metadata",
                        {},
                    ),
                )

                investigations.append(result)

            except (KeyError, TypeError, ValueError, RuntimeError) as exc:
                failures.append(
                    {
                        "opportunity": opportunity,
                        "error": str(exc),
                    }
                )

        run = {
            "status": "completed",
            "query": query,
            "searched_count": search_result.get(
                "accepted_count",
                0,
            ) + search_result.get(
                "rejected_count",
                0,
            ),
            "accepted_count": search_result.get(
                "accepted_count",
                0,
            ),
            "rejected_count": search_result.get(
                "rejected_count",
                0,
            ),
            "investigated_count": len(investigations),
            "failure_count": len(failures),
            "investigations": investigations,
            "failures": failures,
            "completed_at": datetime.now().isoformat(),
        }

        self.runs.append(run)
        self.last_run = run

        return run

    def status(self):
        return {
            "version": self.VERSION,
            "runs": len(self.runs),
            "has_last_run": self.last_run is not None,
            "providers": sorted(self.search_providers.keys()),
        }
