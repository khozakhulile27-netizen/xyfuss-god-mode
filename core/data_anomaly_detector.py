import csv
import json
import math
import os
from collections import Counter
from datetime import datetime

from openpyxl import load_workbook


class DataAnomalyDetector:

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

    def load(
        self,
        path
    ):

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
    # NORMALIZE
    # -------------------------------------------------

    def normalize_value(
        self,
        value
    ):

        if value is None:
            return ""

        if isinstance(
            value,
            str
        ):

            return value.strip()

        return value

    # -------------------------------------------------
    # NUMERIC CONVERSION
    # -------------------------------------------------

    def to_number(
        self,
        value
    ):

        value = self.normalize_value(
            value
        )

        if value == "":
            return None

        if isinstance(
            value,
            bool
        ):

            return None

        if isinstance(
            value,
            (int, float)
        ):

            if math.isfinite(
                float(value)
            ):

                return float(value)

            return None

        if isinstance(
            value,
            str
        ):

            cleaned = (
                value
                .replace(",", "")
                .strip()
            )

            try:

                number = float(
                    cleaned
                )

            except ValueError:

                return None

            if math.isfinite(
                number
            ):

                return number

        return None

    # -------------------------------------------------
    # MEDIAN
    # -------------------------------------------------

    def median(
        self,
        values
    ):

        if not values:
            return None

        ordered = sorted(
            values
        )

        middle = (
            len(ordered) // 2
        )

        if len(ordered) % 2:

            return ordered[
                middle
            ]

        return (
            ordered[middle - 1]
            + ordered[middle]
        ) / 2

    # -------------------------------------------------
    # QUARTILES
    # -------------------------------------------------

    def quartiles(
        self,
        values
    ):

        ordered = sorted(
            values
        )

        if len(ordered) < 2:

            return (
                None,
                None
            )

        middle = len(
            ordered
        ) // 2

        if len(ordered) % 2:

            lower = ordered[
                :middle
            ]

            upper = ordered[
                middle + 1:
            ]

        else:

            lower = ordered[
                :middle
            ]

            upper = ordered[
                middle:
            ]

        return (
            self.median(
                lower
            ),
            self.median(
                upper
            )
        )

    # -------------------------------------------------
    # STANDARD DEVIATION
    # -------------------------------------------------

    def standard_deviation(
        self,
        values
    ):

        if len(values) < 2:
            return 0.0

        mean = (
            sum(values)
            / len(values)
        )

        variance = (
            sum(
                (
                    value - mean
                ) ** 2
                for value in values
            )
            / len(values)
        )

        return math.sqrt(
            variance
        )

    # -------------------------------------------------
    # NUMERIC ANALYSIS
    # -------------------------------------------------

    def analyze_numeric_column(
        self,
        rows,
        column
    ):

        values = []
        row_numbers = []

        for row_number, row in enumerate(
            rows,
            start=1
        ):

            if not isinstance(
                row,
                dict
            ):

                continue

            number = self.to_number(
                row.get(column)
            )

            if number is None:
                continue

            values.append(
                number
            )

            row_numbers.append(
                row_number
            )

        if len(values) < 3:

            return None

        mean = (
            sum(values)
            / len(values)
        )

        median = self.median(
            values
        )

        std = self.standard_deviation(
            values
        )

        q1, q3 = self.quartiles(
            values
        )

        if (
            q1 is not None
            and q3 is not None
        ):

            iqr = q3 - q1
            lower_bound = (
                q1 - 1.5 * iqr
            )
            upper_bound = (
                q3 + 1.5 * iqr
            )

        else:

            iqr = None
            lower_bound = None
            upper_bound = None

        anomalies = []

        for value, row_number in zip(
            values,
            row_numbers
        ):

            if std > 0:

                z_score = (
                    value - mean
                ) / std

            else:

                z_score = 0.0

            iqr_outlier = False

            if (
                lower_bound is not None
                and upper_bound is not None
            ):

                iqr_outlier = (
                    value < lower_bound
                    or value > upper_bound
                )

            z_outlier = (
                abs(z_score) >= 3
            )

            if (
                z_outlier
                or iqr_outlier
            ):

                if (
                    z_outlier
                    and iqr_outlier
                ):

                    signal = (
                        "z_score_and_iqr"
                    )

                    confidence = "HIGH"

                elif z_outlier:

                    signal = "z_score"

                    confidence = "MEDIUM"

                else:

                    signal = "iqr"

                    confidence = "MEDIUM"

                if (
                    abs(z_score) >= 5
                ):

                    severity = "HIGH"

                elif (
                    abs(z_score) >= 3
                    or iqr_outlier
                ):

                    severity = "MEDIUM"

                else:

                    severity = "LOW"

                anomalies.append(
                    {
                        "row": row_number,
                        "column": column,
                        "value": value,
                        "mean": round(
                            mean,
                            4
                        ),
                        "median": round(
                            median,
                            4
                        ),
                        "standard_deviation": round(
                            std,
                            4
                        ),
                        "z_score": round(
                            z_score,
                            4
                        ),
                        "q1": (
                            round(
                                q1,
                                4
                            )
                            if q1 is not None
                            else None
                        ),
                        "q3": (
                            round(
                                q3,
                                4
                            )
                            if q3 is not None
                            else None
                        ),
                        "iqr": (
                            round(
                                iqr,
                                4
                            )
                            if iqr is not None
                            else None
                        ),
                        "signal": signal,
                        "confidence": confidence,
                        "severity": severity,
                    }
                )

        return {
            "column": column,
            "count": len(values),
            "mean": round(
                mean,
                4
            ),
            "median": round(
                median,
                4
            ),
            "standard_deviation": round(
                std,
                4
            ),
            "q1": (
                round(
                    q1,
                    4
                )
                if q1 is not None
                else None
            ),
            "q3": (
                round(
                    q3,
                    4
                )
                if q3 is not None
                else None
            ),
            "iqr": (
                round(
                    iqr,
                    4
                )
                if iqr is not None
                else None
            ),
            "anomalies": anomalies,
        }

    # -------------------------------------------------
    # CATEGORICAL FREQUENCY ANALYSIS
    # -------------------------------------------------

    def analyze_categorical_column(
        self,
        rows,
        column
    ):

        values = []

        for row in rows:

            if not isinstance(
                row,
                dict
            ):

                continue

            value = self.normalize_value(
                row.get(column)
            )

            if value == "":
                continue

            if self.to_number(
                value
            ) is not None:

                continue

            values.append(
                str(value)
            )

        if len(values) < 5:

            return None

        frequencies = Counter(
            values
        )

        if len(frequencies) < 2:

            return None

        total = len(
            values
        )

        rare_values = []

        threshold = max(
            1,
            int(
                math.ceil(
                    total * 0.01
                )
            )
        )

        for value, count in (
            frequencies.items()
        ):

            if count <= threshold:

                rare_values.append(
                    {
                        "value": value,
                        "count": count,
                        "frequency_percent": round(
                            (
                                count
                                / total
                            ) * 100,
                            2
                        ),
                    }
                )

        if not rare_values:

            return None

        return {
            "column": column,
            "total_values": total,
            "unique_values": len(
                frequencies
            ),
            "frequencies": dict(
                frequencies
            ),
            "rare_values": rare_values,
        }

    # -------------------------------------------------
    # CAUSE ANALYSIS
    # -------------------------------------------------

    def analyze_possible_causes(
        self,
        anomaly
    ):

        signal = anomaly.get(
            "signal"
        )

        return {
            "status": "unproven",
            "confidence": "LOW",
            "statement": (
                "The data proves that the value is unusual, "
                "but it does not prove why it is unusual."
            ),
            "possibilities": [
                "A legitimate exceptional event occurred.",
                "A data-entry error occurred.",
                "A source-system change occurred.",
                "A unit or formatting difference exists.",
                "A business process changed.",
                "A measurement or collection error occurred.",
            ],
            "signal_used": signal,
        }

    # -------------------------------------------------
    # NEXT EVIDENCE
    # -------------------------------------------------

    def next_evidence(
        self,
        anomaly
    ):

        column = anomaly.get(
            "column"
        )

        return [
            f"Inspect the original record in column '{column}'.",
            "Compare nearby records.",
            "Check timestamps if available.",
            "Check source-system or transaction history.",
            "Confirm units and expected ranges.",
            "Determine whether the event is legitimate.",
        ]

    # -------------------------------------------------
    # SOLUTION
    # -------------------------------------------------

    def recommend_solution(
        self,
        anomaly
    ):

        return {
            "solution": (
                "Investigate the unusual value before "
                "changing or removing it."
            ),
            "actions": [
                "Inspect the affected record.",
                "Verify the original source.",
                "Determine whether the value represents a legitimate event.",
                "Correct it only if evidence proves it is wrong.",
                "Document the decision.",
            ],
            "verification": (
                "Re-run anomaly analysis and verify that "
                "the resulting pattern is understood."
            ),
        }

    # -------------------------------------------------
    # BUILD ANOMALY
    # -------------------------------------------------

    def build_anomaly(
        self,
        anomaly
    ):

        return {
            "finding": (
                f"Column '{anomaly['column']}' contains "
                f"an unusual value: {anomaly['value']}."
            ),
            "evidence": {
                "signal": anomaly.get(
                    "signal"
                ),
                "z_score": anomaly.get(
                    "z_score"
                ),
                "mean": anomaly.get(
                    "mean"
                ),
                "median": anomaly.get(
                    "median"
                ),
                "standard_deviation": anomaly.get(
                    "standard_deviation"
                ),
                "iqr": anomaly.get(
                    "iqr"
                ),
            },
            "severity": anomaly.get(
                "severity",
                "LOW"
            ),
            "confidence": anomaly.get(
                "confidence",
                "LOW"
            ),
            "cause": self.analyze_possible_causes(
                anomaly
            ),
            "next_evidence": self.next_evidence(
                anomaly
            ),
            "solution": self.recommend_solution(
                anomaly
            ),
        }

    # -------------------------------------------------
    # DETECT
    # -------------------------------------------------

    def detect(
        self,
        path
    ):

        rows = self.load(
            path
        )

        columns = set()

        for row in rows:

            if isinstance(
                row,
                dict
            ):

                columns.update(
                    row.keys()
                )

        columns.discard(
            None
        )

        numeric_analysis = []
        categorical_analysis = []
        anomalies = []

        for column in sorted(
            columns,
            key=str
        ):

            numeric = (
                self.analyze_numeric_column(
                    rows,
                    column
                )
            )

            if numeric is not None:

                numeric_analysis.append(
                    numeric
                )

                for anomaly in (
                    numeric[
                        "anomalies"
                    ]
                ):

                    anomalies.append(
                        self.build_anomaly(
                            anomaly
                        )
                    )

            else:

                categorical = (
                    self.analyze_categorical_column(
                        rows,
                        column
                    )
                )

                if categorical is not None:

                    categorical_analysis.append(
                        categorical
                    )

        high_count = sum(
            1
            for item in anomalies
            if item["severity"]
            == "HIGH"
        )

        medium_count = sum(
            1
            for item in anomalies
            if item["severity"]
            == "MEDIUM"
        )

        low_count = sum(
            1
            for item in anomalies
            if item["severity"]
            == "LOW"
        )

        if high_count:

            status = "HIGH_ATTENTION"

        elif medium_count:

            status = "NEEDS_ATTENTION"

        elif low_count:

            status = "MINOR_ANOMALIES"

        else:

            status = "NO_NUMERIC_ANOMALIES_DETECTED"

        report = {
            "detected_at": (
                datetime.now().isoformat()
            ),
            "path": path,
            "rows": len(rows),
            "columns": len(columns),
            "status": status,
            "numeric_columns": numeric_analysis,
            "categorical_columns": categorical_analysis,
            "anomalies": anomalies,
            "summary": {
                "high": high_count,
                "medium": medium_count,
                "low": low_count,
                "total": len(
                    anomalies
                ),
            },
        }

        self.last_report = report

        return report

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
                "No anomaly report available."
            )

            return

        print(
            "\n===== XYFUSS ANOMALY DETECTOR ====="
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
            "Status:",
            report["status"]
        )

        print(
            "\nTotal anomalies:",
            report[
                "summary"
            ]["total"]
        )

        print(
            "High:",
            report[
                "summary"
            ]["high"]
        )

        print(
            "Medium:",
            report[
                "summary"
            ]["medium"]
        )

        print(
            "Low:",
            report[
                "summary"
            ]["low"]
        )

        if report[
            "anomalies"
        ]:

            print(
                "\n===== FINDINGS ====="
            )

            for number, anomaly in enumerate(
                report[
                    "anomalies"
                ],
                start=1
            ):

                print(
                    f"\n[{number}] "
                    f"{anomaly['severity']} "
                    f"— {anomaly['finding']}"
                )

                print(
                    "EVIDENCE:"
                )

                print(
                    "  ",
                    anomaly["evidence"]
                )

                print(
                    "CONFIDENCE:",
                    anomaly["confidence"]
                )

                cause = anomaly[
                    "cause"
                ]

                print(
                    "\nCAUSE STATUS:",
                    cause["status"]
                )

                print(
                    "CAUSE CONFIDENCE:",
                    cause["confidence"]
                )

                print(
                    "POSSIBLE CAUSES:"
                )

                for item in (
                    cause[
                        "possibilities"
                    ]
                ):

                    print(
                        f"  - {item}"
                    )

                print(
                    "NEXT EVIDENCE:"
                )

                for item in (
                    anomaly[
                        "next_evidence"
                    ]
                ):

                    print(
                        f"  - {item}"
                    )

                solution = anomaly[
                    "solution"
                ]

                print(
                    "SOLUTION:"
                )

                print(
                    "  ",
                    solution[
                        "solution"
                    ]
                )

                print(
                    "ACTION PLAN:"
                )

                for action in (
                    solution[
                        "actions"
                    ]
                ):

                    print(
                        f"  - {action}"
                    )

                print(
                    "VERIFICATION:"
                )

                print(
                    "  ",
                    solution[
                        "verification"
                    ]
                )

        else:

            print(
                "\nNo numerical anomalies detected."
            )
