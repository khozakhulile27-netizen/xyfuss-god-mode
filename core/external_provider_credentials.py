import os
import re


class ExternalProviderCredentials:
    """Securely load external-provider credentials from the environment.

    Credentials are not persisted by Xyfuss and are never included in
    status information, audit records, opportunity records, or evidence.
    """

    VERSION = 1
    ENVIRONMENT_VARIABLE_PATTERN = r"^[A-Za-z_][A-Za-z0-9_]*$"

    def __init__(self, environment_variable):
        environment_variable = str(environment_variable or "").strip()

        if not environment_variable:
            raise ValueError(
                "Credential environment variable is required."
            )

        if not re.fullmatch(
            self.ENVIRONMENT_VARIABLE_PATTERN,
            environment_variable,
        ):
            raise ValueError(
                "Credential environment variable name is invalid."
            )

        self.environment_variable = environment_variable

    def get(self):
        """Return the configured credential or None when unavailable."""
        value = os.environ.get(self.environment_variable)

        if value is None:
            return None

        value = str(value).strip()
        return value or None

    def require(self):
        """Return the credential or fail clearly when it is unavailable."""
        credential = self.get()

        if not credential:
            raise RuntimeError(
                "External provider credential is not configured."
            )

        return credential

    def is_configured(self):
        """Return whether a non-empty credential is available."""
        return self.get() is not None

    def status(self):
        """Return safe credential status without exposing the secret."""
        return {
            "version": self.VERSION,
            "configured": self.is_configured(),
            "environment_variable": self.environment_variable,
        }
