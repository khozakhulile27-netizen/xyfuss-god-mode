"""Read-only live smoke test for the configured Himalayas jobs API.

This test discovers public listings only. It never applies, contacts employers,
accepts work, changes opportunity records, or executes a job.
"""
import json
import sys
from pathlib import Path

# Make the repository root importable when this file is run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.himalayas_search_provider import HimalayasSearchProvider


def main():
    provider = HimalayasSearchProvider(
        configuration={
            "himalayas_enabled": True,
            "himalayas_country": "ZA",
            "himalayas_max_results": 5,
        },
        timeout=15,
    )
    results = provider.search(
        "Python data quality",
        country="ZA",
        max_results=5,
    )
    status = provider.status()
    if status["status"] not in {"success", "partial", "cached"}:
        raise RuntimeError("Live provider did not report a successful request.")

    # Validate the returned public listing shape without printing application URLs.
    for item in results:
        if not item.get("title") or not item.get("candidate_id"):
            raise RuntimeError("Provider returned an incomplete opportunity.")
        if item.get("metadata", {}).get("provider") != "himalayas":
            raise RuntimeError("Provider attribution is missing or incorrect.")

    print(json.dumps({
        "test": "live_himalayas_read_only_smoke",
        "status": status["status"],
        "country_filter": status["country"],
        "result_count": len(results),
        "listings": [
            {
                "title": item["title"],
                "geographic_eligibility": item["metadata"].get(
                    "geographic_eligibility", "unknown"
                ),
            }
            for item in results
        ],
        "external_actions_taken": False,
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({
            "test": "live_himalayas_read_only_smoke",
            "status": "failed",
            "error_type": type(exc).__name__,
            "external_actions_taken": False,
        }, indent=2))
        sys.exit(1)
