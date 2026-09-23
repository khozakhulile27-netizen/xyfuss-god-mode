import unittest

from core.work_delivery_contract import WorkDeliveryContract


class TestWorkDeliveryContract(unittest.TestCase):

    def test_completed_result_is_execution_completed(self):
        result = {
            "status": "COMPLETED",
            "summary": {"validation_passed": True},
        }

        contract = WorkDeliveryContract.from_result(result)

        self.assertEqual(contract["contract_version"], "1.0")
        self.assertEqual(contract["result_status"], "COMPLETED")
        self.assertTrue(contract["execution_completed"])
        self.assertIs(contract["result"], result)

    def test_coding_verified_result_is_execution_completed(self):
        result = {
            "status": "COMPLETED_VERIFIED",
            "verification_record": {
                "success": True,
                "problem_resolved": True,
            },
        }

        contract = WorkDeliveryContract.from_result(result)

        self.assertEqual(contract["result_status"], "COMPLETED_VERIFIED")
        self.assertTrue(contract["execution_completed"])
        self.assertIs(contract["result"], result)

    def test_unverified_completion_is_not_execution_completed(self):
        result = {
            "status": "COMPLETED_WITH_UNVERIFIED_EVIDENCE",
        }

        contract = WorkDeliveryContract.from_result(result)

        self.assertFalse(contract["execution_completed"])

    def test_validation_errors_are_not_execution_completed(self):
        result = {
            "status": "COMPLETED_WITH_VALIDATION_ERRORS",
        }

        contract = WorkDeliveryContract.from_result(result)

        self.assertFalse(contract["execution_completed"])

    def test_invalid_result_is_rejected(self):
        with self.assertRaises(ValueError):
            WorkDeliveryContract.from_result(None)


if __name__ == "__main__":
    unittest.main()
