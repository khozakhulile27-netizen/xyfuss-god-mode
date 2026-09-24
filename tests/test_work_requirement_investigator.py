import unittest

from core.work_requirement_investigator import WorkRequirementInvestigator


class TestWorkRequirementInvestigator(unittest.TestCase):

    def test_extracts_tasks_deliverables_and_payment(self):
        request = (
            "A client needs data cleaning and validation services. "
            "Please provide a cleaned dataset and data quality report. "
            "Payment: ZAR 500."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="test_web",
        )

        self.assertEqual(
            spec["requested_tasks"],
            ["data cleaning and validation services"],
        )
        self.assertEqual(
            spec["required_deliverables"],
            ["a cleaned dataset and data quality report"],
        )
        self.assertEqual(
            spec["payment_terms"]["amount"],
            500.0,
        )
        self.assertEqual(
            spec["payment_terms"]["currency"],
            "ZAR",
        )

    def test_marks_missing_requirements_as_unknown(self):
        request = (
            "A client needs data cleaning services. "
            "Please provide the cleaned dataset."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="test_web",
        )

        self.assertEqual(
            spec["investigation_status"],
            "needs_clarification",
        )
        self.assertIn(
            "Required output format is not explicitly specified.",
            spec["unknowns"],
        )
        self.assertIn(
            "Deadline is not explicitly specified.",
            spec["unknowns"],
        )
        self.assertIn(
            "Client acceptance criteria are not explicitly specified.",
            spec["unknowns"],
        )

    def test_requires_a_request(self):
        with self.assertRaises(ValueError):
            WorkRequirementInvestigator.investigate("")

    def test_complete_request_is_scope_ready(self):
        request = (
            "Client needs data cleaning services. "
            "Deliverables: cleaned dataset. "
            "Format: CSV. "
            "Deadline: 2026-10-01. "
            "Acceptance criteria: all records must be valid. "
            "Payment: ZAR 500."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="test_web",
        )

        self.assertEqual(
            spec["investigation_status"],
            "sufficient_for_scope_review",
        )
        self.assertEqual(spec["confidence"], "high")


if __name__ == "__main__":
    unittest.main()
