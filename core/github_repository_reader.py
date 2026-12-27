"""Read-only, bounded GitHub repository discovery for XYFUSS."""
import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request


class GitHubRepositoryReader:
    """Discover repository metadata and read safe text files without executing code."""

    MAX_TREE_ENTRIES = 5000
    MAX_FILE_BYTES = 256 * 1024
    MAX_RESPONSE_BYTES = 8 * 1024 * 1024
    ALLOWED_SUFFIXES = {
        ".py", ".md", ".rst", ".txt", ".json", ".toml", ".yaml", ".yml",
        ".ini", ".cfg", ".sh", ".bash", ".js", ".ts", ".tsx", ".jsx",
        ".html", ".css", ".sql", ".xml", ".csv",
    }
    BLOCKED_NAMES = {
        ".env", ".env.local", ".env.production", ".npmrc", ".pypirc",
        "id_rsa", "id_ed25519", "credentials", "secrets.json",
    }
    BLOCKED_PARTS = {".git", ".github", "node_modules", "__pycache__",
                     ".venv", "venv", "backups", "backup", "dist", "build"}

    def __init__(self, token=None, opener=None):
        self.token = token or os.environ.get("XYFUSS_GITHUB_TOKEN")
        self.opener = opener or urllib.request.urlopen

    @staticmethod
    def _validate_repository(repository):
        if not isinstance(repository, str) or not re.fullmatch(
            r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository
        ):
            raise ValueError("Repository must use owner/name format.")
        owner, name = repository.split("/", 1)
        if owner in {".", ".."} or name in {".", ".."}:
            raise ValueError("Repository owner and name must be valid path segments.")
        return repository

    def _get_json(self, url):
        headers = {"Accept": "application/vnd.github+json",
                   "User-Agent": "XYFUSS-Repository-Intelligence"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        request = urllib.request.Request(url, headers=headers)
        try:
            with self.opener(request, timeout=20) as response:
                payload = response.read(self.MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise ValueError("GitHub repository resource was not found or is not accessible.") from exc
            if exc.code == 403:
                raise RuntimeError("GitHub access was denied or rate-limited.") from exc
            raise RuntimeError("GitHub request failed with HTTP " + str(exc.code)) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError("GitHub could not be reached: " + str(exc)) from exc
        if len(payload) > self.MAX_RESPONSE_BYTES:
            raise ValueError("GitHub response exceeded the configured size limit.")
        try:
            return json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("GitHub returned an invalid JSON response.") from exc

    @classmethod
    def is_safe_text_path(cls, path):
        if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
            return False
        parts = path.split("/")
        if any(part in {"", ".", ".."} for part in parts):
            return False
        lowered = [part.lower() for part in parts]
        if any(part in cls.BLOCKED_PARTS for part in lowered):
            return False
        if parts[-1].lower() in cls.BLOCKED_NAMES:
            return False
        if parts[-1].lower().startswith(".env"):
            return False
        return os.path.splitext(parts[-1])[1].lower() in cls.ALLOWED_SUFFIXES

    def discover(self, repository, branch=None):
        repository = self._validate_repository(repository)
        metadata = self._get_json("https://api.github.com/repos/" + repository)
        if metadata.get("private") is True:
            raise ValueError("Private repositories are not supported by this public discovery workflow.")
        selected_branch = branch or metadata.get("default_branch")
        if (
            not isinstance(selected_branch, str)
            or not selected_branch
            or selected_branch.startswith("/")
            or selected_branch.endswith("/")
            or any(part in {"", ".", ".."} for part in selected_branch.split("/"))
            or any(char in selected_branch for char in "\\~^:?*[")
        ):
            raise ValueError("A valid repository branch is required.")
        branch_data = self._get_json(
            "https://api.github.com/repos/" + repository + "/branches/" +
            urllib.parse.quote(selected_branch, safe="")
        )
        commit = branch_data.get("commit", {})
        commit_sha = commit.get("sha")
        tree_sha = commit.get("commit", {}).get("tree", {}).get("sha")
        if not commit_sha or not tree_sha:
            raise ValueError("GitHub branch response did not include commit and tree identities.")
        tree = self._get_json(
            "https://api.github.com/repos/" + repository + "/git/trees/" + tree_sha + "?recursive=1"
        )
        entries = tree.get("tree", [])
        if not isinstance(entries, list):
            raise ValueError("GitHub tree response has an unexpected format.")
        safe_files = []
        skipped = []
        for item in entries[:self.MAX_TREE_ENTRIES]:
            path = item.get("path", "")
            if item.get("type") != "blob":
                continue
            if not self.is_safe_text_path(path):
                skipped.append({"path": path, "reason": "excluded_by_repository_read_policy"})
                continue
            size = item.get("size", 0)
            if not isinstance(size, int) or size > self.MAX_FILE_BYTES:
                skipped.append({"path": path, "reason": "file_size_limit"})
                continue
            safe_files.append({"path": path, "sha": item.get("sha"), "size": size})
        return {
            "repository": repository,
            "branch": selected_branch,
            "commit_sha": commit_sha,
            "tree_sha": tree_sha,
            "files": safe_files,
            "skipped_files": skipped,
            "truncated": len(entries) > self.MAX_TREE_ENTRIES or tree.get("truncated") is True,
            "read_only": True,
            "code_executed": False,
        }

    def read_file(self, repository, path, ref):
        repository = self._validate_repository(repository)
        if not self.is_safe_text_path(path):
            raise ValueError("File path is excluded by the repository read policy.")
        if not isinstance(ref, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", ref):
            raise ValueError("File reads require a full commit SHA.")
        url = ("https://api.github.com/repos/" + repository + "/contents/" +
               "/".join(urllib.parse.quote(part, safe="") for part in path.split("/")) +
               "?ref=" + ref)
        result = self._get_json(url)
        if result.get("encoding") != "base64" or not isinstance(result.get("content"), str):
            raise ValueError("GitHub did not return a base64 text file.")
        try:
            raw = base64.b64decode("".join(result["content"].split()), validate=True)
            text = raw.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("Repository file is not valid UTF-8 text.") from exc
        if len(raw) > self.MAX_FILE_BYTES:
            raise ValueError("Repository file exceeded the configured size limit.")
        return {"repository": repository, "path": path, "commit_sha": ref,
                "blob_sha": result.get("sha"), "content": text,
                "source_url": result.get("html_url"), "read_only": True}
