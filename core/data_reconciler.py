import csv
import json
import os
from collections import Counter
from datetime import datetime


class DataReconciler:

    SUPPORTED_FORMATS = {
        ".csv",
        ".json",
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
                "Supported formats: CSV and JSON."
            )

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
    # INDEX
    # -------------------------------------------------

    def build_index(
        self,
        rows,
        key
    ):

        index = {}
        duplicate_keys = {}
        empty_keys = []

        for row_number, row in enumerate(
            rows,
            start=1
        ):

            if not isinstance(
                row,
                dict
            ):

                continue

            normalized_key = (
                self.normalize_value(
                    row.get(key)
                )
            )

            if normalized_key == "":

                empty_keys.append(
                    {
                        "row": row_number
                    }
                )

                continue

            row_copy = dict(
                row
            )

            row_copy[
                "_row_number"
            ] = row_number

            if normalized_key in index:

                if normalized_key not in duplicate_keys:

                    duplicate_keys[
                        normalized_key
                    ] = [
                        index[
                            normalized_key
                        ]
                    ]

                duplicate_keys[
                    normalized_key
                ].append(
                    row_copy
                )

            else:

                index[
                    normalized_key
                ] = row_copy

        return (
            index,
            duplicate_keys,
            empty_keys,
        )

    # -------------------------------------------------
    # COMPARE ROWS
    # -------------------------------------------------

    def compare_rows(
        self,
        row_a,
        row_b,
        compare_fields=None
    ):

        fields = (
            set(row_a.keys())
            | set(row_b.keys())
        )

        fields.discard(
            "_row_number"
        )

        if compare_fields is not None:

            fields &= set(
                compare_fields
            )

        mismatches = []

        for field in sorted(
            fields
        ):

            value_a = (
                self.normalize_value(
                    row_a.get(field)
                )
            )

            value_b = (
                self.normalize_value(
                    row_b.get(field)
                )
            )

            if value_a != value_b:

                mismatches.append(
                    {
                        "field": field,
                        "source_a": value_a,
                        "source_b": value_b,
                    }
                )

        return mismatches

    # -------------------------------------------------
    # SEVERITY
    # -------------------------------------------------

    def severity(
        self,
        issue_type,
        mismatch_count=0
    ):

        if issue_type in {
            "empty_key",
            "duplicate_key",
            "missing_from_a",
            "missing_from_b",
        }:

            return "HIGH"

        if issue_type == "field_mismatch":

            if mismatch_count >= 5:

                return "HIGH"

            return "MEDIUM"

        if issue_type == "unresolved_match":

            return "HIGH"

        return "LOW"

    # -------------------------------------------------
    # CAUSE KNOWLEDGE
    # -------------------------------------------------

    def possible_causes(
        self,
        issue_type
    ):

        causes = {

            "empty_key": [
                "The identifier may have been omitted.",
                "The identifier may have been lost during import.",
                "The source record may be incomplete.",
                "The selected matching key may not exist for the record.",
            ],

            "duplicate_key": [
                "The matching key may not be unique.",
                "A duplicate import may have occurred.",
                "Legitimate separate records may share the key.",
                "The chosen matching key may be incorrect.",
            ],

            "missing_from_a": [
                "Synchronization may be delayed.",
                "The record may have been intentionally excluded.",
                "The record may have been deleted.",
                "An import may have failed.",
                "Source A may apply a filter.",
            ],

            "missing_from_b": [
                "Synchronization may be delayed.",
                "The record may have been intentionally excluded.",
                "The record may have been deleted.",
                "An import may have failed.",
                "Source B may apply a filter.",
            ],

            "field_mismatch": [
                "The sources may have different update times.",
                "A manual edit may exist in one source.",
                "Business rules may differ.",
                "An adjustment may exist in one source.",
                "Rounding or formatting may differ.",
                "Synchronization may be incomplete.",
            ],

            "unresolved_match": [
                "The matching key is ambiguous.",
                "Duplicate records prevent safe pairing.",
                "The selected matching key may be insufficient.",
            ],
        }

        return causes.get(
            issue_type,
            [
                "Additional evidence is required."
            ]
        )

    # -------------------------------------------------
    # NEXT EVIDENCE
    # -------------------------------------------------

    def next_evidence(
        self,
        issue_type
    ):

        evidence = {

            "empty_key": [
                "Inspect the affected record.",
                "Check alternate identifiers.",
                "Check the source-of-truth system.",
                "Recover the key only from trusted evidence.",
            ],

            "duplicate_key": [
                "Inspect every record using the key.",
                "Determine whether duplicates are legitimate.",
                "Review import history.",
                "Confirm whether the matching key is correct.",
            ],

            "missing_from_a": [
                "Compare timestamps.",
                "Inspect synchronization/import history.",
                "Check source-specific filtering.",
                "Check deletion/archival history.",
                "Identify the authoritative source.",
            ],

            "missing_from_b": [
                "Compare timestamps.",
                "Inspect synchronization/import history.",
                "Check source-specific filtering.",
                "Check deletion/archival history.",
                "Identify the authoritative source.",
            ],

            "field_mismatch": [
                "Compare source timestamps.",
                "Compare record versions.",
                "Inspect adjustment history.",
                "Check source-specific business rules.",
                "Determine the authoritative source.",
            ],

            "unresolved_match": [
                "Inspect all records with the matching key.",
                "Determine the correct record identity.",
                "Consider a stronger composite matching key.",
                "Do not modify either source until identity is resolved.",
            ],
        }

        return evidence.get(
            issue_type,
            [
                "Gather additional evidence."
            ]
        )

    # -------------------------------------------------
    # SOLUTION
    # -------------------------------------------------

    def solution(
        self,
        issue_type,
        context=None
    ):

        context = context or {}

        if issue_type == "duplicate_key":

            return {
                "solution": (
                    "Resolve the duplicate identity problem "
                    "before trusting reconciliation results."
                ),
                "actions": [
                    "Inspect duplicate records.",
                    "Confirm whether duplicates are legitimate.",
                    "Confirm the matching-key definition.",
                    "Choose an authorized correction.",
                    "Reconcile again.",
                ],
                "verification": (
                    "The key must become unique or the "
                    "intentional duplicates must be explicitly modeled."
                ),
            }

        if issue_type == "unresolved_match":

            return {
                "solution": (
                    "Do not treat the record as reconciled "
                    "until its identity is unambiguous."
                ),
                "actions": [
                    "Inspect all candidate records.",
                    "Find a stronger identifying key.",
                    "Compare additional fields.",
                    "Confirm record identity.",
                    "Reconcile again.",
                ],
                "verification": (
                    "Every trusted match must have an "
                    "unambiguous identity."
                ),
            }

        if issue_type == "field_mismatch":

            field = context.get(
                "field",
                "the field"
            )

            return {
                "solution": (
                    f"Investigate the {field} difference "
                    "before changing either source."
                ),
                "actions": [
                    "Compare timestamps or versions.",
                    "Inspect adjustments.",
                    "Check business rules.",
                    "Identify the authoritative value.",
                    "Change only after authorization.",
                ],
                "verification": (
                    "Reconcile again and confirm the field "
                    "matches or has a documented exception."
                ),
            }

        if issue_type == "missing_from_a":

            return {
                "solution": (
                    "Determine why the record exists in "
                    "Source B but not Source A."
                ),
                "actions": [
                    "Compare timestamps.",
                    "Inspect synchronization history.",
                    "Check filtering.",
                    "Check deletion/archival history.",
                    "Identify the authoritative source.",
                    "Synchronize only after authorization.",
                ],
                "verification": (
                    "The record should be present in both "
                    "sources or explicitly documented as excluded."
                ),
            }

        if issue_type == "missing_from_b":

            return {
                "solution": (
                    "Determine why the record exists in "
                    "Source A but not Source B."
                ),
                "actions": [
                    "Compare timestamps.",
                    "Inspect synchronization history.",
                    "Check filtering.",
                    "Check deletion/archival history.",
                    "Identify the authoritative source.",
                    "Synchronize only after authorization.",
                ],
                "verification": (
                    "The record should be present in both "
                    "sources or explicitly documented as excluded."
                ),
            }

        if issue_type == "empty_key":

            return {
                "solution": (
                    "Recover or determine the correct identifier "
                    "using trusted evidence."
                ),
                "actions": [
                    "Inspect the record.",
                    "Check alternate identifiers.",
                    "Check the authoritative source.",
                    "Restore the identifier only after evidence confirms it.",
                    "Reconcile again.",
                ],
                "verification": (
                    "The record must have a valid matching key."
                ),
            }

        return {
            "solution": (
                "Gather more evidence before making a correction."
            ),
            "actions": [
                "Inspect the affected records.",
                "Gather supporting evidence.",
                "Determine the authoritative source.",
            ],
            "verification": (
                "Repeat reconciliation after the correction."
            ),
        }

    # -------------------------------------------------
    # ISSUE BUILDER
    # -------------------------------------------------

    def build_issue(
        self,
        issue_type,
        key,
        fact,
        context=None
    ):

        context = context or {}

        return {
            "issue_type": issue_type,
            "key": key,
            "severity": self.severity(
                issue_type,
                context.get(
                    "mismatch_count",
                    0
                )
            ),
            "fact": fact,
            "evidence_confidence": (
                "HIGH"
                if fact
                else "LOW"
            ),
            "cause_analysis": {
                "status": "unproven",
                "confidence": "LOW",
                "possibilities": (
                    self.possible_causes(
                        issue_type
                    )
                ),
                "statement": (
                    "No single root cause has been "
                    "proven by the current evidence."
                ),
            },
            "next_evidence": (
                self.next_evidence(
                    issue_type
                )
            ),
            "solution": self.solution(
                issue_type,
                context
            ),
        }

    # -------------------------------------------------
    # RECONCILE
    # -------------------------------------------------

    def reconcile(
        self,
        source_a,
        source_b,
        key,
        compare_fields=None
    ):

        rows_a = self.load(
            source_a
        )

        rows_b = self.load(
            source_b
        )

        (
            index_a,
            duplicates_a,
            empty_a
        ) = self.build_index(
            rows_a,
            key
        )

        (
            index_b,
            duplicates_b,
            empty_b
        ) = self.build_index(
            rows_b,
            key
        )

        keys_a = set(
            index_a
        )

        keys_b = set(
            index_b
        )

        shared = (
            keys_a & keys_b
        )

        only_a = (
            keys_a - keys_b
        )

        only_b = (
            keys_b - keys_a
        )

        issues = []

        # -------------------------------------------------
        # EMPTY KEYS
        # -------------------------------------------------

        for item in empty_a:

            issues.append(
                self.build_issue(
                    "empty_key",
                    None,
                    {
                        "source": "A",
                        "row": item["row"],
                        "statement": (
                            "Source A contains a record "
                            "without a matching key."
                        ),
                    }
                )
            )

        for item in empty_b:

            issues.append(
                self.build_issue(
                    "empty_key",
                    None,
                    {
                        "source": "B",
                        "row": item["row"],
                        "statement": (
                            "Source B contains a record "
                            "without a matching key."
                        ),
                    }
                )
            )

        # -------------------------------------------------
        # DUPLICATES
        # -------------------------------------------------

        for key_value, records in (
            duplicates_a.items()
        ):

            issues.append(
                self.build_issue(
                    "duplicate_key",
                    key_value,
                    {
                        "source": "A",
                        "key": key_value,
                        "rows": [
                            row[
                                "_row_number"
                            ]
                            for row in records
                        ],
                        "statement": (
                            "Source A contains multiple "
                            "records with the same matching key."
                        ),
                    }
                )
            )

        for key_value, records in (
            duplicates_b.items()
        ):

            issues.append(
                self.build_issue(
                    "duplicate_key",
                    key_value,
                    {
                        "source": "B",
                        "key": key_value,
                        "rows": [
                            row[
                                "_row_number"
                            ]
                            for row in records
                        ],
                        "statement": (
                            "Source B contains multiple "
                            "records with the same matching key."
                        ),
                    }
                )
            )

        # -------------------------------------------------
        # MISSING RECORDS
        # -------------------------------------------------

        for key_value in sorted(
            only_b,
            key=str
        ):

            issues.append(
                self.build_issue(
                    "missing_from_a",
                    key_value,
                    {
                        "matching_key": key_value,
                        "source_present": "B",
                        "source_missing": "A",
                        "statement": (
                            "The record exists in Source B "
                            "but not Source A."
                        ),
                    }
                )
            )

        for key_value in sorted(
            only_a,
            key=str
        ):

            issues.append(
                self.build_issue(
                    "missing_from_b",
                    key_value,
                    {
                        "matching_key": key_value,
                        "source_present": "A",
                        "source_missing": "B",
                        "statement": (
                            "The record exists in Source A "
                            "but not Source B."
                        ),
                    }
                )
            )

        # -------------------------------------------------
        # SHARED RECORDS
        # -------------------------------------------------

        safe_matches = []
        unresolved_matches = []
        mismatches = []

        for key_value in sorted(
            shared,
            key=str
        ):

            ambiguous = (
                key_value in duplicates_a
                or key_value in duplicates_b
            )

            if ambiguous:

                unresolved_matches.append(
                    key_value
                )

                issues.append(
                    self.build_issue(
                        "unresolved_match",
                        key_value,
                        {
                            "matching_key": key_value,
                            "statement": (
                                "The key exists in both sources "
                                "but cannot be trusted for a "
                                "one-to-one reconciliation because "
                                "at least one source contains duplicates."
                            ),
                        }
                    )
                )

                continue

            row_a = index_a[
                key_value
            ]

            row_b = index_b[
                key_value
            ]

            differences = self.compare_rows(
                row_a,
                row_b,
                compare_fields
            )

            if differences:

                mismatches.append(
                    {
                        "key": key_value,
                        "mismatches": differences,
                    }
                )

                for difference in differences:

                    issues.append(
                        self.build_issue(
                            "field_mismatch",
                            key_value,
                            {
                                "matching_key": key_value,
                                "field": difference[
                                    "field"
                                ],
                                "source_a": difference[
                                    "source_a"
                                ],
                                "source_b": difference[
                                    "source_b"
                                ],
                                "statement": (
                                    "The field value differs "
                                    "between the two sources."
                                ),
                            },
                            {
                                "field": difference[
                                    "field"
                                ],
                                "mismatch_count": len(
                                    differences
                                ),
                            }
                        )
                    )

            else:

                safe_matches.append(
                    key_value
                )

        # -------------------------------------------------
        # SUMMARY
        # -------------------------------------------------

        issue_counts = Counter(
            issue[
                "issue_type"
            ]
            for issue in issues
        )

        severity_counts = {
            "critical": sum(
                1
                for issue in issues
                if issue[
                    "severity"
                ] == "CRITICAL"
            ),
            "high": sum(
                1
                for issue in issues
                if issue[
                    "severity"
                ] == "HIGH"
            ),
            "medium": sum(
                1
                for issue in issues
                if issue[
                    "severity"
                ] == "MEDIUM"
            ),
            "low": sum(
                1
                for issue in issues
                if issue[
                    "severity"
                ] == "LOW"
            ),
        }

        if severity_counts[
            "critical"
        ]:

            status = "CRITICAL"

        elif severity_counts[
            "high"
        ]:

            status = "HIGH_RISK"

        elif severity_counts[
            "medium"
        ]:

            status = "NEEDS_ATTENTION"

        elif severity_counts[
            "low"
        ]:

            status = "MINOR_ISSUES"

        else:

            status = "RECONCILED"

        report = {
            "reconciled_at": (
                datetime.now().isoformat()
            ),
            "source_a": source_a,
            "source_b": source_b,
            "matching_key": key,
            "source_a_rows": len(rows_a),
            "source_b_rows": len(rows_b),

            # Important distinction:
            "matched_keys": len(
                shared
            ),
            "safe_matches": len(
                safe_matches
            ),
            "mismatched_records": len(
                mismatches
            ),
            "unresolved_records": len(
                unresolved_matches
            ),

            "missing_from_a": len(
                only_b
            ),
            "missing_from_b": len(
                only_a
            ),

            "duplicate_keys": (
                len(duplicates_a)
                + len(duplicates_b)
            ),

            "empty_keys": (
                len(empty_a)
                + len(empty_b)
            ),

            "issue_counts": dict(
                issue_counts
            ),

            "severity_counts": severity_counts,

            "overall_status": status,

            "safe_match_keys": safe_matches,

            "unresolved_match_keys": (
                unresolved_matches
            ),

            "missing_keys_a": sorted(
                only_b,
                key=str
            ),

            "missing_keys_b": sorted(
                only_a,
                key=str
            ),

            "mismatches": mismatches,

            "issues": issues,
        }

        report[
            "answer"
        ] = self.build_answer(
            report
        )

        self.last_report = report

        return report

    # -------------------------------------------------
    # ANSWER
    # -------------------------------------------------

    def build_answer(
        self,
        report
    ):

        if not report[
            "issues"
        ]:

            return {
                "finding": (
                    "All indexed records were "
                    "reconciled safely."
                ),
                "confidence": "HIGH",
                "solution": (
                    "No corrective action is required."
                ),
                "action": (
                    "Continue monitoring."
                ),
                "verification": (
                    "Repeat reconciliation during "
                    "the next review."
                ),
            }

        if report[
            "unresolved_records"
        ]:

            solution = (
                "Resolve ambiguous record identity "
                "before trusting the reconciliation."
            )

        elif report[
            "mismatched_records"
        ]:

            solution = (
                "Investigate the field differences "
                "before changing either source."
            )

        else:

            solution = (
                "Investigate the missing or structural "
                "issues before synchronization."
            )

        high_issues = (
            report[
                "severity_counts"
            ]["high"]
        )

        if high_issues:

            confidence = "MEDIUM"

        else:

            confidence = "LOW"

        return {
            "finding": (
                f"{report['matched_keys']} shared keys found. "
                f"{report['safe_matches']} are safe matches. "
                f"{report['mismatched_records']} have field "
                f"differences. "
                f"{report['unresolved_records']} are unresolved. "
                f"{report['missing_from_a']} are missing from A "
                f"and {report['missing_from_b']} are missing from B."
            ),
            "confidence": confidence,
            "solution": solution,
            "action": (
                "Investigate the evidence, determine record "
                "identity and authoritative values, then make "
                "only authorized corrections."
            ),
            "verification": (
                "Run reconciliation again and confirm that "
                "unsafe or unresolved records are cleared."
            ),
        }

    # -------------------------------------------------
    # SHOW REPORT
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
                "No reconciliation report available."
            )

            return

        print(
            "\n===== XYFUSS RECONCILIATION ====="
        )

        print(
            "Source A:",
            report["source_a"]
        )

        print(
            "Source B:",
            report["source_b"]
        )

        print(
            "Matching key:",
            report["matching_key"]
        )

        print(
            "Overall status:",
            report["overall_status"]
        )

        print(
            "\nMatched keys:",
            report["matched_keys"]
        )

        print(
            "Safe matches:",
            report["safe_matches"]
        )

        print(
            "Mismatched records:",
            report["mismatched_records"]
        )

        print(
            "Unresolved records:",
            report["unresolved_records"]
        )

        print(
            "Missing from A:",
            report["missing_from_a"]
        )

        print(
            "Missing from B:",
            report["missing_from_b"]
        )

        print(
            "Duplicate keys:",
            report["duplicate_keys"]
        )

        print(
            "Empty keys:",
            report["empty_keys"]
        )

        print(
            "\n===== XYFUSS ANSWER ====="
        )

        answer = report[
            "answer"
        ]

        print(
            "\nFINDING:"
        )

        print(
            answer["finding"]
        )

        print(
            "\nCONFIDENCE:"
        )

        print(
            answer["confidence"]
        )

        print(
            "\nSOLUTION:"
        )

        print(
            answer["solution"]
        )

        print(
            "\nACTION:"
        )

        print(
            answer["action"]
        )

        print(
            "\nVERIFICATION:"
        )

        print(
            answer["verification"]
        )

        if report[
            "issues"
        ]:

            print(
                "\n===== DETAILED ISSUES ====="
            )

            for number, issue in enumerate(
                report["issues"],
                start=1
            ):

                print(
                    f"\n[{number}] "
                    f"{issue['severity']} — "
                    f"{issue['issue_type']}"
                )

                print(
                    "Key:",
                    issue["key"]
                )

                print(
                    "FACT:"
                )

                print(
                    issue["fact"]
                )

                print(
                    "EVIDENCE CONFIDENCE:",
                    issue[
                        "evidence_confidence"
                    ]
                )

                print(
                    "CAUSE STATUS:",
                    issue[
                        "cause_analysis"
                    ]["status"]
                )

                print(
                    "CAUSE CONFIDENCE:",
                    issue[
                        "cause_analysis"
                    ]["confidence"]
                )

                print(
                    "POSSIBLE CAUSES:"
                )

                for cause in (
                    issue[
                        "cause_analysis"
                    ]["possibilities"]
                ):

                    print(
                        f"  - {cause}"
                    )

                print(
                    "NEXT EVIDENCE:"
                )

                for item in (
                    issue[
                        "next_evidence"
                    ]
                ):

                    print(
                        f"  - {item}"
                    )

                print(
                    "SOLUTION:"
                )

                print(
                    "  ",
                    issue[
                        "solution"
                    ]["solution"]
                )

                print(
                    "ACTION PLAN:"
                )

                for action in (
                    issue[
                        "solution"
                    ]["actions"]
                ):

                    print(
                        f"  - {action}"
                    )

                print(
                    "VERIFICATION:"
                )

                print(
                    "  ",
                    issue[
                        "solution"
                    ]["verification"]
                )
