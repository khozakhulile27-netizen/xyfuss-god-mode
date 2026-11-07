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

    def discover_many(self, queries, **kwargs):
        """Search several focused queries and investigate unique listings once."""
        if isinstance(queries, str):
            queries = [queries]

        queries = [str(query or "").strip() for query in queries]
        queries = [query for query in queries if query]

        if not queries:
            raise ValueError("at least one query is required.")

        provider_name = kwargs.pop("provider", None)
        selected_provider = self._select_search_provider(provider_name)
        provider_label = provider_name or "default"

        accepted = []
        seen_urls = set()
        seen_candidate_ids = set()
        failures = []
        searched_count = 0
        rejected_count = 0
        successful_queries = 0

        for query in queries:
            try:
                search_result = self.url_discovery.search(
                    selected_provider,
                    query,
                    **kwargs,
                )
                successful_queries += 1
            except Exception as exc:
                failures.append({
                    "stage": "search",
                    "query": query,
                    "error": str(exc),
                })
                continue

            batch_accepted = search_result.get("accepted", [])
            batch_rejected = search_result.get("rejected", [])

            searched_count += search_result.get(
                "accepted_count", len(batch_accepted)
            ) + search_result.get(
                "rejected_count", len(batch_rejected)
            )
            rejected_count += search_result.get(
                "rejected_count", len(batch_rejected)
            )

            for opportunity in batch_accepted:
                if not isinstance(opportunity, dict):
                    rejected_count += 1
                    failures.append({
                        "stage": "deduplication",
                        "query": query,
                        "error": "Accepted listing was not a dictionary.",
                    })
                    continue

                url = str(opportunity.get("url") or "").strip()
                candidate_id = str(opportunity.get("candidate_id") or "").strip()
                if (
                    not url
                    or url in seen_urls
                    or (
                        candidate_id
                        and candidate_id in seen_candidate_ids
                    )
                ):
                    rejected_count += 1
                    continue

                seen_urls.add(url)
                if candidate_id:
                    seen_candidate_ids.add(candidate_id)
                accepted.append(opportunity)

        investigations = []

        for opportunity in accepted:
            try:
                result = self.work_discovery.discover_url(
                    url=opportunity["url"],
                    lane=(
                        opportunity["lane"]
                        if opportunity.get("lane") in
                        self.work_discovery.work_hunter.VALID_LANES
                        else None
                    ),
                    title=opportunity["title"],
                    source_name=opportunity["source"],
                    source_type=opportunity["source_type"],
                    provider_description=opportunity.get("description", ""),
                    category=opportunity.get("category"),
                    skills=opportunity.get("skills", []),
                    estimated_amount=opportunity.get("estimated_amount", 0),
                    currency=opportunity.get("currency", "ZAR"),
                    metadata=opportunity.get("metadata", {}),
                )
                investigations.append(result)
            except (KeyError, TypeError, ValueError, RuntimeError) as exc:
                failures.append({
                    "stage": "investigation",
                    "opportunity": opportunity,
                    "error": str(exc),
                })

        if successful_queries == 0:
            status = "failed"
        elif failures:
            status = "partial"
        else:
            status = "completed"

        run = {
            "status": status,
            "queries": queries,
            "provider": provider_label,
            "successful_query_count": successful_queries,
            "searched_count": searched_count,
            "accepted_count": len(accepted),
            "rejected_count": rejected_count,
            "investigated_count": len(investigations),
            "failure_count": len(failures),
            "investigations": investigations,
            "failures": failures,
            "completed_at": datetime.now().isoformat(),
        }

        if status == "failed":
            run["error"] = (
                "All search queries failed."
                if failures
                else "No search queries completed successfully."
            )

        self.runs.append(run)
        self.last_run = run
        return run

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

            except Exception as exc:
                failures.append(
                    {
                        "opportunity": opportunity,
                        "error": str(exc),
                    }
                )

        accepted_count = search_result.get(
            "accepted_count",
            len(accepted),
        )
        rejected_count = search_result.get(
            "rejected_count",
            0,
        )

        if failures:
            status = "partial" if investigations else "failed"
        else:
            status = "completed"

        run = {
            "status": status,
            "query": query,
            "provider": provider_name or "default",
            "searched_count": accepted_count + rejected_count,
            "accepted_count": accepted_count,
            "rejected_count": rejected_count,
            "investigated_count": len(investigations),
            "failure_count": len(failures),
            "investigations": investigations,
            "failures": failures,
            "completed_at": datetime.now().isoformat(),
        }

        if status == "failed" and failures:
            run["error"] = (
                "All accepted listings failed investigation."
            )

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
