"""HTTP-level tests for the private owner development boundary."""
import json
import subprocess
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from core.authentication import AuthenticationService
from core.authorization_policy import AuthorizationPolicy
from core.central_agent_mode import CentralAgentModeController
from core.change_proposal_manager import ChangeProposalManager


class FakeAuditLog:
    def record(self, event, category="system", data=None):
        return None


class FakeRepositoryAnalyzer:
    def analyze(self, repository, branch=None):
        return {
            "repository": repository,
            "branch": branch or "main",
            "commit_sha": "a" * 40,
            "analysis": {
                "project": {"name": "fixture"},
                "scan": {"status": "complete"},
                "architecture": {"core": ["core/example.py"]},
                "dependencies": {},
                "entry_points": ["xyfuss.py"],
                "investigation_priorities": [],
            },
            "coverage": {
                "downloaded_files": 1,
                "downloaded_bytes": 10,
                "skipped_files": [],
                "read_failures": [],
            },
            "read_only": True,
            "code_executed": False,
            "snapshot_lifecycle": "temporary",
        }


class FakeKernel:
    def __init__(self, services):
        self.services = services

    def get_service(self, name):
        return self.services.get(name)


class TestOwnerDevelopmentEndpoints(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name) / "repository"
        self.root.mkdir()
        (self.root / "core").mkdir()
        self.sample = self.root / "core" / "sample.py"
        self.sample.write_text("VALUE = 1\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "XYFUSS Test"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "xyfuss-test@example.invalid"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "core/sample.py"], cwd=self.root, check=True)
        subprocess.run([
            "git", "commit", "-q", "-m", "test fixture",
            "-m", "Co-authored-by: copilot-swe-agent[bot] <198982749+Copilot@users.noreply.github.com>",
        ], cwd=self.root, check=True)
        self.base_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

        self.audit = FakeAuditLog()
        self.authentication = AuthenticationService(
            file_path=str(Path(self.temp_dir.name) / "authentication.json"),
            audit_log=self.audit,
        )
        self.authentication.setup("owner@example.invalid", "test-owner-password")
        self.policy = AuthorizationPolicy(audit_log=self.audit)
        self.mode = CentralAgentModeController(audit_log=self.audit)
        self.manager = ChangeProposalManager(
            repository_root=self.root,
            audit_log=self.audit,
        )
        self.kernel = FakeKernel({
            "authentication": self.authentication,
            "authorization_policy": self.policy,
            "central_agent_mode": self.mode,
            "change_proposal_manager": self.manager,
            "remote_repository_analyzer": FakeRepositoryAnalyzer(),
        })

        from backend import web_server
        self.web_server = web_server
        self.kernel_patch = patch.object(web_server, "WEB_KERNEL", self.kernel)
        self.kernel_patch.start()
        self.rate_limit_patch = patch.object(
            web_server.XyfussOnlineHandler,
            "_check_rate_limit",
            return_value=(True, None),
        )
        self.rate_limit_patch.start()
        self.server = web_server.ThreadingHTTPServer(
            ("127.0.0.1", 0),
            web_server.XyfussOnlineHandler,
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.authentication.logout()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.rate_limit_patch.stop()
        self.kernel_patch.stop()
        self.temp_dir.cleanup()

    def request(self, path, payload, session_id=None):
        connection = HTTPConnection(self.host, self.port, timeout=10)
        headers = {"Content-Type": "application/json"}
        if session_id:
            headers["X-Xyfuss-Session"] = session_id
        connection.request("POST", path, body=json.dumps(payload), headers=headers)
        response = connection.getresponse()
        body = response.read().decode("utf-8")
        result = json.loads(body)
        headers_out = {key.lower(): value for key, value in response.getheaders()}
        status = response.status
        connection.close()
        return status, result, headers_out

    def owner_session(self):
        self.assertTrue(
            self.authentication.login(
                "owner@example.invalid",
                "test-owner-password",
            )
        )
        return self.authentication.session_id

    def test_owner_routes_reject_missing_session(self):
        status, _, headers = self.request(
            "/api/owner/change-proposals/prepare",
            {"base_commit": self.base_commit, "reason": "unauthenticated", "changes": []},
        )
        self.assertEqual(status, 401)
        self.assertEqual(headers.get("cache-control"), "no-store")

        status, _, _ = self.request(
            "/api/owner/repository/understand",
            {"repository": "example/public-repo", "branch": "main"},
        )
        self.assertEqual(status, 401)

    def test_repository_understanding_is_owner_authenticated_and_read_only(self):
        session_id = self.owner_session()
        status, body, headers = self.request(
            "/api/owner/repository/understand",
            {"repository": "example/public-repo", "branch": "main"},
            session_id,
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "analysis_completed")
        self.assertTrue(body["read_only"])
        self.assertFalse(body["code_executed"])
        self.assertEqual(headers.get("cache-control"), "no-store")

    def test_change_proposal_requires_separate_exact_approval_and_never_commits(self):
        session_id = self.owner_session()
        original_head = self.base_commit
        status, prepared_body, headers = self.request(
            "/api/owner/change-proposals/prepare",
            {
                "base_commit": self.base_commit,
                "reason": "Test an owner-approved local source change.",
                "changes": [{"path": "core/sample.py", "new_content": "VALUE = 2\n"}],
                "evidence": ["Synthetic test fixture."],
                "risks": ["Test-only source mutation."],
                "tests": ["Run this endpoint test."],
                "rollback": "Restore the verified private backup.",
            },
            session_id,
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("cache-control"), "no-store")
        proposal = prepared_body["proposal"]
        self.assertEqual(proposal["status"], "prepared")
        self.assertEqual(self.sample.read_text(encoding="utf-8"), "VALUE = 1\n")

        status, _, _ = self.request(
            "/api/owner/change-proposals/apply",
            {
                "proposal_id": proposal["proposal_id"],
                "proposal_hash": proposal["proposal_hash"],
            },
            session_id,
        )
        self.assertEqual(status, 400)
        self.assertEqual(self.sample.read_text(encoding="utf-8"), "VALUE = 1\n")

        status, approved_body, _ = self.request(
            "/api/owner/change-proposals/approve",
            {
                "proposal_id": proposal["proposal_id"],
                "proposal_hash": proposal["proposal_hash"],
                "owner_identity": "attacker-controlled-value",
            },
            session_id,
        )
        self.assertEqual(status, 200)
        approved = approved_body["proposal"]
        self.assertEqual(approved["status"], "approved")

        status, applied_body, _ = self.request(
            "/api/owner/change-proposals/apply",
            {
                "proposal_id": approved["proposal_id"],
                "proposal_hash": approved["proposal_hash"],
            },
            session_id,
        )
        self.assertEqual(status, 200)
        self.assertEqual(applied_body["proposal"]["status"], "applied_locally")
        self.assertEqual(self.sample.read_text(encoding="utf-8"), "VALUE = 2\n")
        current_head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        self.assertEqual(current_head, original_head)


if __name__ == "__main__":
    unittest.main()
