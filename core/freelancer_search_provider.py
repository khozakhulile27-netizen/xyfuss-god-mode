import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from core.external_provider_credentials import ExternalProviderCredentials
from core.work_opportunity_search_provider import WorkOpportunitySearchProvider


class FreelancerSearchProvider(WorkOpportunitySearchProvider):
    """Authenticated, read-only Freelancer.com project search provider."""

    VERSION = 1
    PROVIDER_NAME = "freelancer"
    SOURCE_TYPE = "freelancer_api"
    ACTIVE_PROJECTS_PATH = "/api/projects/0.1/projects/active/"

    def __init__(self, configuration, credentials=None):
        if configuration is None:
            raise ValueError("configuration is required.")

        self.configuration = configuration

        if credentials is None:
            environment_variable = configuration.get(
                "freelancer_token_environment_variable",
                "XYFUSS_FREELANCER_ACCESS_TOKEN",
            )
            credentials = ExternalProviderCredentials(
                environment_variable
            )

        self.credentials = credentials
        self.last_search = None

    def search(self, query, **kwargs):
        query = str(query or "").strip()
        if not query:
            raise ValueError("search query is required.")

        enabled = self.configuration.get(
            "freelancer_enabled",
            False,
        )

        if not enabled:
            raise RuntimeError(
                "Freelancer search provider is disabled."
            )

        base_url = str(
            self.configuration.get(
                "freelancer_base_url",
                "https://www.freelancer.com",
            )
        ).strip().rstrip("/")

        timeout = self.configuration.get(
            "freelancer_timeout",
            15,
        )

        max_results = self.configuration.get(
            "freelancer_max_results",
            20,
        )

        if (
            not isinstance(timeout, int)
            or isinstance(timeout, bool)
            or timeout < 1
        ):
            raise ValueError(
                "freelancer_timeout must be a positive integer"
            )

        if (
            not isinstance(max_results, int)
            or isinstance(max_results, bool)
            or max_results < 1
        ):
            raise ValueError(
                "freelancer_max_results must be a positive integer"
            )

        requested_limit = kwargs.get(
            "max_results",
            max_results,
        )

        try:
            requested_limit = int(requested_limit)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "max_results must be a positive integer"
            ) from exc

        if requested_limit < 1:
            raise ValueError(
                "max_results must be a positive integer"
            )

        limit = min(
            requested_limit,
            max_results,
        )

        offset = kwargs.get("offset", 0)

        try:
            offset = int(offset)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "offset must be a non-negative integer"
            ) from exc

        if offset < 0:
            raise ValueError(
                "offset must be a non-negative integer"
            )

        params = {
            "query": query,
            "full_description": "true",
            "job_details": "true",
            "limit": limit,
            "offset": offset,
        }

        optional_parameters = (
            "project_types",
            "project_upgrades",
            "contest_upgrades",
            "min_avg_price",
            "max_avg_price",
            "min_avg_hourly_rate",
            "max_avg_hourly_rate",
            "min_price",
            "max_price",
            "min_hourly_rate",
            "max_hourly_rate",
            "countries",
            "languages",
            "from_time",
            "to_time",
            "sort_field",
            "reverse_sort",
            "or_search_query",
        )

        for key in optional_parameters:
            if key in kwargs and kwargs[key] is not None:
                params[key] = kwargs[key]

        url = (
            f"{base_url}{self.ACTIVE_PROJECTS_PATH}"
            f"?{urlencode(params, doseq=True)}"
        )

        token = self.credentials.require()

        request = Request(
            url,
            headers={
                "Freelancer-OAuth-V1": token,
                "Accept": "application/json",
                "User-Agent": "Xyfuss-God-Mode/1.0",
            },
            method="GET",
        )

        try:
            with urlopen(
                request,
                timeout=timeout,
            ) as response:
                payload = json.loads(
                    response.read().decode("utf-8")
                )
        except HTTPError as exc:
            raise RuntimeError(
                f"Freelancer HTTP error: {exc.code}"
            ) from exc
        except URLError as exc:
            raise RuntimeError(
                f"Freelancer connection error: {exc.reason}"
            ) from exc
        except TimeoutError as exc:
            raise RuntimeError(
                "Freelancer request timed out."
            ) from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "Freelancer returned invalid JSON."
            ) from exc

        if not isinstance(payload, dict):
            raise RuntimeError(
                "Freelancer returned an invalid response."
            )

        if payload.get("status") != "success":
            raise RuntimeError(
                "Freelancer returned an unsuccessful response."
            )

        result = payload.get("result")

        if not isinstance(result, dict):
            raise RuntimeError(
                "Freelancer response is missing result data."
            )

        projects = result.get("projects")

        if not isinstance(projects, list):
            raise RuntimeError(
                "Freelancer response is missing projects."
            )

        opportunities = []

        for project in projects:
            if not isinstance(project, dict):
                continue

            if project.get("deleted") is True:
                continue

            project_id = project.get("id")
            title = str(
                project.get("title") or ""
            ).strip()
            project_url = str(
                project.get("seo_url") or ""
            ).strip()

            if not project_id or not title or not project_url:
                continue

            if project_url.startswith("/"):
                project_url = (
                    f"{base_url}{project_url}"
                )

            description = project.get("description")
            if description is None:
                description = project.get(
                    "preview_description",
                    "",
                )

            description = str(
                description or ""
            ).strip()

            currency = project.get("currency")
            if not isinstance(currency, dict):
                currency = {}

            currency_code = str(
                currency.get("code") or "USD"
            ).strip().upper()

            budget = project.get("budget")
            if not isinstance(budget, dict):
                budget = {}

            minimum = budget.get("minimum", 0)
            maximum = budget.get(
                "maximum",
                minimum,
            )

            try:
                minimum = float(minimum or 0)
            except (TypeError, ValueError):
                minimum = 0.0

            try:
                maximum = float(maximum or 0)
            except (TypeError, ValueError):
                maximum = minimum

            estimated_amount = max(
                minimum,
                maximum,
            )

            metadata = {
                "provider": self.PROVIDER_NAME,
                "project_id": project_id,
                "owner_id": project.get("owner_id"),
                "project_status": project.get("status"),
                "project_type": project.get("type"),
                "bidperiod": project.get("bidperiod"),
                "budget": budget,
                "bid_stats": project.get("bid_stats"),
                "time_submitted": project.get(
                    "time_submitted"
                ),
                "time_updated": project.get(
                    "time_updated"
                ),
                "language": project.get("language"),
                "location": project.get("location"),
                "hireme": project.get("hireme"),
                "negotiated": project.get("negotiated"),
                "service_offering_id": project.get(
                    "service_offering_id"
                ),
                "search_query": query,
            }

            opportunities.append(
                {
                    "candidate_id": (
                        f"freelancer_{project_id}"
                    ),
                    "url": project_url,
                    "title": title,
                    "source": self.PROVIDER_NAME,
                    "source_type": self.SOURCE_TYPE,
                    "description": description,
                    "category": "",
                    "skills": [],
                    "estimated_amount": estimated_amount,
                    "currency": currency_code,
                    "metadata": metadata,
                }
            )

        self.last_search = {
            "query": query,
            "result_count": len(opportunities),
            "total_count": result.get(
                "total_count",
                len(opportunities),
            ),
        }

        return opportunities

    def status(self):
        return {
            "version": self.VERSION,
            "status": "ready",
            "provider": self.PROVIDER_NAME,
            "enabled": self.configuration.get(
                "freelancer_enabled",
                False,
            ),
            "base_url": self.configuration.get(
                "freelancer_base_url",
                "",
            ),
            "has_last_search": self.last_search is not None,
            "credentials": self.credentials.status(),
        }
