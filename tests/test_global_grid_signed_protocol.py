import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from core.global_grid.control_plane import GlobalGridError
from core.global_grid.protocol import (
    SQLiteReplayStore, TaskEnvelopeSigner, TaskEnvelopeVerifier,
    load_public_key_b64, public_key_b64,
)


class TestGlobalGridSignedProtocol(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "replay.sqlite3"
        self.private = Ed25519PrivateKey.generate()
        self.signer = TaskEnvelopeSigner(self.private, key_id="grid-key-1", issuer="xyfuss-grid")
        self.verifier = TaskEnvelopeVerifier(
            trusted_keys={"grid-key-1": self.private.public_key()},
            replay_store=SQLiteReplayStore(self.path), node_id="worker-1",
        )
        self.envelope = self.signer.sign_task(
            task_id="task-1", attempt_id="attempt-1", node_id="worker-1",
            action="work.discover", payload={"query": "public opportunities"},
            issued_at=1000, expires_at=1100, nonce="nonce-1",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_signature_is_accepted_once(self):
        body = self.verifier.verify_and_consume(self.envelope, now=1050)
        self.assertEqual(body["task_id"], "task-1")
        with self.assertRaisesRegex(GlobalGridError, "replay"):
            self.verifier.verify_and_consume(self.envelope, now=1051)

    def test_replay_state_survives_verifier_restart(self):
        self.verifier.verify_and_consume(self.envelope, now=1050)
        restarted = TaskEnvelopeVerifier(
            trusted_keys={"grid-key-1": self.private.public_key()},
            replay_store=SQLiteReplayStore(self.path), node_id="worker-1",
        )
        with self.assertRaisesRegex(GlobalGridError, "replay"):
            restarted.verify_and_consume(self.envelope, now=1051)

    def test_tampered_payload_is_rejected(self):
        changed = {"body": dict(self.envelope["body"]), "signature": self.envelope["signature"]}
        changed["body"]["payload"] = {"query": "changed"}
        with self.assertRaisesRegex(GlobalGridError, "signature"):
            self.verifier.verify_and_consume(changed, now=1050)

    def test_wrong_node_is_rejected(self):
        other = TaskEnvelopeVerifier(
            trusted_keys={"grid-key-1": self.private.public_key()},
            replay_store=SQLiteReplayStore(self.path), node_id="worker-2",
        )
        with self.assertRaisesRegex(GlobalGridError, "another node"):
            other.verify_and_consume(self.envelope, now=1050)

    def test_wrong_key_is_rejected(self):
        other_key = Ed25519PrivateKey.generate()
        other = TaskEnvelopeVerifier(
            trusted_keys={"grid-key-1": other_key.public_key()},
            replay_store=SQLiteReplayStore(self.path), node_id="worker-1",
        )
        with self.assertRaisesRegex(GlobalGridError, "signature"):
            other.verify_and_consume(self.envelope, now=1050)

    def test_expired_and_future_envelopes_are_rejected(self):
        with self.assertRaisesRegex(GlobalGridError, "expired"):
            self.verifier.verify_and_consume(self.envelope, now=1100)
        with self.assertRaisesRegex(GlobalGridError, "not yet valid"):
            self.verifier.verify_and_consume(self.envelope, now=900)

    def test_untrusted_public_key_id_is_rejected(self):
        changed = {"body": dict(self.envelope["body"]), "signature": self.envelope["signature"]}
        changed["body"]["key_id"] = "unknown-key"
        with self.assertRaisesRegex(GlobalGridError, "Untrusted"):
            self.verifier.verify_and_consume(changed, now=1050)

    def test_public_key_round_trip(self):
        encoded = public_key_b64(self.private.public_key())
        self.assertEqual(
            load_public_key_b64(encoded).public_bytes_raw(),
            self.private.public_key().public_bytes_raw(),
        )

    def test_malformed_envelope_is_rejected(self):
        with self.assertRaisesRegex(GlobalGridError, "Malformed"):
            self.verifier.verify_and_consume({"body": {}}, now=1050)

    def test_non_string_action_is_rejected_without_type_error(self):
        with self.assertRaisesRegex(GlobalGridError, "allowlisted"):
            self.signer.sign_task(
                task_id="task-x", attempt_id="attempt-x", node_id="worker-1",
                action=[], payload={}, issued_at=1000, expires_at=1100, nonce="nonce-x",
            )

    def test_boolean_protocol_version_is_rejected(self):
        body = dict(self.envelope["body"])
        body["version"] = True
        signature = self.private.sign(__import__("json").dumps(
            body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8"))
        import base64
        forged_shape = {
            "body": body,
            "signature": base64.urlsafe_b64encode(signature).decode("ascii").rstrip("="),
        }
        with self.assertRaisesRegex(GlobalGridError, "protocol version"):
            self.verifier.verify_and_consume(forged_shape, now=1050)

    def test_non_string_signed_action_is_rejected(self):
        body = dict(self.envelope["body"])
        body["action"] = []
        import json
        import base64
        signature = self.private.sign(json.dumps(
            body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8"))
        malformed = {
            "body": body,
            "signature": base64.urlsafe_b64encode(signature).decode("ascii").rstrip("="),
        }
        with self.assertRaisesRegex(GlobalGridError, "allowlisted"):
            self.verifier.verify_and_consume(malformed, now=1050)

    def test_payload_size_is_bounded(self):
        with self.assertRaisesRegex(GlobalGridError, "size limit"):
            self.signer.sign_task(
                task_id="task-big", attempt_id="attempt-big", node_id="worker-1",
                action="work.discover", payload={"data": "x" * 17000},
                issued_at=1000, expires_at=1100, nonce="nonce-big",
            )


if __name__ == "__main__":
    unittest.main()
