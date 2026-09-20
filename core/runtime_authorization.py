"""
Bounded runtime authorization for controlled Xyfuss work execution.

This component authorizes a narrowly scoped runtime action.
It does not:
- authenticate a human
- approve human-required work
- execute work
- spend money
- authorize payments
- bypass Guardian
- bypass ApprovalService
- authorize architectural changes
- authorize unrestricted code execution

Fail-closed principle:
missing, invalid, expired, revoked, mismatched, or uncertain
authorization results in denial.
"""

import hashlib
import secrets
from datetime import datetime, timedelta


class RuntimeAuthorization:
    VERSION = "1.0"

    VALID_ACTIONS = {"execute_work"}

    STATUS_ACTIVE = "active"
    STATUS_CONSUMED = "consumed"
    STATUS_REVOKED = "revoked"
    STATUS_EXPIRED = "expired"

    VALID_RISK_LEVELS = {
        "low",
        "medium",
        "high",
        "unknown",
    }

    RISK_ORDER = {
        "low": 0,
        "medium": 1,
        "high": 2,
    }

    def __init__(
        self,
        configuration,
        work_service_registry,
        audit_log=None,
        expiry_minutes=30,
        runtime_path_policy=None,
    ):
        if configuration is None:
            raise ValueError("configuration is required.")

        if work_service_registry is None:
            raise ValueError("work_service_registry is required.")

        if expiry_minutes <= 0:
            raise ValueError("expiry_minutes must be greater than zero.")

        self.configuration = configuration
        self.work_service_registry = work_service_registry
        self.audit_log = audit_log
        self.expiry_minutes = expiry_minutes
        self.runtime_path_policy = runtime_path_policy
        self.authorizations = {}

    @staticmethod
    def _text(value):
        return str(value or "").strip()

    @staticmethod
    def _hash_token(token):
        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _normalize_inputs(inputs):
        if not isinstance(inputs, dict):
            return None

        normalized = {}
        for key, value in inputs.items():
            normalized_key = str(key)
            if normalized_key in normalized:
                return None
            normalized[normalized_key] = value

        return {
            key: normalized[key]
            for key in sorted(normalized)
        }

    @staticmethod
    def _parse_time(value):
        try:
            return datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return None

    def _audit(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(
                event,
                category="security",
                data=data,
            )

    def _validate_runtime_paths(self, inputs):
        path_keys = (
            "input_path",
            "output_path",
            "report_path",
        )

        present_keys = [
            key
            for key in path_keys
            if key in inputs and inputs.get(key) is not None
        ]

        if not present_keys:
            return inputs

        if self.runtime_path_policy is None:
            raise ValueError(
                "Runtime path policy is required for filesystem-bound work."
            )

        validated = dict(inputs)

        for key in present_keys:
            validated[key] = self.runtime_path_policy.validate(
                inputs[key],
                role=key,
            )

        return {
            key: validated[key]
            for key in sorted(validated)
        }

    def _risk_allowed(self, risk_level, maximum_risk):
        risk_level = self._text(risk_level).lower()
        maximum_risk = self._text(maximum_risk).lower()

        if risk_level not in self.RISK_ORDER:
            return False

        if maximum_risk not in self.RISK_ORDER:
            return False

        return (
            self.RISK_ORDER[risk_level]
            <= self.RISK_ORDER[maximum_risk]
        )

    def create(
        self,
        opportunity_id,
        action,
        service,
        executor,
        inputs,
        risk_level,
    ):
        """
        Create one narrowly scoped runtime authorization.

        This does not execute work and does not replace human approval.
        """
        opportunity_id = self._text(opportunity_id)
        action = self._text(action)
        service = self._text(service)
        executor = self._text(executor)
        normalized_inputs = self._normalize_inputs(inputs)
        if normalized_inputs is not None:
            normalized_inputs = self._validate_runtime_paths(
                normalized_inputs
            )
        risk_level = self._text(risk_level).lower()

        if not opportunity_id:
            raise ValueError("opportunity_id is required.")

        if not action:
            raise ValueError("action is required.")

        if action not in self.VALID_ACTIONS:
            raise ValueError(
                "Runtime authorization action is not permitted."
            )

        if not service:
            raise ValueError("service is required.")

        if not executor:
            raise ValueError("executor is required.")

        if normalized_inputs is None:
            raise ValueError("inputs must be a dictionary.")

        if risk_level not in self.VALID_RISK_LEVELS:
            raise ValueError("Invalid risk_level.")

        if risk_level == "unknown":
            raise ValueError(
                "Unknown risk cannot receive runtime authorization."
            )

        if not self.configuration.get("continuous_runtime_enabled"):
            raise ValueError(
                "Continuous runtime is disabled."
            )

        if not self.configuration.get("work_execution_enabled"):
            raise ValueError(
                "Work execution is disabled."
            )

        if not self.configuration.get(
            "automatic_work_execution_enabled"
        ):
            raise ValueError(
                "Automatic work execution is disabled."
            )

        registered_service = self.work_service_registry.get(service)

        if not isinstance(registered_service, dict):
            raise ValueError(
                "Registered work service was not found."
            )

        if registered_service.get("status") != "available":
            raise ValueError(
                "Work service is not available."
            )

        if registered_service.get("executor") != executor:
            raise ValueError(
                "Executor does not match the registered work service."
            )

        registered_autonomy = self._text(
            registered_service.get("autonomy", "approval_required")
        ).lower()

        if registered_autonomy != "automatic":
            raise ValueError(
                "Runtime authorization requires an automatic work service."
            )

        registered_risk = self._text(
            registered_service.get("risk_level", "unknown")
        ).lower()

        if registered_risk != risk_level:
            raise ValueError(
                "Requested risk level does not match the registered service."
            )

        maximum_risk = self._text(
            self.configuration.get(
                "maximum_automatic_work_risk"
            )
        ).lower()

        if not self._risk_allowed(
            risk_level,
            maximum_risk,
        ):
            raise ValueError(
                "Requested risk exceeds the configured runtime ceiling."
            )

        authorization_id = (
            "runtime_auth_"
            + secrets.token_hex(12)
        )

        token = secrets.token_urlsafe(32)

        created_at = datetime.now()
        expires_at = created_at + timedelta(
            minutes=self.expiry_minutes
        )

        record = {
            "authorization_id": authorization_id,
            "token_hash": self._hash_token(token),
            "runtime_identity": "xyfuss_runtime",
            "action": action,
            "opportunity_id": opportunity_id,
            "service": service,
            "executor": executor,
            "inputs": normalized_inputs,
            "risk_level": risk_level,
            "maximum_automatic_work_risk": maximum_risk,
            "status": self.STATUS_ACTIVE,
            "created_at": created_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "consumed_at": None,
            "revoked_at": None,
        }

        self.authorizations[authorization_id] = record

        self._audit(
            "runtime_authorization_created",
            {
                "authorization_id": authorization_id,
                "runtime_identity": "xyfuss_runtime",
                "action": action,
                "opportunity_id": opportunity_id,
                "service": service,
                "executor": executor,
                "risk_level": risk_level,
                "expires_at": expires_at.isoformat(),
            },
        )

        return {
            "authorization_id": authorization_id,
            "token": token,
            "status": self.STATUS_ACTIVE,
            "expires_at": expires_at.isoformat(),
        }

    def _find_by_token(self, token):
        token_hash = self._hash_token(
            self._text(token)
        )

        for record in self.authorizations.values():
            if secrets.compare_digest(
                record.get("token_hash", ""),
                token_hash,
            ):
                return record

        return None

    def validate(
        self,
        token,
        opportunity_id,
        action,
        service,
        executor,
        inputs,
    ):
        """
        Validate one exact runtime authorization.

        No execution occurs here.
        """
        record = self._find_by_token(token)

        if record is None:
            self._audit(
                "runtime_authorization_denied",
                {
                    "reason": "authorization_not_found",
                },
            )
            return {
                "authorized": False,
                "reason": "Runtime authorization was not found.",
            }

        if record.get("status") != self.STATUS_ACTIVE:
            self._audit(
                "runtime_authorization_denied",
                {
                    "authorization_id": record.get(
                        "authorization_id"
                    ),
                    "reason": "authorization_not_active",
                    "status": record.get("status"),
                },
            )
            return {
                "authorized": False,
                "reason": "Runtime authorization is not active.",
            }

        expires_at = self._parse_time(
            record.get("expires_at")
        )

        if expires_at is None:
            return {
                "authorized": False,
                "reason": "Authorization expiry is invalid.",
            }

        if datetime.now() >= expires_at:
            record["status"] = self.STATUS_EXPIRED

            self._audit(
                "runtime_authorization_expired",
                {
                    "authorization_id": record.get(
                        "authorization_id"
                    ),
                },
            )

            return {
                "authorized": False,
                "reason": "Runtime authorization has expired.",
            }

        runtime_settings = getattr(
            self.configuration,
            "settings",
            {},
        )

        required_runtime_flags = (
            "continuous_runtime_enabled",
            "work_execution_enabled",
            "automatic_work_execution_enabled",
        )

        disabled_flags = [
            flag
            for flag in required_runtime_flags
            if runtime_settings.get(flag) is not True
        ]

        if disabled_flags:
            self._audit(
                "runtime_authorization_denied",
                {
                    "authorization_id": record.get(
                        "authorization_id"
                    ),
                    "reason": "runtime_execution_disabled",
                    "disabled_flags": disabled_flags,
                },
            )

            return {
                "authorized": False,
                "reason": "Runtime execution is disabled.",
                "disabled_flags": disabled_flags,
            }

        normalized_inputs = self._normalize_inputs(inputs)

        if normalized_inputs is None:
            return {
                "authorized": False,
                "reason": "Execution inputs must be a dictionary.",
            }

        try:
            normalized_inputs = self._validate_runtime_paths(
                normalized_inputs
            )
        except ValueError as error:
            self._audit(
                "runtime_authorization_denied",
                {
                    "authorization_id": record.get(
                        "authorization_id"
                    ),
                    "reason": "runtime_path_policy_rejected",
                    "error": str(error),
                },
            )
            return {
                "authorized": False,
                "reason": str(error),
            }

        checks = {
            "opportunity_id": (
                self._text(opportunity_id)
                == record.get("opportunity_id")
            ),
            "action": (
                self._text(action)
                == record.get("action")
            ),
            "service": (
                self._text(service)
                == record.get("service")
            ),
            "executor": (
                self._text(executor)
                == record.get("executor")
            ),
            "inputs": (
                normalized_inputs
                == record.get("inputs")
            ),
        }

        if not all(checks.values()):
            self._audit(
                "runtime_authorization_denied",
                {
                    "authorization_id": record.get(
                        "authorization_id"
                    ),
                    "reason": "authorization_scope_mismatch",
                    "checks": checks,
                },
            )
            return {
                "authorized": False,
                "reason": "Runtime authorization scope does not match.",
                "checks": checks,
            }

        registered_service = self.work_service_registry.get(
            record.get("service")
        )

        if not isinstance(registered_service, dict):
            return {
                "authorized": False,
                "reason": "Registered work service is missing.",
            }

        if registered_service.get("status") != "available":
            return {
                "authorized": False,
                "reason": "Registered work service is not available.",
            }

        if registered_service.get("executor") != record.get(
            "executor"
        ):
            return {
                "authorized": False,
                "reason": "Registered executor no longer matches.",
            }

        registered_risk = self._text(
            registered_service.get("risk_level", "unknown")
        ).lower()

        if registered_risk != record.get("risk_level"):
            return {
                "authorized": False,
                "reason": "Registered service risk no longer matches.",
            }

        maximum_risk = self._text(
            self.configuration.get(
                "maximum_automatic_work_risk"
            )
        ).lower()

        if not self._risk_allowed(
            registered_risk,
            maximum_risk,
        ):
            return {
                "authorized": False,
                "reason": "Current runtime risk ceiling does not permit authorization.",
            }

        self._audit(
            "runtime_authorization_validated",
            {
                "authorization_id": record.get(
                    "authorization_id"
                ),
                "opportunity_id": record.get(
                    "opportunity_id"
                ),
                "action": record.get("action"),
                "service": record.get("service"),
                "executor": record.get("executor"),
            },
        )

        return {
            "authorized": True,
            "authorization_id": record.get(
                "authorization_id"
            ),
            "runtime_identity": record.get(
                "runtime_identity"
            ),
            "opportunity_id": record.get(
                "opportunity_id"
            ),
            "action": record.get("action"),
            "service": record.get("service"),
            "executor": record.get("executor"),
            "inputs": record.get("inputs"),
            "risk_level": record.get("risk_level"),
        }

    def consume(self, authorization_id):
        record = self.authorizations.get(
            self._text(authorization_id)
        )

        if record is None:
            return {
                "consumed": False,
                "reason": "Runtime authorization was not found.",
            }

        if record.get("status") != self.STATUS_ACTIVE:
            return {
                "consumed": False,
                "reason": "Runtime authorization is not active.",
            }

        expires_at = self._parse_time(record.get("expires_at"))
        if expires_at is None:
            return {
                "consumed": False,
                "reason": "Runtime authorization expiry is invalid.",
            }

        if datetime.now() >= expires_at:
            record["status"] = self.STATUS_EXPIRED
            record["expired_at"] = datetime.now().isoformat()
            self._audit(
                "runtime_authorization_expired",
                {
                    "authorization_id": authorization_id,
                    "opportunity_id": record.get("opportunity_id"),
                    "action": record.get("action"),
                    "reason": "Authorization expired before consumption.",
                },
            )
            return {
                "consumed": False,
                "reason": "Runtime authorization has expired.",
            }

        record["status"] = self.STATUS_CONSUMED
        record["consumed_at"] = datetime.now().isoformat()

        self._audit(
            "runtime_authorization_consumed",
            {
                "authorization_id": authorization_id,
                "opportunity_id": record.get(
                    "opportunity_id"
                ),
                "action": record.get("action"),
            },
        )

        return {
            "consumed": True,
            "authorization_id": authorization_id,
        }

    def revoke(self, authorization_id):
        record = self.authorizations.get(
            self._text(authorization_id)
        )

        if record is None:
            return {
                "revoked": False,
                "reason": "Runtime authorization was not found.",
            }

        if record.get("status") != self.STATUS_ACTIVE:
            return {
                "revoked": False,
                "reason": "Only active authorization can be revoked.",
            }

        record["status"] = self.STATUS_REVOKED
        record["revoked_at"] = datetime.now().isoformat()

        self._audit(
            "runtime_authorization_revoked",
            {
                "authorization_id": authorization_id,
                "opportunity_id": record.get(
                    "opportunity_id"
                ),
                "action": record.get("action"),
            },
        )

        return {
            "revoked": True,
            "authorization_id": authorization_id,
        }
