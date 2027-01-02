"""Official-data profiling and training pipeline for the PetFinder challenge."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
import shutil
import stat
import tempfile
from zipfile import ZipFile, is_zipfile


MAX_ARCHIVE_MEMBERS = 200_000
MAX_ARCHIVE_MEMBER_BYTES = 20 * 1024**3
MAX_ARCHIVE_TOTAL_BYTES = 50 * 1024**3
MAX_ARCHIVE_COMPRESSION_RATIO = 1_000
DATA_DICTIONARY_HINTS = ("dictionary", "data_description", "readme", "license", "rules")
DOCUMENT_EXTENSIONS = {".csv", ".txt", ".md", ".pdf", ".json", ".xlsx", ".html", ".htm"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest_for_directory(
    directory: Path,
    *,
    provenance: str = "unverified-supplied-files",
) -> dict:
    """Create a file-hash manifest without assuming supplied files are official."""
    if not directory.exists():
        raise FileNotFoundError(f"Official data directory does not exist: {directory}")

    files = []
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.name not in {"dataset_manifest.json"}:
            files.append({
                "path": str(path.relative_to(directory)),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            })

    if not files:
        raise ValueError("No official competition files found")

    return {
        "source": (
            "Kaggle competition petfinder-ai-fur-good"
            if provenance == "kaggle-official"
            else provenance
        ),
        "data_status": "official-kaggle" if provenance == "kaggle-official" else "unverified",
        "synthetic_data_used": (
            None
            if provenance == "kaggle-official"
            else provenance.startswith(("test-", "synthetic-"))
        ),
        "provenance": provenance,
        "files": files,
    }


def profile_csv(path: Path) -> dict:
    import pandas as pd

    frame = pd.read_csv(path)
    missing = frame.isna().sum()
    return {
        "path": str(path),
        "rows": int(len(frame)),
        "columns": int(len(frame.columns)),
        "column_names": list(frame.columns),
        "dtypes": {name: str(dtype) for name, dtype in frame.dtypes.items()},
        "missing_counts": {name: int(count) for name, count in missing.items()},
        "missing_fraction": {
            name: float(count / len(frame)) if len(frame) else 0.0
            for name, count in missing.items()
        },
        "sha256": sha256_file(path),
    }


def profile_official_directory(directory: Path) -> dict:
    directory = directory.resolve()
    manifest = manifest_for_directory(directory, provenance="kaggle-official")
    csv_profiles = []
    for item in manifest["files"]:
        path = directory / item["path"]
        if path.suffix.lower() == ".csv":
            csv_profiles.append(profile_csv(path))

    return {
        **manifest,
        "csv_profiles": csv_profiles,
    }


def write_manifest(
    directory: Path,
    output: Path,
    *,
    provenance: str = "unverified-supplied-files",
) -> dict:
    if provenance == "kaggle-official":
        report = profile_official_directory(directory)
    else:
        report = manifest_for_directory(directory, provenance=provenance)
        csv_profiles = []
        for item in report["files"]:
            path = directory / item["path"]
            if path.suffix.lower() == ".csv":
                csv_profiles.append(profile_csv(path))
        report["csv_profiles"] = csv_profiles
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def _validated_zip_members(archive: ZipFile) -> list:
    members = [item for item in archive.infolist() if not item.is_dir()]
    if not members:
        raise ValueError("Competition ZIP contains no files")
    if len(members) > MAX_ARCHIVE_MEMBERS:
        raise ValueError(f"Competition ZIP exceeds {MAX_ARCHIVE_MEMBERS} files")

    total_size = 0
    for member in members:
        name = member.filename
        path = Path(name)
        parts = name.split("/")
        if (
            not name
            or "\\" in name
            or path.is_absolute()
            or any(part in {"", ".", ".."} for part in parts)
        ):
            raise ValueError(f"Unsafe ZIP member path: {name!r}")
        if member.flag_bits & 0x1:
            raise ValueError(f"Encrypted ZIP member is not supported: {name}")
        mode = member.external_attr >> 16
        if stat.S_ISLNK(mode):
            raise ValueError(f"Symbolic links are not allowed in competition ZIPs: {name}")
        if member.file_size > MAX_ARCHIVE_MEMBER_BYTES:
            raise ValueError(f"ZIP member exceeds the size limit: {name}")
        total_size += member.file_size
        if total_size > MAX_ARCHIVE_TOTAL_BYTES:
            raise ValueError("Competition ZIP exceeds the total uncompressed size limit")
        if member.file_size and member.compress_size == 0:
            raise ValueError(f"Invalid compressed size for ZIP member: {name}")
        if member.compress_size and member.file_size / member.compress_size > MAX_ARCHIVE_COMPRESSION_RATIO:
            raise ValueError(f"ZIP member exceeds the compression-ratio limit: {name}")

    return members


def ingest_competition_zip(archive_path: Path, output_directory: Path) -> dict:
    """Safely unpack and profile the supplied competition ZIP; do not infer targets."""
    archive_path = archive_path.resolve()
    output_directory = output_directory.resolve()
    if not archive_path.is_file() or not is_zipfile(archive_path):
        raise ValueError(f"Not a readable ZIP archive: {archive_path}")
    if output_directory.exists():
        raise FileExistsError(f"Refusing to overwrite existing output directory: {output_directory}")

    output_directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=f".{output_directory.name}-",
        dir=output_directory.parent,
    ) as temporary:
        staging = Path(temporary) / "extracted"
        staging.mkdir()
        with ZipFile(archive_path) as archive:
            members = _validated_zip_members(archive)
            bad_member = archive.testzip()
            if bad_member is not None:
                raise ValueError(f"ZIP integrity check failed for member: {bad_member}")
            skipped_file_count = 0
            skipped_uncompressed_bytes = 0
            skipped_extensions = Counter()
            for member in members:
                suffix = Path(member.filename).suffix.lower()
                name_hint = Path(member.filename).name.lower()
                is_document = suffix in DOCUMENT_EXTENSIONS
                is_dictionary_candidate = any(hint in name_hint for hint in DATA_DICTIONARY_HINTS)
                if not is_document and not is_dictionary_candidate:
                    skipped_file_count += 1
                    skipped_uncompressed_bytes += member.file_size
                    skipped_extensions[suffix or "[no extension]"] += 1
                    continue
                target = staging.joinpath(*member.filename.split("/"))
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, target.open("xb") as destination:
                    shutil.copyfileobj(source, destination)

        extracted_files = sorted(path for path in staging.rglob("*") if path.is_file())
        csv_files = [path for path in extracted_files if path.suffix.lower() == ".csv"]
        if not csv_files:
            raise ValueError("Competition ZIP must contain at least one CSV dataset")

        profiles = [profile_csv(path) for path in csv_files]
        inventory = [{
            "path": str(path.relative_to(staging)),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        } for path in extracted_files]
        dictionary_files = [
            item["path"] for item in inventory
            if any(hint in Path(item["path"]).name.lower() for hint in DATA_DICTIONARY_HINTS)
        ]
        report = {
            "source": "user-supplied ZIP intended for Kaggle competition petfinder-ai-fur-good",
            "provenance": "user-supplied-competition-zip-not-independently-verified",
            "data_status": "archive-ingested-awaiting-official-file-and-rules-verification",
            "synthetic_data_used": None,
            "official_model_evaluation": "pending-official-data-and-data-dictionary-review",
            "archive": {
                "filename": archive_path.name,
                "bytes": archive_path.stat().st_size,
                "sha256": sha256_file(archive_path),
                "member_count": len(members),
            },
            "files": inventory,
            "skipped_files": {
                "count": skipped_file_count,
                "uncompressed_bytes": skipped_uncompressed_bytes,
                "extensions": dict(sorted(skipped_extensions.items())),
                "reason": "non-tabular, non-document files were not extracted",
            },
            "csv_profiles": profiles,
            "data_dictionary_candidates": dictionary_files,
            "data_dictionary_found_by_name": bool(dictionary_files),
        }
        (staging / "dataset_manifest.json").write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
        )
        staging.rename(output_directory)

    return report


def train_pawpularity_csv(
    csv_path: Path,
    test_size: float = 0.2,
    random_state: int = 42,
    *,
    provenance: str = "user-supplied-pawpularity-dataset-not-independently-verified",
    error_examples: int = 10,
) -> dict:
    """Train a separate Pawpularity score regressor and compare it with a mean baseline."""
    import numpy as np
    import pandas as pd
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.impute import SimpleImputer
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline

    frame = pd.read_csv(csv_path)
    target = "Pawpularity"
    if target not in frame.columns:
        raise ValueError(f"Required Pawpularity target column not found: {target}")
    if frame.empty:
        raise ValueError("Pawpularity CSV contains no rows")
    if frame[target].isna().any():
        raise ValueError("Pawpularity target contains missing values")
    if not 0 < test_size < 1:
        raise ValueError("test_size must be greater than 0 and less than 1")
    if error_examples < 0:
        raise ValueError("error_examples cannot be negative")

    y = pd.to_numeric(frame[target], errors="raise")
    identifier_columns = {
        column for column in frame.columns if str(column).casefold() == "id"
    }
    excluded = {target, *identifier_columns}
    feature_columns = [column for column in frame.columns if column not in excluded]
    X = frame[feature_columns].select_dtypes(include=["number", "bool"])
    if X.empty:
        raise ValueError("No numeric Pawpularity metadata features remain after excluding IDs")
    if len(frame) < 5:
        raise ValueError("At least five rows are required for held-out validation")

    X_train, X_valid, y_train, y_valid = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
    )
    if len(y_train) < 2 or len(y_valid) < 2:
        raise ValueError("The split must contain at least two training and two validation rows")
    baseline_prediction = np.full(len(y_valid), float(y_train.mean()))
    model = make_pipeline(
        SimpleImputer(strategy="median"),
        RandomForestRegressor(
            n_estimators=400,
            min_samples_leaf=2,
            random_state=random_state,
            n_jobs=-1,
        ),
    )
    model.fit(X_train, y_train)
    prediction = model.predict(X_valid)

    def regression_metrics(actual, predicted) -> dict:
        return {
            "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
            "mae": float(mean_absolute_error(actual, predicted)),
            "r2": float(r2_score(actual, predicted)),
        }

    errors = pd.DataFrame({
        "row_index": X_valid.index.astype(int),
        "actual_pawpularity": y_valid.to_numpy(dtype=float),
        "predicted_pawpularity": np.asarray(prediction, dtype=float),
    })
    errors["absolute_error"] = (
        errors["actual_pawpularity"] - errors["predicted_pawpularity"]
    ).abs()
    if "Id" in frame.columns:
        errors.insert(1, "Id", frame.loc[X_valid.index, "Id"].astype(str).to_numpy())
    hardest = errors.sort_values("absolute_error", ascending=False).head(error_examples)

    return {
        "dataset": "PetFinder Pawpularity Score",
        "dataset_role": "external image-appeal proxy; not AI Fur Good official target data",
        "source_url": "https://www.kaggle.com/competitions/petfinder-pawpularity-score",
        "provenance": provenance,
        "official_ai_fur_good_data": False,
        "target": target,
        "features": list(X.columns),
        "ignored_non_numeric_columns": [
            column for column in feature_columns if column not in X.columns
        ],
        "numeric_features_used": list(X.columns),
        "excluded_identifier_columns": sorted(identifier_columns),
        "rows": int(len(frame)),
        "train_rows": int(len(X_train)),
        "validation_rows": int(len(X_valid)),
        "validation_fraction": float(test_size),
        "random_state": int(random_state),
        "target_distribution": {
            "min": float(y.min()),
            "max": float(y.max()),
            "mean": float(y.mean()),
            "std": float(y.std(ddof=1)),
        },
        "baseline_mean_train_target": regression_metrics(y_valid, baseline_prediction),
        "random_forest": regression_metrics(y_valid, prediction),
        "error_analysis": {
            "largest_absolute_errors": hardest.to_dict(orient="records"),
            "interpretation": (
                "Inspect high-error examples for unusual image metadata and target values. "
                "This validation tests prediction of Pawpularity score only, not donations, "
                "fundraising outcomes, or adoption outcomes."
            ),
        },
        "csv_sha256": sha256_file(csv_path),
        "evaluation_status": (
            "test-fixture-only"
            if provenance.startswith("test-")
            else "measured-on-supplied-csv-source-not-independently-verified"
        ),
    }


def train_official_csv(
    csv_path: Path,
    target: str,
    test_size: float = 0.2,
    random_state: int = 42,
    *,
    provenance: str = "unverified-supplied-files",
) -> dict:
    """Train a leakage-aware baseline and random forest on explicitly supplied official data."""
    import pandas as pd
    from sklearn.compose import ColumnTransformer
    from sklearn.dummy import DummyClassifier
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder

    frame = pd.read_csv(csv_path)
    if target not in frame.columns:
        raise ValueError(f"Target column not found: {target}")
    if target == "":
        raise ValueError("Target column is required")

    y = frame[target]
    X = frame.drop(columns=[target])
    if y.isna().any():
        raise ValueError("Target contains missing values")

    split = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y if y.nunique() > 1 else None,
    )
    X_train, X_test, y_train, y_test = split

    numeric = X.select_dtypes(include=["number"]).columns.tolist()
    categorical = [name for name in X.columns if name not in numeric]
    numeric_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
    ])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipe, numeric),
        ("categorical", categorical_pipe, categorical),
    ])

    baseline = Pipeline([
        ("preprocessor", preprocessor),
        ("model", DummyClassifier(strategy="most_frequent")),
    ])
    baseline.fit(X_train, y_train)
    baseline_prediction = baseline.predict(X_test)

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("model", RandomForestClassifier(
            n_estimators=300,
            random_state=random_state,
            class_weight="balanced",
            n_jobs=-1,
        )),
    ])
    model.fit(X_train, y_train)
    prediction = model.predict(X_test)

    def classify_metrics(prediction) -> dict:
        metrics = {
            "accuracy": float(accuracy_score(y_test, prediction)),
            "balanced_accuracy": float(balanced_accuracy_score(y_test, prediction)),
            "macro_f1": float(f1_score(y_test, prediction, average="macro")),
        }
        if hasattr(model, "predict_proba") and y.nunique() == 2:
            positive = model.predict_proba(X_test)[:, 1]
            metrics["roc_auc"] = float(roc_auc_score(y_test, positive))
        return metrics

    return {
        "official_csv": str(csv_path.resolve()),
        "source_sha256": sha256_file(csv_path),
        "provenance": provenance,
        "official_kaggle_data": provenance == "kaggle-official",
        "target": target,
        "rows": int(len(frame)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "baseline": classify_metrics(baseline_prediction),
        "random_forest": classify_metrics(prediction),
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--target")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--ingest-zip", type=Path)
    parser.add_argument("--extract-to", type=Path)
    parser.add_argument("--train-pawpularity", type=Path)
    parser.add_argument(
        "--provenance",
        default="unverified-supplied-files",
        help="Explicit provenance label; use kaggle-official only after dataset verification",
    )
    args = parser.parse_args()

    if args.train_pawpularity:
        result = train_pawpularity_csv(
            args.train_pawpularity,
            provenance=args.provenance,
        )
        if args.output is None:
            parser.error("--output is required with --train-pawpularity")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
    elif args.ingest_zip and args.extract_to:
        result = ingest_competition_zip(args.ingest_zip, args.extract_to)
        print(json.dumps(result, indent=2))
    elif args.manifest:
        if args.data is None:
            parser.error("--data is required with --manifest")
        result = write_manifest(
            args.data,
            args.manifest,
            provenance=args.provenance,
        )
        print(json.dumps(result, indent=2))
    elif args.csv and args.target and args.output:
        result = train_official_csv(
            args.csv,
            args.target,
            provenance=args.provenance,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
    else:
        parser.error(
            "Use --train-pawpularity with --output, --ingest-zip with --extract-to, "
            "--manifest, or supply "
            "--csv, --target, and --output"
        )
