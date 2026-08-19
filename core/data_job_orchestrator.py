import json
import os
from datetime import datetime


class DataJobOrchestrator:

    """
    Coordinates Xyfuss data-quality engines into one repeatable job.

    Existing data engines are preserved and used as-is.
    """

    def __init__(
        self,
        profiler,
        cleaner,
        validator,
        anomaly_detector,
        audit_log=None,
    ):
        self.profiler = profiler
        self.cleaner = cleaner
        self.validator = validator
        self.anomaly_detector = anomaly_detector
        self.audit_log = audit_log

        self.last_job = None

    # -------------------------------------------------
    # RUN JOB
    # -------------------------------------------------

    def run(
        self,
        input_path,
        output_path=None,
        report_path=None,
    ):

        if not input_path:
            raise ValueError("Input dataset path is required.")

        if not os.path.exists(input_path):
            raise FileNotFoundError(
                f"Data file not found: {input_path}"
            )

        started_at = datetime.now().isoformat()

        if output_path is None:

            folder = os.path.dirname(input_path)
            filename = os.path.basename(input_path)

            stem, extension = os.path.splitext(filename)

            output_path = os.path.join(
                folder,
                f"{stem}_cleaned{extension}"
            )

        if report_path is None:

            report_path = os.path.join(
                "data",
                "data_jobs",
                f"{os.path.splitext(os.path.basename(input_path))[0]}_job.json"
            )

        job = {
            "job_type": "data_quality",
            "status": "STARTED",
            "started_at": started_at,
            "input_path": input_path,
            "output_path": output_path,
            "report_path": report_path,
            "steps": {},
            "errors": [],
        }

        try:

            # -----------------------------------------
            # 1. PROFILE
            # -----------------------------------------

            profile = self.profiler.profile(
                input_path
            )

            job["steps"]["profile"] = {
                "completed": True,
                "rows": profile.get("total_rows", 0),
                "columns": profile.get("columns", 0),
                "duplicate_rows": profile.get(
                    "duplicate_rows",
                    0
                ),
            }

            # -----------------------------------------
            # 2. CLEAN
            # -----------------------------------------

            cleaned = self.cleaner.clean(
                input_path,
                output_path=output_path,
            )

            cleaning_report = cleaned["report"]

            job["steps"]["clean"] = {
                "completed": True,
                "rows_input": cleaning_report.get(
                    "rows_input",
                    0
                ),
                "rows_output": cleaning_report.get(
                    "rows_output",
                    0
                ),
                "duplicates_removed": cleaning_report.get(
                    "duplicates_removed",
                    0
                ),
                "empty_rows_removed": cleaning_report.get(
                    "empty_rows_removed",
                    0
                ),
                "text_values_normalized": cleaning_report.get(
                    "text_values_normalized",
                    0
                ),
                "source_preserved": cleaning_report.get(
                    "source_preserved",
                    False
                ),
            }

            # -----------------------------------------
            # 3. VALIDATE CLEANED DATA
            # -----------------------------------------

            validation = self.validator.validate(
                output_path
            )

            quality_score = self.validator.quality_score(
                validation
            )

            job["steps"]["validate"] = {
                "completed": True,
                "valid": validation.get(
                    "valid",
                    False
                ),
                "quality_score": quality_score,
                "rows": validation.get(
                    "rows",
                    0
                ),
                "columns": validation.get(
                    "columns",
                    0
                ),
                "duplicate_rows": validation.get(
                    "duplicate_rows",
                    0
                ),
                "errors": validation.get(
                    "errors",
                    []
                ),
            }

            # -----------------------------------------
            # 4. ANOMALY DETECTION
            # -----------------------------------------

            anomalies = self.anomaly_detector.detect(
                output_path
            )

            anomaly_count = (
                anomalies.get("anomaly_count")
                if isinstance(anomalies, dict)
                else None
            )

            if anomaly_count is None:

                anomaly_count = len(
                    anomalies.get(
                        "anomalies",
                        []
                    )
                ) if isinstance(
                    anomalies,
                    dict
                ) else 0

            job["steps"]["anomaly_detection"] = {
                "completed": True,
                "anomaly_count": anomaly_count,
            }

            # -----------------------------------------
            # FINAL STATUS
            # -----------------------------------------

            job["status"] = (
                "COMPLETED"
                if validation.get("valid", False)
                else "COMPLETED_WITH_VALIDATION_ERRORS"
            )

            job["completed_at"] = datetime.now().isoformat()

            job["summary"] = {
                "quality_score": quality_score,
                "validation_passed": validation.get(
                    "valid",
                    False
                ),
                "anomalies_detected": anomaly_count,
                "source_preserved": cleaning_report.get(
                    "source_preserved",
                    False
                ),
            }

        except Exception as error:

            job["status"] = "FAILED"

            job["completed_at"] = datetime.now().isoformat()

            job["errors"].append(
                {
                    "type": type(error).__name__,
                    "message": str(error),
                }
            )

            self.last_job = job

            self.save_report(
                job,
                report_path
            )

            if self.audit_log is not None:

                self.audit_log.record(
                    "Data quality job failed",
                    category="data_job",
                    data={
                        "input_path": input_path,
                        "report_path": report_path,
                        "error": str(error),
                    },
                )

            raise

        self.last_job = job

        self.save_report(
            job,
            report_path
        )

        if self.audit_log is not None:

            self.audit_log.record(
                "Data quality job completed",
                category="data_job",
                data={
                    "input_path": input_path,
                    "output_path": output_path,
                    "report_path": report_path,
                    "status": job["status"],
                    "quality_score": quality_score,
                    "anomalies_detected": anomaly_count,
                },
            )

        return job

    # -------------------------------------------------
    # SAVE REPORT
    # -------------------------------------------------

    def save_report(
        self,
        result,
        output_path,
    ):

        folder = os.path.dirname(
            output_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True
            )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return output_path

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):

        if self.last_job is None:

            return {
                "available": True,
                "state": "IDLE",
            }

        return {
            "available": True,
            "state": self.last_job.get(
                "status",
                "UNKNOWN"
            ),
            "input_path": self.last_job.get(
                "input_path"
            ),
            "output_path": self.last_job.get(
                "output_path"
            ),
            "report_path": self.last_job.get(
                "report_path"
            ),
        }
