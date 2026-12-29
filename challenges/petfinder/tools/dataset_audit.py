"""Audit permitted local PetFinder challenge data without uploading it.

The audit records file metadata, SHA-256 hashes, CSV headers, row counts,
missingness and duplicate counts. It never contacts PetFinder services and
does not copy source datasets into the repository.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


SUPPORTED_TEXT = {".csv", ".json", ".txt"}
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def profile_csv(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = reader.fieldnames or []
        rows = 0
        missing = Counter()
        duplicates = set()
        duplicate_count = 0
        for row in reader:
            rows += 1
            for name in headers:
                if row.get(name) is None or not str(row.get(name)).strip():
                    missing[name] += 1
            # Hash a canonical row for duplicate detection; no row values
            # are emitted in the report.
            key = json.dumps(row, sort_keys=True, ensure_ascii=False)
            if key in duplicates:
                duplicate_count += 1
            else:
                duplicates.add(key)
    return {
        "headers": headers,
        "rows": rows,
        "missing_by_column": {
            name: missing.get(name, 0) for name in headers
        },
        "duplicate_rows": duplicate_count,
    }


def audit_dataset(root: str | Path) -> dict:
    root = Path(root).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise NotADirectoryError(f"Dataset directory does not exist: {root}")

    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(part in SKIP_DIRS for part in path.parts):
            continue
        record = {
            "relative_path": str(path.relative_to(root)),
            "extension": path.suffix.lower(),
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        if path.suffix.lower() == ".csv":
            try:
                record["csv_profile"] = profile_csv(path)
            except (UnicodeDecodeError, csv.Error, OSError) as exc:
                record["profile_error"] = type(exc).__name__
        elif path.suffix.lower() == ".json":
            try:
                with path.open("r", encoding="utf-8") as stream:
                    data = json.load(stream)
                record["json_top_level_type"] = (
                    "list" if isinstance(data, list)
                    else "object" if isinstance(data, dict)
                    else type(data).__name__
                )
            except (UnicodeDecodeError, json.JSONDecodeError, OSError) as exc:
                record["profile_error"] = type(exc).__name__
        files.append(record)

    return {
        "audit_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset_root_name": root.name,
        "file_count": len(files),
        "total_bytes": sum(item["size_bytes"] for item in files),
        "files": files,
        "safety": {
            "network_access": False,
            "source_files_modified": False,
            "row_values_published": False,
            "images_decoded": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a local, privacy-conscious dataset audit."
    )
    parser.add_argument("dataset_dir", help="Directory containing permitted data")
    parser.add_argument(
        "--output", default="petfinder_dataset_audit.json",
        help="Audit JSON output path (default: petfinder_dataset_audit.json)",
    )
    args = parser.parse_args()
    report = audit_dataset(args.dataset_dir)
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        f"Audited {report['file_count']} files "
        f"({report['total_bytes']} bytes). Report: {output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
