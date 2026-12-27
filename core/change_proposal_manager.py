"""Owner-controlled, hash-bound change proposals for Xyfuss.

Proposal creation stores metadata only. Repository files are changed only after an
explicit owner approval bound to the exact proposal hash and base file hashes.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import subprocess
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4


class ChangeProposalError(RuntimeError):
    """A proposal is invalid, stale, or not authorized for the requested action."""


class ChangeProposalManager:
    MAX_FILES = 20
    MAX_FILE_BYTES = 256 * 1024
    MAX_TOTAL_BYTES = 1024 * 1024
    ALLOWED_SUFFIXES = {".py", ".js", ".mjs", ".json", ".md", ".toml", ".yaml", ".yml", ".css", ".html", ".txt"}
    BLOCKED_PARTS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".env", ".xyfuss"}
    SECRET_PATTERN = re.compile(r"(-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,})")

    def __init__(self, repository_root, storage_dir=None, audit_log=None, current_commit_reader=None):
        self.root = Path(repository_root).resolve()
        storage_path = Path(storage_dir or (self.root / ".xyfuss" / "change_proposals")).absolute()
        # Reject symlinks before normalizing the path; resolving first would
        # conceal a link that redirects owner proposal data outside this folder.
        for ancestor in (storage_path, *storage_path.parents):
            if ancestor.exists() and ancestor.is_symlink():
                raise ChangeProposalError("Proposal storage path cannot contain symbolic links.")
        self.storage = storage_path
        self.audit_log = audit_log
        self.current_commit_reader = current_commit_reader or self._read_git_head
        self._lock = RLock()

    def _audit(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(event, category="change_proposal", data=data)

    def _read_git_head(self):
        """Read the checked-out commit using fixed, read-only Git arguments."""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=str(self.root),
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
        except (OSError, subprocess.SubprocessError):
            raise ChangeProposalError("The local repository commit could not be verified.")
        commit = result.stdout.strip()
        if not re.fullmatch(r"[0-9a-fA-F]{40,64}", commit):
            raise ChangeProposalError("The local repository returned an invalid commit identifier.")
        return commit

    @staticmethod
    def _sha(text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @classmethod
    def _proposal_content_digest(cls, record):
        """Hash the proposal's immutable content independently of approval state."""
        lifecycle_fields = {
            "proposal_hash", "content_hash", "status", "approved_by",
            "approved_at", "approved_content_hash", "approval_hash",
            "applied_at", "applied_by",
        }
        content = {key: value for key, value in record.items() if key not in lifecycle_fields}
        return cls._sha(json.dumps(
            content, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ))

    @classmethod
    def _proposal_digest(cls, record):
        """Hash proposal content and lifecycle state, excluding only the hash field."""
        immutable = {
            key: value for key, value in record.items()
            if key != "proposal_hash"
        }
        return cls._sha(json.dumps(
            immutable, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ))

    def _validate_proposal_integrity(self, record, expected_hash):
        """Reject altered persisted proposal content before approval or application."""
        if not isinstance(record, dict) or not isinstance(record.get("changes"), list):
            raise ChangeProposalError("Proposal record is malformed.")
        if not isinstance(expected_hash, str) or not expected_hash:
            raise ChangeProposalError("Expected proposal hash is required.")
        if record.get("content_hash") != self._proposal_content_digest(record):
            raise ChangeProposalError("Stored proposal content does not match its content hash.")
        if self._proposal_digest(record) != expected_hash or record.get("proposal_hash") != expected_hash:
            raise ChangeProposalError("Stored proposal content no longer matches its approved hash.")
        if not record["changes"] or len(record["changes"]) > self.MAX_FILES:
            raise ChangeProposalError("Proposal change list is invalid.")
        seen = set()
        for item in record["changes"]:
            if not isinstance(item, dict):
                raise ChangeProposalError("Proposal change entry is malformed.")
            relative = item.get("path")
            self._safe_path(relative)
            if relative in seen:
                raise ChangeProposalError("Proposal contains duplicate file paths.")
            seen.add(relative)
            old = item.get("old_content")
            new = item.get("new_content")
            if not isinstance(old, str) or not isinstance(new, str):
                raise ChangeProposalError("Proposal file contents are malformed.")
            if self._sha(old) != item.get("before_sha256"):
                raise ChangeProposalError("Stored original file content does not match its hash.")
            if len(old.encode("utf-8")) > self.MAX_FILE_BYTES or len(new.encode("utf-8")) > self.MAX_FILE_BYTES:
                raise ChangeProposalError("Stored proposal content exceeds the file size limit.")
            if self.SECRET_PATTERN.search(new):
                raise ChangeProposalError("Potential secret material detected in stored proposal.")
            if self._sha(new) != item.get("after_sha256"):
                raise ChangeProposalError("Stored proposed file content does not match its hash.")
            expected_diff = "".join(difflib.unified_diff(
                old.splitlines(True), new.splitlines(True),
                fromfile="a/" + relative, tofile="b/" + relative,
            ))
            if item.get("diff") != expected_diff:
                raise ChangeProposalError("Stored proposal diff does not match its proposed file content.")

    def _safe_path(self, relative):
        if not isinstance(relative, str) or not relative or len(relative) > 240:
            raise ChangeProposalError("Invalid repository path.")
        candidate = Path(relative)
        if candidate.is_absolute() or any(part in ("", ".", "..") for part in candidate.parts):
            raise ChangeProposalError("Path traversal is not allowed.")
        if any(part.lower() in self.BLOCKED_PARTS for part in candidate.parts):
            raise ChangeProposalError("Protected paths cannot be changed.")
        if candidate.suffix.lower() not in self.ALLOWED_SUFFIXES:
            raise ChangeProposalError("This file type is not eligible for proposals.")
        target = self.root / candidate
        current = self.root
        for part in candidate.parts:
            current = current / part
            if current.is_symlink():
                raise ChangeProposalError("Symbolic links are not eligible for proposals.")
        resolved = target.resolve()
        if self.root not in resolved.parents:
            raise ChangeProposalError("Path escapes the repository.")
        return target

    def _load(self, proposal_id):
        if not isinstance(proposal_id, str) or not re.fullmatch(r"[0-9a-f]{32}", proposal_id):
            raise ChangeProposalError("Unknown proposal.")
        if self.storage.is_symlink():
            raise ChangeProposalError("Proposal storage cannot be a symbolic link.")
        path = self.storage / (proposal_id + ".json")
        if path.is_symlink() or not path.is_file():
            raise ChangeProposalError("Unknown proposal.")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raise ChangeProposalError("Proposal record is unavailable.")
        return path, data

    def _persist(self, proposal_id, data):
        self.storage.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.storage.is_symlink():
            raise ChangeProposalError("Proposal storage cannot be a symbolic link.")
        if os.name == "posix":
            os.chmod(self.storage, 0o700)
        fd, temp_name = tempfile.mkstemp(prefix=".proposal-", dir=str(self.storage))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.storage / (proposal_id + ".json"))
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def prepare(self, changes, base_commit, reason, evidence=None, risks=None, tests=None, rollback=None):
        """Prepare a diff and durable record; never writes repository source files."""
        if not isinstance(changes, list) or not changes or len(changes) > self.MAX_FILES:
            raise ChangeProposalError("A proposal must contain between 1 and 20 file changes.")
        if not isinstance(base_commit, str) or not base_commit or len(base_commit) > 80:
            raise ChangeProposalError("A repository base commit is required.")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
            raise ChangeProposalError("A concise reason is required.")
        prepared, total = [], 0
        seen = set()
        for item in changes:
            if not isinstance(item, dict) or set(item) - {"path", "new_content"}:
                raise ChangeProposalError("Each change must contain only path and new_content.")
            path = self._safe_path(item.get("path"))
            relative = path.relative_to(self.root).as_posix()
            if relative in seen:
                raise ChangeProposalError("Duplicate paths are not allowed.")
            seen.add(relative)
            if not path.is_file() or path.stat().st_size > self.MAX_FILE_BYTES:
                raise ChangeProposalError("Only existing bounded text files can be changed.")
            try:
                old = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                raise ChangeProposalError("Binary or unreadable files are not eligible.")
            new = item.get("new_content")
            if not isinstance(new, str) or len(new.encode("utf-8")) > self.MAX_FILE_BYTES:
                raise ChangeProposalError("Proposed content must be bounded UTF-8 text.")
            if self.SECRET_PATTERN.search(new):
                raise ChangeProposalError("Potential secret material detected; proposal rejected.")
            total += len(new.encode("utf-8"))
            if total > self.MAX_TOTAL_BYTES:
                raise ChangeProposalError("Proposal exceeds the total size limit.")
            prepared.append({
                "path": relative,
                "before_sha256": self._sha(old),
                "after_sha256": self._sha(new),
                "old_content": old,
                "new_content": new,
                "diff": "".join(difflib.unified_diff(
                    old.splitlines(True), new.splitlines(True),
                    fromfile="a/" + relative, tofile="b/" + relative,
                )),
            })
        proposal_id = uuid4().hex
        record = {
            "proposal_id": proposal_id,
            "status": "prepared",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "base_commit": base_commit,
            "reason": reason.strip(),
            "evidence": evidence if isinstance(evidence, list) else [],
            "risks": risks if isinstance(risks, list) else [],
            "tests_to_run": tests if isinstance(tests, list) else [],
            "rollback_plan": rollback if isinstance(rollback, str) else "Restore the verified pre-change backups for every affected file.",
            "changes": prepared,
        }
        record["content_hash"] = self._proposal_content_digest(record)
        record["proposal_hash"] = self._proposal_digest(record)
        with self._lock:
            self._persist(proposal_id, record)
        self._audit("proposal_prepared", {"proposal_id": proposal_id, "proposal_hash": record["proposal_hash"], "files": sorted(seen), "base_commit": base_commit})
        return self.public_record(record)

    @staticmethod
    def public_record(record):
        return {key: value for key, value in record.items() if key not in {"changes"} } | {
            "changes": [{"path": item["path"], "before_sha256": item["before_sha256"], "after_sha256": item["after_sha256"], "diff": item["diff"]} for item in record["changes"]]
        }

    def approve(self, proposal_id, expected_hash, owner_identity):
        if not isinstance(owner_identity, str) or not owner_identity.strip():
            raise ChangeProposalError("Authenticated owner identity is required.")
        with self._lock:
            path, record = self._load(proposal_id)
            self._validate_proposal_integrity(record, expected_hash)
            if record.get("status") != "prepared":
                raise ChangeProposalError("Proposal is not awaiting approval.")
            record["status"] = "approved"
            record["approved_by"] = owner_identity[:160]
            record["approved_at"] = datetime.now(timezone.utc).isoformat()
            # Preserve the pre-approval digest as the approval subject. The
            # lifecycle digest changes after approval, so it cannot itself be
            # the stable input to the approval binding.
            record["approved_content_hash"] = record["proposal_hash"]
            record["approval_hash"] = self._sha(record["approved_content_hash"] + "|" + owner_identity)
            # Bind the approval identity and state into the hash returned to the owner.
            record["proposal_hash"] = self._proposal_digest(record)
            self._persist(proposal_id, record)
        self._audit("proposal_approved", {"proposal_id": proposal_id, "proposal_hash": record["proposal_hash"], "owner": owner_identity[:160]})
        return self.public_record(record)

    def apply(self, proposal_id, expected_hash, current_commit, owner_identity):
        """Apply only an approved, unchanged proposal; rollback all files on write failure."""
        if not isinstance(owner_identity, str) or not owner_identity.strip():
            raise ChangeProposalError("Authenticated owner identity is required.")
        with self._lock:
            _, record = self._load(proposal_id)
            self._validate_proposal_integrity(record, expected_hash)
            if record.get("status") != "approved":
                raise ChangeProposalError("Explicit approval for this exact proposal is required.")
            actual_commit = self.current_commit_reader()
            if record.get("base_commit") != current_commit or actual_commit != current_commit:
                raise ChangeProposalError("Repository base commit changed or could not be verified; prepare a fresh proposal.")
            if (
                record.get("approved_by") != owner_identity
                or record.get("approved_content_hash") != record.get("content_hash")
                or record.get("approval_hash") != self._sha(
                    str(record.get("approved_content_hash") or "") + "|" + owner_identity
                )
            ):
                raise ChangeProposalError("Approval identity does not match the authenticated owner.")
            targets, backups, file_modes = [], {}, {}
            for item in record["changes"]:
                target = self._safe_path(item["path"])
                if not target.is_file():
                    raise ChangeProposalError("A target file is missing; proposal is stale.")
                current = target.read_text(encoding="utf-8")
                if self._sha(current) != item["before_sha256"]:
                    raise ChangeProposalError("A target file changed; proposal is stale.")
                targets.append((target, item["new_content"]))
                backups[target] = current
                file_modes[target] = stat.S_IMODE(target.stat().st_mode)
            backup_root = self.storage / "backups"
            backup_dir = backup_root / proposal_id
            if backup_root.is_symlink() or backup_dir.is_symlink():
                raise ChangeProposalError("Proposal backup storage cannot be a symbolic link.")
            backup_root.mkdir(parents=True, exist_ok=True, mode=0o700)
            backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
            if os.name == "posix":
                os.chmod(backup_root, 0o700)
                os.chmod(backup_dir, 0o700)
            if self.storage.resolve() not in backup_dir.resolve().parents:
                raise ChangeProposalError("Proposal backup storage escapes its configured directory.")
            for target, old in backups.items():
                relative = target.relative_to(self.root).as_posix()
                backup_name = self._sha(relative) + ".bak"
                backup_path = backup_dir / backup_name
                # Backups may contain private source data or credentials that
                # predate the proposal scanner. Create them exclusively at 0600.
                descriptor = os.open(
                    str(backup_path),
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                    0o600,
                )
                with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                    handle.write(old)
                    handle.flush()
                    os.fsync(handle.fileno())
            written = []
            try:
                for target, new in targets:
                    expected = next(item["before_sha256"] for item in record["changes"] if (self.root / item["path"]) == target)
                    if not target.is_file() or self._sha(target.read_text(encoding="utf-8")) != expected:
                        raise ChangeProposalError("A target file changed during application; proposal is stale.")
                    fd, temp_name = tempfile.mkstemp(prefix=".xyfuss-change-", dir=str(target.parent))
                    try:
                        with os.fdopen(fd, "w", encoding="utf-8") as handle:
                            handle.write(new)
                            handle.flush()
                            os.fsync(handle.fileno())
                        if os.name == "posix":
                            os.chmod(temp_name, file_modes[target])
                        os.replace(temp_name, target)
                        written.append(target)
                    finally:
                        if os.path.exists(temp_name):
                            os.unlink(temp_name)
            except Exception:
                for target in reversed(written):
                    fd, temp_name = tempfile.mkstemp(prefix=".xyfuss-rollback-", dir=str(target.parent))
                    try:
                        with os.fdopen(fd, "w", encoding="utf-8") as handle:
                            handle.write(backups[target])
                            handle.flush()
                            os.fsync(handle.fileno())
                        if os.name == "posix":
                            os.chmod(temp_name, file_modes[target])
                        os.replace(temp_name, target)
                    finally:
                        if os.path.exists(temp_name):
                            os.unlink(temp_name)
                raise
            record["status"] = "applied_locally"
            record["applied_at"] = datetime.now(timezone.utc).isoformat()
            record["applied_by"] = owner_identity[:160]
            record["proposal_hash"] = self._proposal_digest(record)
            try:
                self._persist(proposal_id, record)
            except Exception:
                # Do not leave changed source files with an unrecorded outcome.
                for target in reversed(written):
                    fd, temp_name = tempfile.mkstemp(prefix=".xyfuss-rollback-", dir=str(target.parent))
                    try:
                        with os.fdopen(fd, "w", encoding="utf-8") as handle:
                            handle.write(backups[target])
                            handle.flush()
                            os.fsync(handle.fileno())
                        os.replace(temp_name, target)
                    finally:
                        if os.path.exists(temp_name):
                            os.unlink(temp_name)
                raise
        self._audit("proposal_applied_locally", {"proposal_id": proposal_id, "proposal_hash": expected_hash, "owner": owner_identity[:160]})
        return self.public_record(record)
