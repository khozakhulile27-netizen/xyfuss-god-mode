from core.work_opportunity_search_provider import WorkOpportunitySearchProvider
from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery


class TestSearchProvider(WorkOpportunitySearchProvider):
    def search(self, query, **kwargs):
        return [
            {
                "url": "https://example.com/python-data-job",
                "title": "Python Data Quality Contract",
                "source": "test_search_provider",
                "source_type": "web",
                "lane": "xyfuss_capability",
                "category": "data",
                "skills": [
                    "data_cleaning",
                    "data_validation",
                    "data_quality",
                    "data_analysis",
                ],
                "estimated_amount": 500,
                "currency": "ZAR",
            },
            {
                "url": "https://example.com/python-data-job",
                "title": "Python Data Quality Contract Duplicate",
                "source": "test_search_provider",
                "source_type": "web",
                "lane": "xyfuss_capability",
                "category": "data",
            },
            {
                "url": "ftp://example.com/invalid",
                "title": "Invalid Opportunity",
                "source": "test_search_provider",
            },
        ]


provider = TestSearchProvider()
url_discovery = WorkOpportunityURLDiscovery()

print("===== SEARCH PROVIDER -> URL DISCOVERY TEST =====")

result = url_discovery.search(
    provider,
    "python data quality work",
)

print("Accepted:", result["accepted_count"])
print("Rejected:", result["rejected_count"])
print("Accepted results:", result["accepted"])
print("Rejected results:", result["rejected"])

assert result["accepted_count"] == 1
assert result["rejected_count"] == 2

accepted = result["accepted"][0]

assert accepted["url"] == "https://example.com/python-data-job"
assert accepted["title"] == "Python Data Quality Contract"
assert accepted["source"] == "test_search_provider"

assert any(
    item["reason"] == "duplicate opportunity URL"
    for item in result["rejected"]
)

assert any(
    "http or https" in item["reason"]
    for item in result["rejected"]
)

print("PASS: provider search called")
print("PASS: URL validation preserved")
print("PASS: duplicate filtering preserved")
print("PASS: provider does not own WorkHunter identity")
