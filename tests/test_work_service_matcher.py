import unittest

from core.work_service_matcher import WorkServiceMatcher


class TestWorkServiceMatcherInputCompatibility(unittest.TestCase):
    def test_compatible_declared_inputs(self):
        opportunity = {
            "metadata": {
                "requirement_specification": {
                    "required_inputs": ["CSV or JSON dataset"]
                }
            }
        }
        service = {
            "inputs": ["CSV or JSON dataset"]
        }

        result = WorkServiceMatcher._input_compatibility(
            opportunity,
            service,
        )

        self.assertEqual(result["status"], "compatible")
        self.assertTrue(result["compatible"])
        self.assertEqual(result["unmatched_inputs"], [])

    def test_incompatible_declared_inputs(self):
        opportunity = {
            "metadata": {
                "requirement_specification": {
                    "required_inputs": ["PDF document"]
                }
            }
        }
        service = {
            "inputs": ["CSV or JSON dataset"]
        }

        result = WorkServiceMatcher._input_compatibility(
            opportunity,
            service,
        )

        self.assertEqual(result["status"], "incompatible")
        self.assertFalse(result["compatible"])
        self.assertEqual(
            result["unmatched_inputs"],
            ["pdf document"],
        )

    def test_substring_does_not_create_false_compatibility(self):
        opportunity = {
            "metadata": {
                "requirement_specification": {
                    "required_inputs": ["data"]
                }
            }
        }
        service = {
            "inputs": ["metadata"]
        }

        result = WorkServiceMatcher._input_compatibility(
            opportunity,
            service,
        )

        self.assertEqual(result["status"], "incompatible")
        self.assertFalse(result["compatible"])
        self.assertEqual(
            result["unmatched_inputs"],
            ["data"],
        )

    def test_missing_requirement_specification_is_not_available(self):
        opportunity = {}
        service = {
            "inputs": ["CSV or JSON dataset"]
        }

        result = WorkServiceMatcher._input_compatibility(
            opportunity,
            service,
        )

        self.assertEqual(result["status"], "not_available")
        self.assertTrue(result["compatible"])
        self.assertEqual(result["required_inputs"], [])
        self.assertEqual(result["service_inputs"], [])



class TestWorkServiceMatcherOpportunityMatching(unittest.TestCase):
    def test_matching_exposes_compatible_input_evidence(self):
        class Registry:
            def list(self):
                return [{
                    "name": "data_quality",
                    "status": "available",
                    "matching_skills": ["data_cleaning"],
                    "inputs": ["CSV or JSON dataset"],
                }]

        matcher = WorkServiceMatcher(Registry())

        opportunity = {
            "skills": ["data_cleaning"],
            "metadata": {
                "requirement_specification": {
                    "required_inputs": ["CSV or JSON dataset"]
                }
            }
        }

        result = matcher.match_opportunity(opportunity)

        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["match"])
        self.assertEqual(
            result[0]["input_compatibility"]["status"],
            "compatible",
        )
        self.assertTrue(
            result[0]["input_compatibility"]["compatible"]
        )

    def test_matching_rejects_incompatible_declared_input(self):
        class Registry:
            def list(self):
                return [{
                    "name": "data_quality",
                    "status": "available",
                    "matching_skills": ["data_cleaning"],
                    "inputs": ["CSV or JSON dataset"],
                }]

        matcher = WorkServiceMatcher(Registry())

        opportunity = {
            "skills": ["data_cleaning"],
            "metadata": {
                "requirement_specification": {
                    "required_inputs": ["PDF document"]
                }
            }
        }

        result = matcher.match_opportunity(opportunity)

        self.assertEqual(len(result), 1)
        self.assertFalse(result[0]["match"])
        self.assertEqual(
            result[0]["input_compatibility"]["status"],
            "incompatible",
        )
        self.assertFalse(
            result[0]["input_compatibility"]["compatible"]
        )



class TestWorkServiceMatcherCompetenceEvidence(unittest.TestCase):
    def test_declared_skill_match_does_not_claim_verified_competence(self):
        class Registry:
            def list(self):
                return [{
                    "name": "data_quality",
                    "status": "available",
                    "matching_skills": ["data_cleaning"],
                    "inputs": ["CSV or JSON dataset"],
                    "verification": [
                        "validation",
                        "quality scoring",
                    ],
                }]

        matcher = WorkServiceMatcher(Registry())
        opportunity = {
            "skills": ["data_cleaning"],
            "metadata": {
                "requirement_specification": {
                    "required_inputs": ["CSV or JSON dataset"],
                }
            },
        }

        result = matcher.match_opportunity(opportunity)

        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["match"])
        self.assertEqual(result[0]["competence_status"], "unverified")
        self.assertFalse(result[0]["competence_verified"])


if __name__ == "__main__":
    unittest.main()
