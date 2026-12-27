import base64
import json
import unittest

from core.github_repository_reader import GitHubRepositoryReader


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, limit):
        return self.payload[:limit]


class FakeOpener:
    def __init__(self, responses):
        self.responses = responses
        self.urls = []
    def __call__(self, request, timeout=20):
        self.urls.append(request.full_url)
        for suffix, payload in self.responses.items():
            if request.full_url.endswith(suffix):
                return FakeResponse(payload)
        raise AssertionError("Unexpected URL: " + request.full_url)


class TestGitHubRepositoryReader(unittest.TestCase):
    def test_discover_pins_commit_and_filters_unsafe_paths(self):
        opener = FakeOpener({
            "/repos/acme/xyfuss": {"default_branch": "main"},
            "/branches/main": {"commit": {"sha": "a" * 40, "commit": {"tree": {"sha": "b" * 40}}}},
            "/git/trees/" + "b" * 40 + "?recursive=1": {
                "tree": [
                    {"type": "blob", "path": "core/app.py", "sha": "1" * 40, "size": 100},
                    {"type": "blob", "path": ".env", "sha": "2" * 40, "size": 20},
                    {"type": "blob", "path": "backups/old.py", "sha": "3" * 40, "size": 20},
                    {"type": "blob", "path": "image.png", "sha": "4" * 40, "size": 20},
                ]
            },
        })
        report = GitHubRepositoryReader(opener=opener).discover("acme/xyfuss")
        self.assertEqual(report["commit_sha"], "a" * 40)
        self.assertEqual([item["path"] for item in report["files"]], ["core/app.py"])
        self.assertEqual(len(report["skipped_files"]), 3)
        self.assertTrue(report["read_only"])
        self.assertFalse(report["code_executed"])

    def test_read_file_requires_commit_sha_and_safe_path(self):
        reader = GitHubRepositoryReader(opener=FakeOpener({}))
        with self.assertRaises(ValueError):
            reader.read_file("acme/xyfuss", "../secrets.py", "a" * 40)
        with self.assertRaises(ValueError):
            reader.read_file("acme/xyfuss", "core/app.py", "main")

    def test_read_file_returns_utf8_content_at_pinned_commit(self):
        source = "class Example:\\n    pass\\n"
        encoded = base64.b64encode(source.encode("utf-8")).decode("ascii")
        opener = FakeOpener({
            "?ref=" + "c" * 40: {
                "encoding": "base64", "content": encoded,
                "sha": "d" * 40, "html_url": "https://github.com/acme/xyfuss/blob/main/core/app.py"
            }
        })
        result = GitHubRepositoryReader(opener=opener).read_file(
            "acme/xyfuss", "core/app.py", "c" * 40
        )
        self.assertEqual(result["content"], source)
        self.assertEqual(result["commit_sha"], "c" * 40)
        self.assertEqual(result["blob_sha"], "d" * 40)
        self.assertTrue(result["read_only"])

    def test_rejects_invalid_repository_name(self):
        with self.assertRaises(ValueError):
            GitHubRepositoryReader(opener=FakeOpener({})).discover("https://example.com/acme/xyfuss")

    def test_rejects_dot_path_segments_in_repository_identity(self):
        reader = GitHubRepositoryReader(opener=FakeOpener({}))
        with self.assertRaises(ValueError):
            reader.discover("../repo")

    def test_private_repository_is_rejected_before_branch_or_tree_read(self):
        opener = FakeOpener({
            "/repos/acme/private": {"private": True, "default_branch": "main"},
        })
        with self.assertRaises(ValueError) as context:
            GitHubRepositoryReader(opener=opener).discover("acme/private")
        self.assertIn("Private repositories", str(context.exception))
        self.assertEqual(len(opener.urls), 1)



if __name__ == "__main__":
    unittest.main()