import csv
import json
import os
from collections import Counter

from openpyxl import load_workbook
from datetime import datetime


class DataProfiler:

    def __init__(self):

        self.last_profile = None

    # -------------------------------------------------
    # LOAD DATA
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

                reader = csv.DictReader(
                    file
                )

                return list(reader)

        if extension == ".json":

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

        raise ValueError(
            "Unsupported file type. "
            "Supported formats: CSV, JSON, and XLSX."
        )

    # -------------------------------------------------
    # VALUE TYPE
    # -------------------------------------------------

    def detect_type(
        self,
        values
    ):

        cleaned = [
            value
            for value in values
            if value not in (
                None,
                ""
            )
        ]

        if not cleaned:

            return "empty"

        numeric = 0
        boolean = 0

        for value in cleaned:

            text = str(
                value
            ).strip().lower()

            try:

                float(text)
                numeric += 1
                continue

            except (
                TypeError,
                ValueError
            ):
                pass

            if text in {
                "true",
                "false",
                "yes",
                "no",
                "0",
                "1",
            }:

                boolean += 1

        total = len(
            cleaned
        )

        if numeric == total:
            return "numeric"

        if boolean == total:
            return "boolean"

        return "text"

    # -------------------------------------------------
    # DUPLICATE KEY

    @staticmethod
    def row_key(row):
        return json.dumps(
            row,
            sort_keys=True,
            ensure_ascii=False,
            default=str,
        )

    # PROFILE
    # -------------------------------------------------

    def profile(
        self,
        path,
        sample_size=1000
    ):

        rows = self.load(
            path
        )

        total_rows = len(
            rows
        )

        sample = rows[
            :sample_size
        ]

        columns = set()

        for row in sample:

            if isinstance(row, dict):

                columns.update(
                    row.keys()
                )

        column_profiles = {}

        for column in sorted(
            columns
        ):

            values = [
                row.get(column)
                for row in sample
            ]

            missing = sum(
                1
                for value in values
                if value in (
                    None,
                    ""
                )
            )

            non_missing = [
                value
                for value in values
                if value not in (
                    None,
                    ""
                )
            ]

            unique = len(
                {
                    str(value)
                    for value in non_missing
                }
            )

            detected_type = self.detect_type(
                values
            )

            profile = {
                "type": detected_type,
                "rows_sampled": len(
                    values
                ),
                "missing": missing,
                "missing_percent": (
                    round(
                        (
                            missing
                            / len(values)
                        ) * 100,
                        2
                    )
                    if values
                    else 0
                ),
                "unique": unique,
                "unique_percent": (
                    round(
                        (
                            unique
                            / len(non_missing)
                        ) * 100,
                        2
                    )
                    if non_missing
                    else 0
                ),
            }

            if detected_type == "numeric":

                numbers = []

                for value in non_missing:

                    try:

                        numbers.append(
                            float(value)
                        )

                    except (
                        TypeError,
                        ValueError
                    ):
                        pass

                if numbers:

                    profile.update(
                        {
                            "minimum": min(
                                numbers
                            ),
                            "maximum": max(
                                numbers
                            ),
                            "average": (
                                sum(numbers)
                                / len(numbers)
                            ),
                        }
                    )

            elif detected_type == "text":

                counts = Counter(
                    str(value)
                    for value in non_missing
                )

                profile["top_values"] = (
                    counts.most_common(5)
                )

            column_profiles[column] = profile

        duplicate_rows = (
            total_rows
            - len(
                {
                    json.dumps(
                        row,
                        sort_keys=True
                    )
                    for row in rows
                }
            )
        )

        result = {
            "path": path,
            "profiled_at": (
                datetime.now().isoformat()
            ),
            "total_rows": total_rows,
            "rows_sampled": len(sample),
            "columns": len(columns),
            "duplicate_rows": duplicate_rows,
            "column_profiles": column_profiles,
        }

        self.last_profile = result

        return result

    # -------------------------------------------------
    # SHOW
    # -------------------------------------------------

    def show(
        self,
        profile=None
    ):

        profile = (
            profile
            if profile is not None
            else self.last_profile
        )

        if not profile:

            print(
                "No data profile available."
            )

            return

        print(
            "\n===== XYFUSS DATA PROFILE ====="
        )

        print(
            "File:",
            profile["path"]
        )

        print(
            "Rows:",
            profile["total_rows"]
        )

        print(
            "Sampled:",
            profile["rows_sampled"]
        )

        print(
            "Columns:",
            profile["columns"]
        )

        print(
            "Duplicate rows:",
            profile["duplicate_rows"]
        )

        print(
            "\n===== COLUMNS ====="
        )

        for name, data in (
            profile[
                "column_profiles"
            ].items()
        ):

            print(
                f"\n{name}"
            )

            print(
                "  Type:",
                data["type"]
            )

            print(
                "  Missing:",
                data["missing"],
                f"({data['missing_percent']}%)"
            )

            print(
                "  Unique:",
                data["unique"],
                f"({data['unique_percent']}%)"
            )

            if "minimum" in data:

                print(
                    "  Minimum:",
                    data["minimum"]
                )

                print(
                    "  Maximum:",
                    data["maximum"]
                )

                print(
                    "  Average:",
                    round(
                        data["average"],
                        4
                    )
                )

            if "top_values" in data:

                print(
                    "  Top values:",
                    data["top_values"]
                )
