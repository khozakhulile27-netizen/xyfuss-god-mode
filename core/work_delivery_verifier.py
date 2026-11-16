from pathlib import Path

class WorkDeliveryVerifier:
    """
    Verifies completed work against the registered work-service contract.

    Delivery verification is separate from execution:
    execution proves that the executor ran;
    delivery verification proves that the contracted deliverables
    and verification requirements were satisfied.
    """

    def __init__(
        self,
        work_service_registry,
        evidence_engine=None,
        opportunity_intelligence=None,
    ):
        self.work_service_registry = work_service_registry
        self.evidence_engine = evidence_engine
        self.opportunity_intelligence = opportunity_intelligence

    def verify(self, opportunity, execution):
        if not isinstance(opportunity, dict):
            raise ValueError("Opportunity must be a dictionary.")

        if not isinstance(execution, dict):
            raise ValueError("Execution must be a dictionary.")

        opportunity_id = opportunity.get("opportunity_id")
        if not opportunity_id:
            raise ValueError("Opportunity ID is required.")

        if execution.get("status") != "completed":
            raise ValueError(
                "Execution must be completed before delivery verification."
            )

        if execution.get("opportunity_id") != opportunity_id:
            raise ValueError("Execution opportunity ID does not match.")

        metadata = opportunity.get("metadata")
        if not isinstance(metadata, dict):
            raise ValueError("Opportunity metadata is required.")

        service_match = metadata.get("service_match")
        if not isinstance(service_match, dict):
            raise ValueError("Opportunity service match is required.")

        if service_match.get("match") is not True:
            raise ValueError("Opportunity does not have a valid service match.")

        service_name = service_match.get("service")
        if not service_name:
            raise ValueError("Matched service is required.")

        service = self.work_service_registry.get(service_name)
        if not service:
            raise ValueError("Registered work service was not found.")

        if service.get("status") != "available":
            raise ValueError("Registered work service is not available.")

        if execution.get("service") != service_name:
            raise ValueError("Execution service does not match the opportunity.")

        result = execution.get("result")
        if not isinstance(result, dict):
            raise ValueError("Execution result is required.")

        result_status = result.get("status")
        if service_name == "coding_work":
            if result_status != "COMPLETED_VERIFIED":
                raise ValueError("Coding work result is not successfully verified.")
        elif result_status != "COMPLETED":
            raise ValueError("Execution result is not successfully completed.")

        declared_deliverables = service.get("deliverables")
        if not isinstance(declared_deliverables, list):
            raise ValueError("Registered service deliverables are required.")

        declared_verification = service.get("verification")
        if not isinstance(declared_verification, list):
            raise ValueError("Registered service verification requirements are required.")

        for deliverable in declared_deliverables:
            if not isinstance(deliverable, str) or not deliverable.strip():
                raise ValueError("Registered service contains an invalid deliverable.")

        for requirement in declared_verification:
            if not isinstance(requirement, str) or not requirement.strip():
                raise ValueError(
                    "Registered service contains an invalid verification requirement."
                )

        summary = result.get("summary")
        if not isinstance(summary, dict):
            raise ValueError("Delivery verification summary is required.")

        deliverables = {}
        for deliverable in declared_deliverables:
            value = result.get(deliverable)

            if value is None:
                normalized_key = deliverable.lower().replace(" ", "_")
                value = result.get(normalized_key)

            if value is None:
                if deliverable == "cleaned dataset":
                    value = result.get("output_path")
                elif deliverable == "data quality report":
                    value = result.get("report_path")

            if not value:
                raise ValueError(
                    "Required deliverable is missing: "
                    + deliverable
                )

            if (
                service_name in ("data_quality", "web_data_extraction")
                and deliverable in ("cleaned dataset", "data quality report")
            ):
                if not isinstance(value, (str, Path)) or not Path(value).is_file():
                    raise ValueError(
                        "Required deliverable is missing or is not a file: "
                        + deliverable
                    )

            deliverables[deliverable] = value

        verification_checks = {}

        for requirement in declared_verification:
            normalized_key = requirement.lower().replace(" ", "_")

            if normalized_key in summary:
                value = summary.get(normalized_key)
                verification_checks[requirement] = value is True
                continue

            if requirement == "validation":
                verification_checks[requirement] = (
                    summary.get("validation_passed") is True
                )
                continue

            if requirement == "quality scoring":
                quality_score = summary.get("quality_score")

                if isinstance(quality_score, dict):
                    quality_score = quality_score.get("score")

                valid_score = (
                    isinstance(quality_score, (int, float))
                    and not isinstance(quality_score, bool)
                )

                if valid_score:
                    import math

                    valid_score = (
                        math.isfinite(quality_score)
                        and 0 <= quality_score <= 100
                    )

                verification_checks[requirement] = valid_score
                continue

            if requirement == "anomaly detection":
                anomalies_detected = summary.get("anomalies_detected")

                valid_anomalies = isinstance(
                    anomalies_detected,
                    list,
                )

                if (
                    isinstance(anomalies_detected, (int, float))
                    and not isinstance(anomalies_detected, bool)
                ):
                    import math

                    valid_anomalies = (
                        math.isfinite(anomalies_detected)
                        and anomalies_detected >= 0
                    )

                verification_checks[requirement] = valid_anomalies
                continue

            if requirement == "source preservation":
                verification_checks[requirement] = (
                    summary.get("source_preserved") is True
                )
                continue

            verification_checks[requirement] = False

        failed_checks = [
            name
            for name, passed in verification_checks.items()
            if not passed
        ]

        if failed_checks:
            raise ValueError(
                "Delivery verification failed: "
                + ", ".join(failed_checks)
            )

        verification = {
            "verified": True,
            "opportunity_id": opportunity_id,
            "service": service_name,
            "deliverables": deliverables,
            "verification": verification_checks,
            "summary": summary,
        }

        if self.evidence_engine is not None:
            self.evidence_engine.create_record(
                source=execution.get(
                    "executor",
                    "work_delivery_verifier",
                ),
                observation=verification,
                classification="result",
                confidence="HIGH",
                verification="verified",
                related_decision=opportunity_id,
            )

        if self.opportunity_intelligence is not None:
            self.opportunity_intelligence.update_status(
                opportunity_id,
                "verified_ready_for_delivery",
            )

        return verification
