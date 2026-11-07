from datetime import datetime


class WorkDiscoveryPolicy:
    """
    Select deterministic online-work discovery queries from
    currently available production work services.

    This policy only selects discovery intent. It does not accept
    opportunities, contact clients, spend money, execute work, or
    bypass approval controls.
    """

    VERSION = "1.0"

    _SERVICE_QUERIES = {
        "coding_work": [
            "legitimate remote Python software development freelance work",
            "legitimate remote Python debugging bug fixing freelance work",
            "legitimate remote Python testing freelance work",
            "legitimate remote AI coding task creation contract work",
            "legitimate remote AI code evaluation test design and grading rubric freelance work",
        ],
        "data_quality": [
            "legitimate remote data cleaning validation freelance work",
            "legitimate remote data analysis freelance work",
        ],
        "web_data_extraction": [
            "legitimate remote web data extraction contract work",
            "legitimate remote structured data scraping validation freelance work",
            "legitimate remote JSON-LD product data extraction project",
            "legitimate remote web data extraction data cleaning freelance work",
            "legitimate remote web scraping data validation freelance work",
        ],
    }

    def __init__(self, work_service_registry):
        if work_service_registry is None:
            raise ValueError("work_service_registry is required.")

        self.work_service_registry = work_service_registry

    def _production_services(self):
        services = []

        for service in self.work_service_registry.list():
            if not isinstance(service, dict):
                continue

            if str(service.get("status", "")).strip().lower() != "available":
                continue

            name = str(service.get("name", "")).strip().lower()

            if name not in self._SERVICE_QUERIES:
                continue

            services.append(service)

        return services

    def available_queries(self):
        queries = []

        for service in self._production_services():
            name = str(service.get("name", "")).strip().lower()

            for query in self._SERVICE_QUERIES.get(name, []):
                query = str(query).strip()

                if query and query not in queries:
                    queries.append(query)

        return queries

    def select_query(self, index=0):
        queries = self.available_queries()

        if not queries:
            return {
                "status": "hold",
                "reason": "No supported production work services are available.",
                "query": None,
            }

        try:
            index = int(index)
        except (TypeError, ValueError):
            index = 0

        index %= len(queries)

        return {
            "status": "selected",
            "query": queries[index],
            "query_index": index,
            "query_count": len(queries),
            "selected_at": datetime.now().isoformat(),
        }

    def status(self):
        return {
            "version": self.VERSION,
            "available_queries": len(self.available_queries()),
            "production_services": [
                service.get("name")
                for service in self._production_services()
            ],
        }
