import unittest

from core.commerce_lane_contract import CommerceLaneContract


class FakeCommerceOpportunity:
    def __init__(self):
        self.promotions = []

    def promote_opportunity(self, opportunity_id, **kwargs):
        self.promotions.append(
            {
                "opportunity_id": opportunity_id,
                "kwargs": kwargs,
            }
        )
        return True


class FakeWorkServiceMatcher:
    def __init__(self, result=None):
        self.result = result

    def best_match(self, opportunity):
        return self.result


class TestCommerceLaneContract(unittest.TestCase):
    def setUp(self):
        self.commerce = FakeCommerceOpportunity()
        self.matcher = FakeWorkServiceMatcher()
        self.contract = CommerceLaneContract(
            commerce_opportunity=self.commerce,
            work_service_matcher=self.matcher,
        )

    def valid_opportunity(self):
        return {
            "opportunity_id": "commerce-1",
            "lane": "commerce",
            "title": "Affiliate product opportunity",
            "source": "example",
            "url": "https://example.test/opportunity",
            "estimated_amount": 500,
        }

    def test_valid_commerce_opportunity(self):
        result = self.contract.validate(self.valid_opportunity())

        self.assertTrue(result["valid"])

    def test_non_commerce_opportunity_is_rejected(self):
        opportunity = self.valid_opportunity()
        opportunity["lane"] = "coding"

        result = self.contract.validate(opportunity)

        self.assertFalse(result["valid"])

    def test_work_hunter_metadata_lane_is_accepted(self):
        opportunity = self.valid_opportunity()
        opportunity.pop("lane")
        opportunity["metadata"] = {
            "work_hunter_lane": "commerce",
        }

        result = self.contract.validate(opportunity)

        self.assertTrue(result["valid"])

    def test_incomplete_commerce_opportunity_is_rejected(self):
        opportunity = self.valid_opportunity()
        del opportunity["url"]

        result = self.contract.validate(opportunity)

        self.assertFalse(result["valid"])
        self.assertIn("url", result["missing"])

    def test_no_matching_work_service_is_not_execution(self):
        result = self.contract.inspect(self.valid_opportunity())

        self.assertTrue(result["valid"])
        self.assertTrue(result["commerce_ready"])
        self.assertFalse(result["work_service"]["match"])

    def test_matching_work_service_is_reported_only(self):
        self.matcher.result = {
            "match": True,
            "service": "example_service",
            "executor": "example_executor",
        }

        result = self.contract.inspect(self.valid_opportunity())

        self.assertTrue(result["work_service"]["match"])
        self.assertEqual(
            result["work_service"]["service"],
            "example_service",
        )

    def test_promotion_delegates_to_existing_commerce_engine(self):
        result = self.contract.promote(
            "commerce-1",
            opportunity_type="affiliate",
            commission_rate=10,
        )

        self.assertTrue(result)
        self.assertEqual(len(self.commerce.promotions), 1)
        self.assertEqual(
            self.commerce.promotions[0]["opportunity_id"],
            "commerce-1",
        )
        self.assertEqual(
            self.commerce.promotions[0]["kwargs"]["opportunity_type"],
            "affiliate",
        )

    def test_invalid_opportunity_does_not_claim_commerce_ready(self):
        opportunity = self.valid_opportunity()
        opportunity["estimated_amount"] = 0

        result = self.contract.inspect(opportunity)

        self.assertFalse(result["valid"])
        self.assertFalse(result["commerce_ready"])
        self.assertFalse(result["work_service"]["match"])


if __name__ == "__main__":
    unittest.main()
