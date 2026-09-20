import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from core.runtime_authorization import RuntimeAuthorization
from core.runtime_path_policy import RuntimePathPolicy


class FakeConfiguration:
    def __init__(self):
        self.settings = {
            "maximum_automatic_work_risk": "low",
            "continuous_runtime_enabled": True,
            "work_execution_enabled": True,
            "automatic_work_execution_enabled": True,
        }

    def get(self, key, default=None):
        return self.settings.get(key, default)


class FakeWorkServiceRegistry:
    def __init__(self):
        self.services = {
            "test_auto_service": {
                "name": "test_auto_service",
                "status": "available",
                "executor": "test_executor",
                "risk_level": "low",
                "autonomy": "automatic",
            }
        }

    def get(self, name):
        return self.services.get(name)


class FakeAuditLog:
    def __init__(self):
        self.records = []

    def record(self, event, category="system", data=None):
        self.records.append(
            {
                "event": event,
                "category": category,
                "data": data,
            }
        )


class TestRuntimeAuthorization(unittest.TestCase):
    def setUp(self):
        self.configuration = FakeConfiguration()
        self.registry = FakeWorkServiceRegistry()
        self.audit_log = FakeAuditLog()

        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "runtime_workspace"
        self.workspace.mkdir()

        self.runtime_path_policy = RuntimePathPolicy(
            workspace_path=self.workspace
        )

        self.authorization = RuntimeAuthorization(
            configuration=self.configuration,
            work_service_registry=self.registry,
            audit_log=self.audit_log,
            runtime_path_policy=self.runtime_path_policy,
        )

        self.input_path = self.workspace / "example.csv"

        self.scope = {
            "opportunity_id": "opp_runtime_001",
            "action": "execute_work",
            "service": "test_auto_service",
            "executor": "test_executor",
            "inputs": {"input_path": str(self.input_path)},
            "risk_level": "low",
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_authorization(self):
        return self.authorization.create(**self.scope)

    def validate(self, token, **overrides):
        scope = dict(self.scope)
        scope.update(overrides)

        return self.authorization.validate(
            token=token,
            opportunity_id=scope["opportunity_id"],
            action=scope["action"],
            service=scope["service"],
            executor=scope["executor"],
            inputs=scope["inputs"],
        )

    def test_filesystem_input_outside_workspace_is_rejected(self):
        outside_path = Path(self.temp_dir.name) / "outside.csv"

        with self.assertRaisesRegex(
            ValueError,
            "Runtime input_path must remain inside the runtime workspace.",
        ):
            self.authorization.create(
                **{
                    **self.scope,
                    "inputs": {"input_path": str(outside_path)},
                }
            )

    def test_filesystem_output_outside_workspace_is_rejected(self):
        outside_path = Path(self.temp_dir.name) / "outside.csv"

        inputs = {
            "input_path": str(self.input_path),
            "output_path": str(outside_path),
        }

        with self.assertRaisesRegex(
            ValueError,
            "Runtime output_path must remain inside the runtime workspace.",
        ):
            self.authorization.create(
                **{
                    **self.scope,
                    "inputs": inputs,
                }
            )

    def test_filesystem_report_outside_workspace_is_rejected(self):
        outside_path = Path(self.temp_dir.name) / "outside.json"

        inputs = {
            "input_path": str(self.input_path),
            "report_path": str(outside_path),
        }

        with self.assertRaisesRegex(
            ValueError,
            "Runtime report_path must remain inside the runtime workspace.",
        ):
            self.authorization.create(
                **{
                    **self.scope,
                    "inputs": inputs,
                }
            )

    def test_filesystem_work_without_path_policy_fails_closed(self):
        authorization = RuntimeAuthorization(
            configuration=self.configuration,
            work_service_registry=self.registry,
            audit_log=self.audit_log,
        )

        with self.assertRaisesRegex(
            ValueError,
            "Runtime path policy is required for filesystem-bound work.",
        ):
            authorization.create(**self.scope)

    def test_invalid_token_is_denied(self):
        result = self.validate("invalid-token")

        self.assertFalse(result["authorized"])
        self.assertEqual(
            result["reason"],
            "Runtime authorization was not found.",
        )

    def test_valid_authorization_is_allowed(self):
        created = self.create_authorization()

        result = self.validate(created["token"])

        self.assertTrue(result["authorized"])
        self.assertEqual(
            result["authorization_id"],
            created["authorization_id"],
        )

    def test_unknown_risk_cannot_be_authorized(self):
        scope = dict(self.scope)
        scope["risk_level"] = "unknown"

        with self.assertRaisesRegex(
            ValueError,
            "Unknown risk cannot receive runtime authorization.",
        ):
            self.authorization.create(**scope)

    def test_unsupported_action_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "Runtime authorization action is not permitted.",
        ):
            self.authorization.create(
                opportunity_id=self.scope["opportunity_id"],
                action="transfer_money",
                service=self.scope["service"],
                executor=self.scope["executor"],
                inputs=self.scope["inputs"],
                risk_level="low",
            )

    def test_input_keys_are_normalized_for_exact_scope(self):
        created = self.authorization.create(
            opportunity_id=self.scope["opportunity_id"],
            action=self.scope["action"],
            service=self.scope["service"],
            executor=self.scope["executor"],
            inputs={1: "value"},
            risk_level="low",
        )

        result = self.authorization.validate(
            token=created["token"],
            opportunity_id=self.scope["opportunity_id"],
            action=self.scope["action"],
            service=self.scope["service"],
            executor=self.scope["executor"],
            inputs={"1": "value"},
        )

        self.assertTrue(result["authorized"])

    def test_non_automatic_service_cannot_be_authorized(self):
        self.registry.services["approval_service"] = {
            "name": "approval_service",
            "status": "available",
            "executor": "approval_executor",
            "risk_level": "low",
            "autonomy": "approval_required",
        }

        with self.assertRaisesRegex(
            ValueError,
            "Runtime authorization requires an automatic work service.",
        ):
            self.authorization.create(
                opportunity_id=self.scope["opportunity_id"],
                action=self.scope["action"],
                service="approval_service",
                executor="approval_executor",
                inputs=self.scope["inputs"],
                risk_level="low",
            )

    def test_risk_above_ceiling_is_rejected(self):
        self.registry.services["medium_service"] = {
            "name": "medium_service",
            "status": "available",
            "executor": "medium_executor",
            "risk_level": "medium",
            "autonomy": "automatic",
        }

        with self.assertRaisesRegex(
            ValueError,
            "Requested risk exceeds the configured runtime ceiling.",
        ):
            self.authorization.create(
                opportunity_id=self.scope["opportunity_id"],
                action=self.scope["action"],
                service="medium_service",
                executor="medium_executor",
                inputs=self.scope["inputs"],
                risk_level="medium",
            )

    def test_exact_scope_is_required(self):
        created = self.create_authorization()

        result = self.validate(
            created["token"],
            opportunity_id="different_opportunity",
        )

        self.assertFalse(result["authorized"])
        self.assertEqual(
            result["reason"],
            "Runtime authorization scope does not match.",
        )

    def test_runtime_configuration_gates_are_fail_closed(self):
        for flag in (
            "continuous_runtime_enabled",
            "work_execution_enabled",
            "automatic_work_execution_enabled",
        ):
            with self.subTest(flag=flag):
                created = self.create_authorization()
                self.configuration.settings[flag] = False

                result = self.validate(created["token"])

                self.assertFalse(result["authorized"])
                self.assertEqual(
                    result["reason"],
                    "Runtime execution is disabled.",
                )

                self.configuration.settings[flag] = True

    def test_expired_authorization_is_denied(self):
        created = self.create_authorization()
        record = self.authorization.authorizations[
            created["authorization_id"]
        ]
        record["expires_at"] = (
            datetime.now() - timedelta(minutes=1)
        ).isoformat()

        result = self.validate(created["token"])

        self.assertFalse(result["authorized"])
        self.assertEqual(
            result["reason"],
            "Runtime authorization has expired.",
        )
        self.assertEqual(
            record["status"],
            RuntimeAuthorization.STATUS_EXPIRED,
        )

    def test_expired_authorization_cannot_be_consumed(self):
        created = self.create_authorization()
        record = self.authorization.authorizations[
            created["authorization_id"]
        ]
        record["expires_at"] = (
            datetime.now() - timedelta(minutes=1)
        ).isoformat()

        result = self.authorization.consume(
            created["authorization_id"]
        )

        self.assertFalse(result["consumed"])
        self.assertEqual(
            result["reason"],
            "Runtime authorization has expired.",
        )
        self.assertEqual(
            record["status"],
            RuntimeAuthorization.STATUS_EXPIRED,
        )

    def test_revoked_authorization_is_denied(self):
        created = self.create_authorization()

        revoked = self.authorization.revoke(
            created["authorization_id"]
        )
        self.assertTrue(revoked["revoked"])

        result = self.validate(created["token"])

        self.assertFalse(result["authorized"])
        self.assertEqual(
            result["reason"],
            "Runtime authorization is not active.",
        )

    def test_executor_change_invalidates_authorization(self):
        created = self.create_authorization()
        self.registry.services["test_auto_service"]["executor"] = (
            "changed_executor"
        )

        result = self.validate(created["token"])

        self.assertFalse(result["authorized"])
        self.assertEqual(
            result["reason"],
            "Registered executor no longer matches.",
        )

    def test_service_risk_change_invalidates_authorization(self):
        created = self.create_authorization()
        self.registry.services["test_auto_service"]["risk_level"] = (
            "medium"
        )

        result = self.validate(created["token"])

        self.assertFalse(result["authorized"])
        self.assertEqual(
            result["reason"],
            "Registered service risk no longer matches.",
        )

    def test_token_is_not_stored_in_plaintext(self):
        created = self.create_authorization()
        record = self.authorization.authorizations[
            created["authorization_id"]
        ]

        self.assertNotEqual(
            record["token_hash"],
            created["token"],
        )
        self.assertNotIn("token", record)
        self.assertTrue(record["token_hash"])

    def test_authorization_does_not_execute_work(self):
        created = self.create_authorization()

        result = self.validate(created["token"])

        self.assertTrue(result["authorized"])
        self.assertEqual(
            len(self.authorization.authorizations),
            1,
        )


if __name__ == "__main__":
    unittest.main()
