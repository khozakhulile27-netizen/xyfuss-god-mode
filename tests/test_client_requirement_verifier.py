import unittest

from core.client_requirement_verifier import ClientRequirementVerifier


class TestClientRequirementVerifier(unittest.TestCase):

    def setUp(self):
        self.opportunity = {
            "opportunity_id": "opp_requirement_001",
            "status": "accepted",
        }

        self.execution = {
            "status": "completed",
            "opportunity_id": "opp_requirement_001",
            "service": "data_quality",
            "executor": "data_job_orchestrator",
            "result": {
                "status": "COMPLETED",
                "cleaned dataset": "cleaned.csv",
                "data quality report": "report.json",
                "output_format": "CSV",
                "summary": {
                    "all records must be valid": True,
                },
            },
        }

        self.specification = {
            "contract_version": "1.0",
            "investigation_status": "sufficient_for_scope_review",
            "confidence": "high",
            "original_request": (
                "Clean and validate a CSV dataset. "
                "Deliver a cleaned CSV file and a data quality report."
            ),
            "requested_tasks": [
                "Clean and validate a CSV dataset",
            ],
            "required_inputs": [],
            "required_deliverables": [
                "cleaned dataset",
                "data quality report",
            ],
            "output_format": ["CSV"],
            "constraints": [],
            "client_instructions": [],
            "acceptance_criteria": [
                "all records must be valid",
            ],
            "deadline": "30 September 2026",
            "payment_terms": {
                "amount": 500.0,
                "currency": "ZAR",
            },
            "unknowns": [],
            "client_questions": [],
            "evidence": [],
            "metadata": {},
        }

    def test_satisfied_requirements_are_verified(self):
        result = ClientRequirementVerifier.verify(
            opportunity=self.opportunity,
            execution=self.execution,
            requirement_specification=self.specification,
        )

        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "satisfied")
        self.assertEqual(
            result["opportunity_id"],
            "opp_requirement_001",
        )

    def test_failed_requirement_is_not_verified(self):
        execution = {
            **self.execution,
            "result": {
                **self.execution["result"],
                "summary": {
                    "all records must be valid": False,
                },
            },
        }

        result = ClientRequirementVerifier.verify(
            opportunity=self.opportunity,
            execution=execution,
            requirement_specification=self.specification,
        )

        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")

    def test_missing_evidence_needs_clarification(self):
        execution = {
            **self.execution,
            "result": {
                "status": "COMPLETED",
                "cleaned dataset": "cleaned.csv",
                "data quality report": "report.json",
                "summary": {},
            },
        }

        result = ClientRequirementVerifier.verify(
            opportunity=self.opportunity,
            execution=execution,
            requirement_specification=self.specification,
        )

        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "needs_clarification")


    def test_maps_native_data_job_execution_evidence_to_client_requirements(self):
        execution = {
            **self.execution,
            "result": {
                "status": "COMPLETED",
                "output_path": "/tmp/customer_cleaned.csv",
                "report_path": "/tmp/customer_job.json",
                "summary": {
                    "validation_passed": True,
                },
            },
        }

        result = ClientRequirementVerifier.verify(
            opportunity=self.opportunity,
            execution=execution,
            requirement_specification=self.specification,
        )

        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "satisfied")
        self.assertEqual(
            result["checks"]["deliverables"][0]["status"],
            "satisfied",
        )
        self.assertEqual(
            result["checks"]["deliverables"][1]["status"],
            "satisfied",
        )
        self.assertEqual(
            result["checks"]["output_format"]["status"],
            "satisfied",
        )
        self.assertEqual(
            result["checks"]["acceptance_criteria"][0]["status"],
            "satisfied",
        )

    def test_matches_natural_language_deliverables_to_execution_evidence(self):
        specification = {
            "required_deliverables": [
                "a cleaned CSV file and a data quality report",
            ],
            "output_format": ["CSV"],
            "acceptance_criteria": [],
        }

        result = ClientRequirementVerifier.verify(
            opportunity=self.opportunity,
            execution=self.execution,
            requirement_specification=specification,
        )

        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "satisfied")
        self.assertEqual(
            result["checks"]["deliverables"][0]["status"],
            "satisfied",
        )

    def test_native_validation_failure_fails_client_acceptance(self):
            execution = {
                **self.execution,
                "result": {
                    "status": "COMPLETED",
                    "output_path": "/tmp/customer_cleaned.csv",
                    "report_path": "/tmp/customer_job.json",
                    "summary": {
                        "validation_passed": False,
                    },
                },
            }

            result = ClientRequirementVerifier.verify(
                opportunity=self.opportunity,
                execution=execution,
                requirement_specification=self.specification,
            )

            self.assertFalse(result["verified"])
            self.assertEqual(result["status"], "failed")
            self.assertEqual(
                result["checks"]["acceptance_criteria"][0]["status"],
                "failed",
            )

    def test_native_validation_evidence_missing_needs_clarification(self):
            execution = {
                **self.execution,
                "result": {
                    "status": "COMPLETED",
                    "output_path": "/tmp/customer_cleaned.csv",
                    "report_path": "/tmp/customer_job.json",
                    "summary": {},
                },
            }

            result = ClientRequirementVerifier.verify(
                opportunity=self.opportunity,
                execution=execution,
                requirement_specification=self.specification,
            )

            self.assertFalse(result["verified"])
            self.assertEqual(result["status"], "needs_clarification")
            self.assertEqual(
                result["checks"]["acceptance_criteria"][0]["status"],
                "unknown",
            )

if __name__ == "__main__":
    unittest.main()
