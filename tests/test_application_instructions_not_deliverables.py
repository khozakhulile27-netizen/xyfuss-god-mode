import unittest

from core.work_requirement_investigator import WorkRequirementInvestigator


class TestApplicationInstructionsNotDeliverables(unittest.TestCase):

    def test_application_instructions_are_not_work_deliverables(self):
        request = (
            "Clean, validate, and analyze a customer dataset. "
            "Deliver a cleaned dataset and a data quality report. "
            "Output format: CSV. "
            "Currently accepting applications. "
            "Apply now to submit your proposal. "
            "Deadline: 30 October 2026. "
            "Payment: 500 ZAR."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="test_web",
        )

        self.assertEqual(
            spec["required_deliverables"],
            ["a cleaned dataset and a data quality report"],
        )


if __name__ == "__main__":
    unittest.main()
