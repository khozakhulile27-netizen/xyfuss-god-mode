import csv
import json
import os
import shutil
from collections import OrderedDict

from openpyxl import load_workbook, Workbook
from datetime import datetime


class DataCleaner:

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
    # CLEAN TEXT
    # -------------------------------------------------

    def normalize_text(
        self,
        value
    ):

        if not isinstance(
            value,
            str
        ):
            return value

        return (
            value
            .strip()
        )

    # -------------------------------------------------
    # DUPLICATE KEY
    # -------------------------------------------------

    def row_key(
        self,
        row
    ):

        return json.dumps(
            row,
            sort_keys=True,
            ensure_ascii=False
        )

    # -------------------------------------------------
    # CLEAN ROWS
    # -------------------------------------------------

    def clean_rows(
        self,
        rows,
        remove_duplicates=True,
        trim_text=True,
        remove_empty_rows=True,
    ):

        cleaned = []

        report = {
            "rows_input": len(rows),
            "rows_output": 0,
            "duplicates_removed": 0,
            "empty_rows_removed": 0,
            "text_values_normalized": 0,
            "changes": [],
        }

        seen = set()

        for index, row in enumerate(
            rows,
            start=1
        ):

            if not isinstance(
                row,
                dict
            ):
                report["changes"].append(
                    {
                        "row": index,
                        "action": "skipped",
                        "reason": (
                            "Row is not a dictionary."
                        ),
                    }
                )
                continue

            current = OrderedDict()

            for key, value in row.items():

                clean_key = key

                if trim_text:
                    clean_key = (
                        self.normalize_text(
                            key
                        )
                        if isinstance(
                            key,
                            str
                        )
                        else key
                    )

                clean_value = value

                if trim_text:

                    normalized = (
                        self.normalize_text(
                            value
                        )
                    )

                    if normalized != value:

                        report[
                            "text_values_normalized"
                        ] += 1

                        report["changes"].append(
                            {
                                "row": index,
                                "column": clean_key,
                                "action": (
                                    "trim_whitespace"
                                ),
                                "before": value,
                                "after": normalized,
                            }
                        )

                    clean_value = normalized

                current[clean_key] = clean_value

            if remove_empty_rows:

                if all(
                    value in (
                        None,
                        ""
                    )
                    for value in current.values()
                ):

                    report[
                        "empty_rows_removed"
                    ] += 1

                    report["changes"].append(
                        {
                            "row": index,
                            "action": (
                                "remove_empty_row"
                            ),
                        }
                    )

                    continue

            if remove_duplicates:

                key = self.row_key(
                    current
                )

                if key in seen:

                    report[
                        "duplicates_removed"
                    ] += 1

                    report["changes"].append(
                        {
                            "row": index,
                            "action": (
                                "remove_duplicate"
                            ),
                        }
                    )

                    continue

                seen.add(key)

            cleaned.append(
                dict(current)
            )

        report["rows_output"] = len(
            cleaned
        )

        return cleaned, report

    # -------------------------------------------------
    # SAVE
    # -------------------------------------------------

    def save(
        self,
        rows,
        output_path
    ):

        folder = os.path.dirname(
            output_path
        )

        if folder:

            os.makedirs(
                folder,
                exist_ok=True
            )

        extension = (
            os.path.splitext(
                output_path
            )[1]
            .lower()
        )

        if extension == ".xlsx":
            workbook = Workbook()
            try:
                worksheet = workbook.active

                columns = []
                for row in rows:
                    for key in row.keys():
                        if key not in columns:
                            columns.append(key)

                worksheet.append(columns)

                for row in rows:
                    worksheet.append(
                        [row.get(column) for column in columns]
                    )

                workbook.save(output_path)
            finally:
                workbook.close()

            return

        if extension == ".csv":

            columns = []

            for row in rows:

                for key in row.keys():

                    if key not in columns:

                        columns.append(key)

            with open(
                output_path,
                "w",
                encoding="utf-8",
                newline=""
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=columns
                )

                writer.writeheader()
                writer.writerows(rows)

            return

        if extension == ".json":

            with open(
                output_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    rows,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            return

        raise ValueError(
            "Unsupported output format."
        )

    # -------------------------------------------------
    # CLEAN DATASET
    # -------------------------------------------------

    def clean(
        self,
        input_path,
        output_path=None,
        remove_duplicates=True,
        trim_text=True,
        remove_empty_rows=True,
    ):

        rows = self.load(
            input_path
        )

        cleaned, report = self.clean_rows(
            rows,
            remove_duplicates=remove_duplicates,
            trim_text=trim_text,
            remove_empty_rows=remove_empty_rows,
        )

        if output_path is None:

            extension = (
                os.path.splitext(
                    input_path
                )[1]
                .lower()
            )

            base = os.path.splitext(
                input_path
            )[0]

            output_path = (
                f"{base}_cleaned{extension}"
            )

        # Protect source data.
        if os.path.abspath(
            input_path
        ) == os.path.abspath(
            output_path
        ):

            raise ValueError(
                "Refusing to overwrite the source dataset."
            )

        self.save(
            cleaned,
            output_path
        )

        # Preserve a copy of the original path
        # for the report rather than modifying it.
        report.update(
            {
                "input_path": input_path,
                "output_path": output_path,
                "cleaned_at": (
                    datetime.now().isoformat()
                ),
                "source_preserved": True,
            }
        )

        self.last_report = report

        return {
            "rows": cleaned,
            "report": report,
        }

    # -------------------------------------------------
    # REPORT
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
                "No cleaning report available."
            )

            return

        print(
            "\n===== XYFUSS DATA CLEANING ====="
        )

        print(
            "Input:",
            report.get(
                "input_path",
                ""
            )
        )

        print(
            "Output:",
            report.get(
                "output_path",
                ""
            )
        )

        print(
            "Rows input:",
            report.get(
                "rows_input",
                0
            )
        )

        print(
            "Rows output:",
            report.get(
                "rows_output",
                0
            )
        )

        print(
            "Duplicates removed:",
            report.get(
                "duplicates_removed",
                0
            )
        )

        print(
            "Empty rows removed:",
            report.get(
                "empty_rows_removed",
                0
            )
        )

        print(
            "Text values normalized:",
            report.get(
                "text_values_normalized",
                0
            )
        )

        print(
            "Source preserved:",
            report.get(
                "source_preserved",
                False
            )
        )

        print(
            "Changes recorded:",
            len(
                report.get(
                    "changes",
                    []
                )
            )
        )
