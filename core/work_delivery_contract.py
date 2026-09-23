"""Shared contract for translating executor results into delivery-facing data.

This module does not execute work and does not decide whether delivery is
verified. It provides one stable representation of an executor result so
execution and delivery verification can remain separate.
"""


class WorkDeliveryContract:
    """Build a shared delivery-facing representation of executor results."""

    VERSION = "1.0"

    @classmethod
    def from_result(cls, result):
        """Return a normalized delivery-facing contract.

        Executor-specific fields remain untouched inside ``result``.
        Delivery verification is intentionally performed elsewhere.
        """
        if not isinstance(result, dict):
            raise ValueError("Executor result must be a dictionary.")

        status = str(result.get("status", "")).strip()

        return {
            "contract_version": cls.VERSION,
            "result_status": status,
            "execution_completed": status == "COMPLETED"
            or status == "COMPLETED_VERIFIED",
            "result": result,
        }
