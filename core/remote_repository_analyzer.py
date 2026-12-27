"""Bounded, read-only analysis of a commit-pinned remote GitHub repository."""
import os
import tempfile
from pathlib import Path


class RemoteRepositoryAnalyzer:
    """Materialise a bounded temporary snapshot and analyse it without execution."""

    MAX_FILES = 120
    MAX_TOTAL_BYTES = 3 * 1024 * 1024

    def __init__(self, repository_reader, repository_intelligence):
        self.repository_reader = repository_reader
        self.repository_intelligence = repository_intelligence

    def analyze(self, repository, branch=None):
        discovery = self.repository_reader.discover(repository, branch=branch)
        selected = discovery["files"][:self.MAX_FILES]
        skipped = list(discovery.get("skipped_files", []))
        downloaded = []
        total_bytes = 0
        failures = []

        with tempfile.TemporaryDirectory(prefix="xyfuss-remote-snapshot-") as temporary_root:
            root = Path(temporary_root).resolve()
            for item in selected:
                path = item.get("path")
                if (
                    not isinstance(path, str)
                    or not path
                    or path.startswith("/")
                    or chr(92) in path
                    or any(part in {"", ".", ".."} for part in path.split("/"))
                ):
                    failures.append({
                        "path": str(path)[:300],
                        "reason": "ValueError",
                        "detail": "Repository path was unsafe and was not materialised.",
                    })
                    continue
                expected_size = item.get("size", 0)
                if not isinstance(expected_size, int) or expected_size < 0:
                    failures.append({
                        "path": path,
                        "reason": "ValueError",
                        "detail": "Repository file size metadata was invalid.",
                    })
                    continue
                if total_bytes + expected_size > self.MAX_TOTAL_BYTES:
                    skipped.append({"path": path, "reason": "snapshot_total_size_limit"})
                    continue
                try:
                    record = self.repository_reader.read_file(
                        discovery["repository"], path, discovery["commit_sha"]
                    )
                    content = record["content"]
                    encoded_size = len(content.encode("utf-8"))
                    if total_bytes + encoded_size > self.MAX_TOTAL_BYTES:
                        skipped.append({"path": path, "reason": "snapshot_total_size_limit"})
                        continue
                    destination = (root / path).resolve()
                    if root not in destination.parents:
                        raise ValueError("Resolved file path escaped the temporary snapshot.")
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_text(content, encoding="utf-8")
                    total_bytes += encoded_size
                    downloaded.append({
                        "path": path,
                        "blob_sha": record.get("blob_sha"),
                        "bytes": encoded_size,
                        "source_url": record.get("source_url"),
                    })
                except Exception as exc:
                    failures.append({
                        "path": path,
                        "reason": type(exc).__name__,
                        "detail": str(exc)[:300],
                    })

            report = self.repository_intelligence.analyze(str(root))

        return {
            "repository": discovery["repository"],
            "branch": discovery["branch"],
            "commit_sha": discovery["commit_sha"],
            "tree_sha": discovery["tree_sha"],
            "analysis": report,
            "coverage": {
                "discovered_safe_files": len(discovery["files"]),
                "selected_for_snapshot": len(selected),
                "downloaded_files": len(downloaded),
                "downloaded_bytes": total_bytes,
                "skipped_files": skipped,
                "read_failures": failures,
                "tree_truncated": discovery.get("truncated", False),
                "file_limit_reached": len(discovery["files"]) > self.MAX_FILES,
                "snapshot_size_limit_applied": bool(skipped and any(
                    item.get("reason") == "snapshot_total_size_limit" for item in skipped
                )),
            },
            "source_files": downloaded,
            "read_only": True,
            "code_executed": False,
            "snapshot_lifecycle": "temporary_directory_removed_after_analysis",
        }
