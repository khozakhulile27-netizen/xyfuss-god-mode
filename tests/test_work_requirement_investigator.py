import unittest

from core.work_requirement_investigator import (
    FragmentSourceType,
    FragmentVoice,
    ObservedFragment,
    RequirementClassifier,
    RequirementDimension,
    RequirementType,
    RequirementStatus,
    ConfirmationSource,
    WorkRequirementInvestigator,
)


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

    def test_extracts_direct_task_without_requirement_false_positive(self):
        request = (
            "Clean and validate a CSV dataset. "
            "Deliver a cleaned CSV file and a data quality report "
            "by 30 September 2026. "
            "The client requires validation before delivery."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="test_web",
        )

        self.assertEqual(
            spec["requested_tasks"],
            ["Clean and validate a CSV dataset"],
        )
        self.assertEqual(
            spec["required_deliverables"],
            ["a cleaned CSV file and a data quality report"],
        )
        self.assertEqual(
            spec["deadline"],
            "30 September 2026",
        )
        self.assertNotIn(
            "validation before delivery",
            spec["requested_tasks"],
        )

    def test_extracts_tasks_from_explicit_tasks_include_sentence(self):
        request = (
            "Excel spreadsheet cleaning and data entry work. "
            "Tasks include building, cleaning and maintaining Excel spreadsheets, "
            "organizing columns, applying formulas, and checking accuracy."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="freelancer_public_listing",
        )

        task_text = " ".join(spec["requested_tasks"]).lower()

        for expected in (
            "build excel spreadsheets",
            "clean excel spreadsheets",
            "maintain excel spreadsheets",
            "organize columns",
            "apply formulas",
            "check accuracy",
        ):
            self.assertIn(expected, task_text)


    def test_extracts_freelance_project_task_and_payment(self):
        request = (
            "Freelance project: build a Python data cleaning script. "
            "Payment: ZAR 500."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="freelancer_public_listing",
        )

        self.assertIn(
            "build a Python data cleaning script",
            spec["requested_tasks"],
        )
        self.assertEqual(spec["payment_terms"]["amount"], 500.0)
        self.assertEqual(spec["payment_terms"]["currency"], "ZAR")

    def test_extracts_gig_task_and_payment(self):
        request = (
            "Complete a data labeling microtask. "
            "100 items per task. Payment: ZAR 200."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="gig_public_listing",
        )

        self.assertIn(
            "Complete a data labeling microtask",
            spec["requested_tasks"],
        )
        self.assertEqual(spec["payment_terms"]["amount"], 200.0)
        self.assertEqual(spec["payment_terms"]["currency"], "ZAR")

    def test_extracts_bounty_find_report_tasks_and_reward(self):
        request = (
            "Bug bounty: find and report a security vulnerability. "
            "Cash reward for verified findings."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="bounty_public_listing",
        )

        self.assertIn(
            "find a security vulnerability",
            spec["requested_tasks"],
        )
        self.assertIn(
            "report a security vulnerability",
            spec["requested_tasks"],
        )
        self.assertEqual(
            spec["payment_terms"]["evidence"],
            "Cash reward for verified findings",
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


    def test_extracts_modern_technical_job_requirements(self):
        request = (
            "The contractor will own web scraping and data extraction workflows "
            "from start to finish. Scrape JavaScript-rendered websites with Python "
            "and tools such as BeautifulSoup, Selenium, or Playwright. "
            "Extract information from multi-level site structures. "
            "Use Apify and custom scripts to collect data. "
            "Handle changing website structures with selectors, fallback methods, "
            "and retries. Clean, normalize, and validate data before delivering "
            "it as CSV, JSON, or Google Sheets files. "
            "Use batching and parallelization for large scraping jobs. "
            "Use LLMs and AI tools for prompting, automation, and extraction support. "
            "This is a part-time contractor role requiring at least 20 hours per week. "
            "Applicants should have at least 1 year of experience in web scraping, "
            "data engineering, software development, automation, or data analysis. "
            "Fluent English at B2+ level is required. Payment: USD 20 per hour."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="test_web",
        )

        self.assertTrue(spec["requested_tasks"])
        task_text = " ".join(spec["requested_tasks"]).lower()

        for expected in (
            "web scraping",
            "data extraction",
            "clean",
            "normalize",
            "validate",
        ):
            self.assertIn(expected, task_text)

        deliverable_text = " ".join(
            spec["required_deliverables"]
        ).lower()

        self.assertIn("csv", deliverable_text)
        self.assertIn("json", deliverable_text)
        self.assertIn("google sheets", deliverable_text)

        self.assertIn("USD", spec["payment_terms"]["currency"])
        self.assertEqual(spec["payment_terms"]["amount"], 20.0)
        self.assertEqual(spec["workload"], ["at least 20 hours per week"])

        self.assertNotIn(
            "utm_source",
            " ".join(spec["required_deliverables"]).lower(),
        )

    def test_classifier_preserves_modern_job_requirements_as_evidence(self):
        fragment = ObservedFragment(
            fragment_id="modern_job_1",
            raw_text=(
                "Scrape JavaScript-rendered websites with Python and "
                "Playwright. Clean, normalize, and validate data. "
                "Applicants must have at least 1 year of experience."
            ),
            normalized_text=(
                "Scrape JavaScript-rendered websites with Python and "
                "Playwright. Clean, normalize, and validate data. "
                "Applicants must have at least 1 year of experience."
            ),
            source_type=FragmentSourceType.PARAGRAPH,
            voice=FragmentVoice.ACTIVE,
            position=1,
        )

        requirements = RequirementClassifier.extract_requirements(
            [fragment]
        )

        self.assertTrue(requirements)

        combined = " ".join(
            requirement.statement
            for requirement in requirements
        ).lower()

        self.assertIn("scrape", combined)
        self.assertIn("clean", combined)
        self.assertIn("experience", combined)



    def test_keeps_employment_condition_and_information_separate(self):
        request = (
            "We need a full-time Data Analyst. "
            "The job title is Data Analyst and the work location is Pretoria."
        )

        spec = WorkRequirementInvestigator.investigate(
            request=request,
            source="test_web",
        )

        grouped = spec["requirements_by_dimension"]

        condition_values = [
            item["statement"]
            for item in grouped[
                RequirementDimension.EMPLOYMENT_CONDITION
            ]
        ]
        information_values = [
            item["statement"]
            for item in grouped[
                RequirementDimension.EMPLOYMENT_INFORMATION
            ]
        ]

        self.assertIn("full-time", condition_values)
        self.assertIn("job title", information_values)
        self.assertIn("work location", information_values)

    def test_maps_employment_requirement_types_to_dimensions(self):
        cases = (
            (
                RequirementType.EMPLOYMENT_CONDITION,
                RequirementDimension.EMPLOYMENT_CONDITION,
            ),
            (
                RequirementType.EMPLOYMENT_INFORMATION,
                RequirementDimension.EMPLOYMENT_INFORMATION,
            ),
        )

        for requirement_type, expected_dimension in cases:
            with self.subTest(requirement_type=requirement_type):
                self.assertEqual(
                    RequirementClassifier._dimension_for_type(
                        requirement_type
                    ),
                    expected_dimension,
                )

    def test_employment_listing_does_not_require_freelance_scope_fields(self):
        listing = {
            "title": "Data Analyst",
            "description": (
                "We are hiring a full-time Data Analyst in Pretoria. "
                "Responsibilities include analyzing datasets and maintaining "
                "Excel reports. Applicants need Python and Excel skills."
            ),
            "category": "employment",
            "skills": ["Python", "Excel"],
        }

        spec = WorkRequirementInvestigator.investigate(
            request=listing,
            source="test_web",
        )

        self.assertEqual(spec["opportunity_type"], "employment")
        self.assertIn("Data Analyst", spec["original_request"])

        irrelevant_unknowns = (
            "Required deliverables are not explicitly specified.",
            "Required output format is not explicitly specified.",
            "Deadline is not explicitly specified.",
            "Client acceptance criteria are not explicitly specified.",
            "Payment terms are not explicitly specified.",
        )

        for unknown in irrelevant_unknowns:
            with self.subTest(unknown=unknown):
                self.assertNotIn(unknown, spec["unknowns"])

    def test_extracts_explicit_payment_term(self):
        fragment = ObservedFragment(
            fragment_id="real_job_payment_term",
            raw_text="Payment: $100 fixed price.",
            normalized_text="Payment: $100 fixed price.",
            source_type=FragmentSourceType.BULLET,
            voice=FragmentVoice.DECLARATIVE,
            position=16,
            parent_heading="Python Automation Script - Excel/CSV Data Processing",
        )

        requirements = RequirementClassifier.extract_requirements([fragment])

        self.assertEqual(len(requirements), 1)
        self.assertEqual(requirements[0].type, RequirementType.PAYMENT_TERM)
        self.assertEqual(
            requirements[0].statement,
            "Payment: $100 fixed price.",
        )

    def test_maps_requirement_types_to_semantic_dimensions(self):
        cases = (
            (
                RequirementType.DO,
                RequirementDimension.CANDIDATE_REQUIREMENTS,
            ),
            (
                RequirementType.DELIVERABLE,
                RequirementDimension.DELIVERABLES,
            ),
            (
                RequirementType.INPUT,
                RequirementDimension.INPUTS,
            ),
            (
                RequirementType.OUTPUT_FORMAT,
                RequirementDimension.OUTPUT_FORMAT,
            ),
            (
                RequirementType.DEADLINE,
                RequirementDimension.DEADLINE,
            ),
            (
                RequirementType.ACCEPTANCE_CRITERIA,
                RequirementDimension.ACCEPTANCE_CRITERIA,
            ),
            (
                RequirementType.PAYMENT_TERM,
                RequirementDimension.COMPENSATION,
            ),
        )

        for requirement_type, expected_dimension in cases:
            with self.subTest(requirement_type=requirement_type):
                self.assertEqual(
                    RequirementClassifier._dimension_for_type(requirement_type),
                    expected_dimension,
                )

    def test_extracts_plain_client_bullet_requirement(self):
        fragment = ObservedFragment(
            fragment_id="real_job_plain_requirement",
            raw_text="Remove duplicate records.",
            normalized_text="Remove duplicate records.",
            source_type=FragmentSourceType.BULLET,
            voice=FragmentVoice.IMPERATIVE,
            position=3,
            parent_heading="Python Automation Script - Excel/CSV Data Processing",
        )

        requirements = RequirementClassifier.extract_requirements([fragment])

        self.assertEqual(len(requirements), 1)
        self.assertEqual(requirements[0].type, RequirementType.DO)
        self.assertEqual(
            requirements[0].statement,
            "Remove duplicate records.",
        )


    def test_classifies_excel_csv_as_input_when_read_as_input(self):
        fragment = ObservedFragment(
            fragment_id="real_job_input_test",
            raw_text="Read Excel or CSV input.",
            normalized_text="Read Excel or CSV input.",
            source_type=FragmentSourceType.BULLET,
            voice=FragmentVoice.IMPERATIVE,
            position=1,
            parent_heading="Python Automation Script - Excel/CSV Data Processing",
        )

        requirements = RequirementClassifier.extract_requirements([fragment])

        self.assertEqual(len(requirements), 1)
        self.assertEqual(requirements[0].type, RequirementType.INPUT)
        self.assertEqual(
            requirements[0].statement,
            "Read Excel or CSV input.",
        )

    def test_confirm_requirements_preserves_evidence_and_marks_client_confirmation(self):
        fragment = ObservedFragment(
            fragment_id="confirmation_test_0001",
            raw_text="The client requires a CSV report.",
            normalized_text="The client requires a CSV report.",
            source_type=FragmentSourceType.PARAGRAPH,
            voice=FragmentVoice.DECLARATIVE,
            deontic_marker="requires",
            position=0,
            parent_heading="",
        )

        normal = RequirementClassifier.extract_requirements_from_fragment(
            fragment
        )
        confirmed = RequirementClassifier.confirm_requirements(
            fragment,
            confirmation_source=ConfirmationSource.CLIENT_EXPLICIT,
        )

        self.assertEqual([item.status for item in normal], [
            RequirementStatus.OBSERVED
        ])
        self.assertEqual([item.status for item in confirmed], [
            RequirementStatus.CONFIRMED
        ])
        self.assertEqual(
            [item.confirmation_source for item in confirmed],
            [ConfirmationSource.CLIENT_EXPLICIT],
        )
        self.assertTrue(
            all(item.evidence.fragment_ids for item in confirmed)
        )


    def test_confirm_requirements_rejects_unsupported_confirmation_source(self):
        fragment = ObservedFragment(
            fragment_id="confirmation_test_0002",
            raw_text="The client requires a CSV report.",
            normalized_text="The client requires a CSV report.",
            source_type=FragmentSourceType.PARAGRAPH,
            voice=FragmentVoice.DECLARATIVE,
            deontic_marker="requires",
            position=0,
            parent_heading="",
        )

        with self.assertRaises(ValueError):
            RequirementClassifier.confirm_requirements(
                fragment,
                confirmation_source=None,
            )

    def test_extracts_individual_ai_job_responsibilities(self):
        request = (
            "Identify AI application opportunities, optimize content processes, "
            "and automate data-based decisions."
        )

        tasks = WorkRequirementInvestigator._extract_tasks(request)
        task_text = " ".join(tasks).lower()

        for expected in (
            "identify ai application opportunities",
            "optimize content processes",
            "automate data-based decisions",
        ):
            self.assertIn(expected, task_text)

    def test_extracts_individual_llm_job_responsibilities(self):
        request = (
            "Measure low-precision computation effects on coding benchmarks, "
            "implement post-training quantization, automate evaluations, "
            "and characterize latency and memory usage."
        )

        tasks = WorkRequirementInvestigator._extract_tasks(request)
        task_text = " ".join(tasks).lower()

        for expected in (
            "measure low-precision computation effects on coding benchmarks",
            "implement post-training quantization",
            "automate evaluations",
            "characterize latency and memory usage",
        ):
            self.assertIn(expected, task_text)


if __name__ == "__main__":
    unittest.main()
