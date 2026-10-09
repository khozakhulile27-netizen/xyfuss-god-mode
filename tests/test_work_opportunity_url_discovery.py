import unittest

from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery


class TestWorkOpportunityURLDiscovery(unittest.TestCase):

    def test_search_result_description_provenance_is_preserved(self):
        discovery = WorkOpportunityURLDiscovery()

        result = discovery.normalize_result(
            {
                "url": "https://example.com/python-data-job",
                "title": "Python Data Quality Contract",
                "description": "Search engine snippet for this opportunity.",
                "source": "searxng",
                "source_type": "search_engine",
            }
        )

        self.assertEqual(
            result["description"],
            "Search engine snippet for this opportunity.",
        )
        self.assertEqual(
            result["metadata"]["description_provenance"],
            "search_result",
        )


    def test_missing_compensation_is_marked_unknown(self):
        discovery = WorkOpportunityURLDiscovery()
        result = discovery.normalize_result({
            "url": "https://example.com/unpaid-details",
            "title": "Opportunity with no advertised pay",
        })

        self.assertEqual(result["estimated_amount"], 0)
        self.assertEqual(result["currency"], "ZAR")
        self.assertEqual(
            result["metadata"]["compensation"]["status"],
            "unknown",
        )
        self.assertIsNone(
            result["metadata"]["compensation"]["amount_min"],
        )
        self.assertIsNone(
            result["metadata"]["compensation"]["currency"],
        )

    def test_explicit_zar_compensation_is_preserved(self):
        discovery = WorkOpportunityURLDiscovery()
        result = discovery.normalize_result({
            "url": "https://example.com/paid-data-work",
            "title": "Python Data Quality Contract",
            "estimated_amount": 500,
            "currency": "ZAR",
        })

        self.assertEqual(result["estimated_amount"], 500)
        self.assertEqual(result["currency"], "ZAR")
        compensation = result["metadata"]["compensation"]
        self.assertEqual(compensation["status"], "known")
        self.assertEqual(compensation["amount_min"], 500.0)
        self.assertEqual(compensation["amount_max"], 500.0)
        self.assertEqual(compensation["currency"], "ZAR")

    def test_amount_without_currency_is_not_assumed_to_be_zar(self):
        discovery = WorkOpportunityURLDiscovery()
        result = discovery.normalize_result({
            "url": "https://example.com/unspecified-currency",
            "title": "Contract with unspecified currency",
            "estimated_amount": 500,
        })

        compensation = result["metadata"]["compensation"]
        self.assertEqual(compensation["status"], "unknown_currency")
        self.assertEqual(compensation["amount_min"], 500.0)
        self.assertIsNone(compensation["currency"])

    def test_ambiguous_dollar_symbol_is_not_assumed_to_be_usd(self):
        discovery = WorkOpportunityURLDiscovery()
        result = discovery.normalize_result({
            "url": "https://example.com/dollar-rate",
            "title": "Contract with ambiguous dollar currency",
            "estimated_amount": 20,
            "currency": "$",
        })

        compensation = result["metadata"]["compensation"]
        self.assertEqual(compensation["status"], "ambiguous_currency")
        self.assertEqual(compensation["amount_min"], 20.0)
        self.assertIsNone(compensation["currency"])
        self.assertEqual(compensation["currency_symbol"], "$")



    def test_unsupported_currency_code_is_not_marked_known(self):
        discovery = WorkOpportunityURLDiscovery()
        result = discovery.normalize_result({
            "url": "https://example.com/unsupported-currency",
            "title": "Contract with unrecognized currency",
            "estimated_amount": 500,
            "currency": "XYZ",
        })

        compensation = result["metadata"]["compensation"]
        self.assertEqual(compensation["status"], "ambiguous_currency")
        self.assertEqual(compensation["amount_min"], 500.0)
        self.assertEqual(compensation["amount_max"], 500.0)
        self.assertIsNone(compensation["currency"])
        self.assertEqual(compensation["currency_symbol"], "XYZ")

if __name__ == "__main__":
    unittest.main()
