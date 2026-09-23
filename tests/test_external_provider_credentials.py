import os
import unittest

from core.external_provider_credentials import ExternalProviderCredentials


class TestExternalProviderCredentials(unittest.TestCase):

    def setUp(self):
        self.environment_variable = "XYFUSS_TEST_PROVIDER_KEY"
        os.environ.pop(self.environment_variable, None)

    def tearDown(self):
        os.environ.pop(self.environment_variable, None)

    def test_missing_credential_is_not_configured(self):
        credentials = ExternalProviderCredentials(
            self.environment_variable
        )

        self.assertIsNone(credentials.get())
        self.assertFalse(credentials.is_configured())

        with self.assertRaisesRegex(
            RuntimeError,
            "External provider credential is not configured.",
        ):
            credentials.require()

    def test_credential_loads_from_environment(self):
        os.environ[self.environment_variable] = (
            "TEST-SECRET-NOT-FOR-LOGGING"
        )

        credentials = ExternalProviderCredentials(
            self.environment_variable
        )

        self.assertEqual(
            credentials.get(),
            "TEST-SECRET-NOT-FOR-LOGGING",
        )
        self.assertTrue(credentials.is_configured())
        self.assertEqual(
            credentials.require(),
            "TEST-SECRET-NOT-FOR-LOGGING",
        )

    def test_status_does_not_expose_credential(self):
        os.environ[self.environment_variable] = (
            "TEST-SECRET-NOT-FOR-LOGGING"
        )

        credentials = ExternalProviderCredentials(
            self.environment_variable
        )

        status = credentials.status()

        self.assertTrue(status["configured"])
        self.assertEqual(
            status["environment_variable"],
            self.environment_variable,
        )
        self.assertNotIn(
            "TEST-SECRET-NOT-FOR-LOGGING",
            str(status),
        )

    def test_invalid_environment_variable_names_are_rejected(self):
        required_names = [
            "",
            " ",
        ]

        for required_name in required_names:
            with self.subTest(required_name=required_name):
                with self.assertRaisesRegex(
                    ValueError,
                    "Credential environment variable is required.",
                ):
                    ExternalProviderCredentials(required_name)

        invalid_names = [
            "XYFUSS-PROVIDER-KEY",
            "XYFUSS PROVIDER KEY",
            "123_XYFUSS_KEY",
            "XYFUSS$KEY",
        ]

        for invalid_name in invalid_names:
            with self.subTest(invalid_name=invalid_name):
                with self.assertRaisesRegex(
                    ValueError,
                    "Credential environment variable name is invalid.",
                ):
                    ExternalProviderCredentials(invalid_name)

    def test_valid_environment_variable_name_is_accepted(self):
        credentials = ExternalProviderCredentials(
            "XYFUSS_PROVIDER_API_KEY"
        )

        self.assertEqual(
            credentials.environment_variable,
            "XYFUSS_PROVIDER_API_KEY",
        )


if __name__ == "__main__":
    unittest.main()
