import csv
import json
import os
from datetime import datetime

from openpyxl import load_workbook


class DataValidator:

    SUPPORTED_FORMATS = {
        ".csv",
        ".json",
        ".xlsx",
    }

    def __init__(self):
        self.last_report = None

    # -------------------------------------------------
    # LOAD
    # -------------------------------------------------

    def load(self, path):

        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Data file not found: {path}"
            )

        extension = (
            os.path.splitext(path)[1]
            .lower()
        )

        if extension not in self.SUPPORTED_FORMATS:
            raise ValueError(
                "Unsupported file type. "
                "Supported formats: CSV, JSON, and XLSX."
            )

        if extension == ".xlsx":
            workbook = load_workbook(path, read_only=True, data_only=True)
            try:
                worksheet = workbook.active
                rows = worksheet.iter_rows(values_only=True)
                headers = next(rows, None)

                if headers is None:
                    return []

                headers = [
                    str(header).strip()
                    if header is not None
                    else ""
                    for header in headers
                ]

                return [
                    dict(zip(headers, row))
                    for row in rows
                    if any(value not in (None, "") for value in row)
                ]
            finally:
                workbook.close()

        if extension == ".csv":

            with open(
                path,
                "r",
                encoding="utf-8",
                newline=""
            ) as file:

                return list(
                    csv.DictReader(file)
                )

        with open(
            path,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        if isinstance(data, list):
            return data

        if isinstance(data, dict):
            return [data]

        raise ValueError(
            "JSON must contain an object or list."
        )

    # -------------------------------------------------
    # VALIDATE
    # -------------------------------------------------

    def validate(
        self,
        path,
        required_columns=None,
        allow_duplicates=True,
        max_missing_percent=100.0,
    ):

        rows = self.load(path)

        required_columns = (
            required_columns
            if required_columns is not None
            else []
        )

        columns = set()

        for row in rows:

            if isinstance(row, dict):
                columns.update(
                    row.keys()
                )

        missing_columns = [
            column
            for column in required_columns
            if column not in columns
        ]

        duplicate_count = (
            len(rows)
            - len(
                {
                    json.dumps(
                        row,
                        sort_keys=True,
                        ensure_ascii=False
                    )
                    for row in rows
                }
            )
        )

        column_report = {}

        for column in sorted(columns):

            values = [
                row.get(column)
                for row in rows
                if isinstance(row, dict)
            ]

            missing = sum(
                1
                for value in values
                if value in (
                    None,
                    ""
                )
            )

            missing_percent = (
                (
                    missing
                    / len(values)
                ) * 100
                if values
                else 0
            )

            column_report[column] = {
                "rows": len(values),
                "missing": missing,
                "missing_percent": round(
                    missing_percent,
                    2
                ),
                "valid": (
                    missing_percent
                    <= max_missing_percent
                ),
            }

        errors = []

        if missing_columns:

            errors.append(
                {
                    "type": "missing_columns",
                    "columns": missing_columns,
                }
            )

        if (
            not allow_duplicates
            and duplicate_count > 0
        ):

            errors.append(
                {
                    "type": "duplicates",
                    "count": duplicate_count,
                }
            )

        for column, report in (
            column_report.items()
        ):

            if not report["valid"]:

                errors.append(
                    {
                        "type": "missing_values",
                        "column": column,
                        "missing_percent": (
                            report["missing_percent"]
                        ),
                        "allowed_percent": (
                            max_missing_percent
                        ),
                    }
                )

        valid = not errors

        result = {
            "path": path,
            "validated_at": (
                datetime.now().isoformat()
            ),
            "valid": valid,
            "rows": len(rows),
            "columns": len(columns),
            "missing_columns": missing_columns,
            "duplicate_rows": duplicate_count,
            "column_report": column_report,
            "errors": errors,
        }

        self.last_report = result

        return result

    # -------------------------------------------------
    # QUALITY SCORE
    # -------------------------------------------------

    def quality_score(
        self,
        report=None
    ):

        report = (
            report
            if report is not None
            else self.last_report
        )

        if not report:

            raise ValueError(
                "No validation report available."
            )

        score = 100.0

        if report["missing_columns"]:
            score -= 30.0

        if report["duplicate_rows"] > 0:
            score -= min(
                20.0,
                report["duplicate_rows"] * 5.0
            )

        column_reports = list(
            report["column_report"].values()
        )

        if column_reports:

            average_missing = (
                sum(
                    item["missing_percent"]
                    for item in column_reports
                )
                / len(column_reports)
            )

            score -= min(
                30.0,
                average_missing * 0.5
            )

        score = max(
            0.0,
            min(
                100.0,
                round(
                    score,
                    2
                )
            )
        )

        # -------------------------------------------------
        # IMPORTANT SAFETY RULE
        # -------------------------------------------------

        # A dataset with validation errors cannot
        # receive an "excellent" grade.

        if not report["valid"]:

            if score >= 75:
                grade = "needs_attention"
            elif score >= 50:
                grade = "poor"
            else:
                grade = "critical"

        elif score >= 90:

            grade = "excellent"

        elif score >= 75:

            grade = "good"

        elif score >= 50:

            grade = "needs_attention"

        else:

            grade = "poor"

        result = {
            "score": score,
            "grade": grade,
        }

        report["quality"] = result

        return result

    # -------------------------------------------------
    # SHOW
    # -------------------------------------------------

    def show_report(
        self,
        report=None
    ):

        report = (
            report
            if report is not None
            else self.last_report
        )

        if not report:

            print(
                "No validation report available."
            )

            return

        quality = report.get(
            "quality"
        )

        if quality is None:

            quality = self.quality_score(
                report
            )

        print(
            "\n===== XYFUSS DATA VALIDATION ====="
        )

        print(
            "File:",
            report["path"]
        )

        print(
            "Rows:",
            report["rows"]
        )

        print(
            "Columns:",
            report["columns"]
        )

        print(
            "Valid:",
            report["valid"]
        )

        print(
            "Duplicate rows:",
            report["duplicate_rows"]
        )

        print(
            "Quality score:",
            quality["score"]
        )

        print(
            "Quality grade:",
            quality["grade"]
        )

        if report["missing_columns"]:

            print(
                "Missing required columns:",
                ", ".join(
                    report["missing_columns"]
                )
            )

        if report["errors"]:

            print(
                "\n===== VALIDATION ERRORS ====="
            )

            for error in report["errors"]:

                print(
                    "-",
                    error
                )

        else:

            print(
                "\nNo validation errors."
            )
