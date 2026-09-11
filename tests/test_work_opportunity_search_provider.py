from core.work_opportunity_search_provider import WorkOpportunitySearchProvider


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
            }
        ]


provider = TestSearchProvider()

print("===== SEARCH PROVIDER INTERFACE TEST =====")

results = provider.search("data quality")

print("Result count:", len(results))
print("First URL:", results[0]["url"])
print("First title:", results[0]["title"])

assert len(results) == 1
assert results[0]["url"] == "https://example.com/python-data-job"
assert results[0]["source"] == "test_search_provider"

status = provider.status()
print("Status:", status)

assert status["version"] == 1

print("PASS: provider implements search contract")
print("PASS: structured opportunity result returned")
