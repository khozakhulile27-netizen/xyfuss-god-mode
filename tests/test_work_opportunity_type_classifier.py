import unittest

from core.work_opportunity_type_classifier import (
    WorkOpportunityTypeClassifier,
)


class TestWorkOpportunityTypeClassifier(unittest.TestCase):

    def setUp(self):
        self.classifier = WorkOpportunityTypeClassifier()

    def assert_type(self, opportunity, expected_type):
        result = self.classifier.classify(opportunity)
        self.assertEqual(
            result["opportunity_type"],
            expected_type,
        )

    def test_employment(self):
        self.assert_type(
            {
                "title": "Data Analyst",
                "description": (
                    "We are hiring a full-time Data Analyst. "
                    "Salary and benefits included."
                ),
            },
            WorkOpportunityTypeClassifier.EMPLOYMENT,
        )

    def test_freelance_project(self):
        self.assert_type(
            {
                "title": "Freelance Python Project",
                "description": (
                    "Client needs a Python script. "
                    "Submit a proposal for this project."
                ),
            },
            WorkOpportunityTypeClassifier.FREELANCE_PROJECT,
        )

    def test_contract_overrides_generic_position_language(self):
        self.assert_type(
            {
                "title": "Independent Contractor",
                "description": (
                    "Contract position for a Python developer."
                ),
            },
            WorkOpportunityTypeClassifier.CONTRACT,
        )

    def test_gig_microtask(self):
        self.assert_type(
            {
                "title": "Microtask",
                "description": (
                    "Complete small tasks and receive payment per task."
                ),
            },
            WorkOpportunityTypeClassifier.GIG_MICROTASK,
        )

    def test_bounty(self):
        self.assert_type(
            {
                "title": "Bug Bounty",
                "description": (
                    "Reward for finding and responsibly reporting "
                    "a security bug."
                ),
            },
            WorkOpportunityTypeClassifier.BOUNTY,
        )

    def test_competition(self):
        self.assert_type(
            {
                "title": "Data Science Competition",
                "description": (
                    "Submit your solution before the submission deadline. "
                    "Prize for the winner."
                ),
            },
            WorkOpportunityTypeClassifier.COMPETITION,
        )

    def test_other_legitimate_work(self):
        self.assert_type(
            {
                "title": "Local Business Data Entry Work",
                "description": (
                    "Paid data-entry work for a local business. "
                    "Contact the business to apply."
                ),
            },
            WorkOpportunityTypeClassifier.OTHER_LEGITIMATE_WORK,
        )

    def test_empty_opportunity_is_unknown(self):
        result = self.classifier.classify({})
        self.assertEqual(
            result["opportunity_type"],
            WorkOpportunityTypeClassifier.UNKNOWN,
        )
        self.assertEqual(result["confidence"], "low")

    def test_status_exposes_taxonomy(self):
        status = self.classifier.status()

        self.assertEqual(status["version"], 1)
        self.assertEqual(status["status"], "ready")

        for opportunity_type in (
            WorkOpportunityTypeClassifier.FREELANCE_PROJECT,
            WorkOpportunityTypeClassifier.EMPLOYMENT,
            WorkOpportunityTypeClassifier.CONTRACT,
            WorkOpportunityTypeClassifier.GIG_MICROTASK,
            WorkOpportunityTypeClassifier.BOUNTY,
            WorkOpportunityTypeClassifier.COMPETITION,
            WorkOpportunityTypeClassifier.OTHER_LEGITIMATE_WORK,
            WorkOpportunityTypeClassifier.UNKNOWN,
        ):
            self.assertIn(
                opportunity_type,
                status["opportunity_types"],
            )


if __name__ == "__main__":
    unittest.main()
