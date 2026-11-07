import json
import os
import shutil
import tempfile
from copy import deepcopy
from datetime import datetime


class XyfussConfiguration:
    """
    Central configuration manager for Xyfuss.

    Responsibilities:
    - provide safe defaults
    - manage development/mobile/production profiles
    - validate configuration
    - safely persist configuration
    - protect configuration changes with backups
    - expose bounded autonomy policies
    - provide future BackupManager and EventBus hooks

    Important:
    This class defines configuration policy.

    It does NOT:
    - modify the kernel directly
    - perform autonomous architectural changes
    - store plaintext secrets
    - replace BackupManager
    - replace EventBus
    """

    CONFIG_VERSION = 1

    ENVIRONMENTS = {
        "development",
        "mobile",
        "production",
    }

    VALID_LOG_LEVELS = {
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    }

    VALID_SECRET_BACKENDS = {
        "protected",
        "external",
    }

    DEFAULTS = {
        # ---------------------------------------------
        # ENVIRONMENT
        # ---------------------------------------------
        "environment": "mobile",

        # ---------------------------------------------
        # PATHS
        # ---------------------------------------------
        "data_directory": "data",
        "log_directory": "data",
        "backup_directory": "backups",

        # ---------------------------------------------
        # GENERAL BEHAVIOR
        # ---------------------------------------------
        "debug": False,
        "log_level": "INFO",
        "max_history_items": 1000,

    # ---------------------------------------------
    # CONTINUOUS RUNTIME
    # ---------------------------------------------
    "continuous_runtime_enabled": False,
    "runtime_cycle_interval_seconds": 300,
    # ---------------------------------------------
    # WORK EXECUTION POLICY
    # ---------------------------------------------
    "work_execution_enabled": False,
    "automatic_work_execution_enabled": False,
    "maximum_automatic_work_risk": "low",


        # ---------------------------------------------
        # SAFETY
        # ---------------------------------------------
        "require_backup_before_change": True,
        "require_validation_before_save": True,
        "require_verification_for_structural_change": True,

        # ---------------------------------------------
        # SECRETS POLICY
        # ---------------------------------------------
        "secrets_enabled": True,
        "secrets_backend": "protected",

        # ---------------------------------------------
        # EVENT POLICY
        # ---------------------------------------------
        "broadcast_configuration_changes": True,

        # ---------------------------------------------
        # AUTONOMOUS EVOLUTION
        # ---------------------------------------------
        "autonomous_learning_enabled": False,
        "allow_weight_adjustment": False,
        "allow_threshold_adjustment": False,
        "allow_architectural_changes": False,
        "maximum_autonomous_change_level": 0,

        # ---------------------------------------------
        # EXTERNAL PATTERN ADAPTATION
        # ---------------------------------------------
        "pattern_adaptation_enabled": False,
        "allow_external_structure_analysis": True,
        "require_original_implementation": True,
        "require_pattern_verification": True,

        # ---------------------------------------------
        # SELF-PRESERVATION
        # ---------------------------------------------
        "minimum_integrity_score": 0.95,
        "minimum_stability_score": 0.95,
        "require_guardian_approval": True,
        "require_integrity_check": True,
        "allow_automatic_rollback": True,

        # ---------------------------------------------
        # SEARCH PROVIDER
        # ---------------------------------------------
        "searxng_enabled": False,
        "searxng_base_url": "https://145-241-184-186.nip.io",
        "searxng_timeout": 15,
        "searxng_max_results": 20,

        # ---------------------------------------------
        # FREELANCER WORK OPPORTUNITY PROVIDER
        # ---------------------------------------------
        "freelancer_enabled": False,
        "freelancer_base_url": "https://www.freelancer.com",
        "freelancer_timeout": 15,
        "freelancer_max_results": 20,
        "freelancer_token_environment_variable": "XYFUSS_FREELANCER_ACCESS_TOKEN",

        # ---------------------------------------------
        # PUBLIC REMOTE JOBS PROVIDER
        # ---------------------------------------------
        "himalayas_enabled": True,
        "himalayas_country": "ZA",

        # ---------------------------------------------
        # SHOPIFY COMMERCE CHANNEL
        # ---------------------------------------------
        "shopify_enabled": False,
        "shopify_store_domain": "",
        "shopify_api_version": "2026-07",
        "shopify_timeout": 15,

        # ---------------------------------------------
        # GENERATIONAL MEMORY
        # ---------------------------------------------
        "generational_memory_enabled": True,
        "archive_evolution_milestones": True,
        "archive_architectural_decisions": True,
        "archive_learned_lessons": True,
        "retain_state_history": True,
    }

    ENVIRONMENT_OVERRIDES = {
        "development": {
            "debug": True,
            "log_level": "DEBUG",
            "maximum_autonomous_change_level": 0,
        },
        "mobile": {
            "debug": False,
            "log_level": "INFO",
            "maximum_autonomous_change_level": 0,
        },
        "production": {
            "debug": False,
            "log_level": "WARNING",
            "maximum_autonomous_change_level": 0,
        },
    }

    def __init__(
        self,
        file_path="data/configuration.json",
        environment=None,
    ):
        self.file_path = file_path

        self.settings = self._build_environment_defaults(
            "mobile"
        )

        self.loaded_from_file = False
        self.last_change = None

        # These are integration points.
        # The real BackupManager and EventBus
        # will be connected by the kernel later.
        self.backup_hook = None
        self.event_hook = None

        self.load()

        # An explicitly supplied environment takes
        # precedence over the stored environment.
        if environment is not None:
            self.set_environment(
                environment,
                save=False,
            )

    # =================================================
    # ENVIRONMENT
    # =================================================

    def available_environments(self):
        """
        Return supported Xyfuss environments.
        """

        return sorted(
            self.ENVIRONMENTS
        )

    def set_environment(
        self,
        environment,
        save=True,
        reason="environment_change",
    ):
        """
        Select an environment and apply its complete
        environment profile.
        """

        environment = str(
            environment
        ).strip().lower()

        if environment not in self.ENVIRONMENTS:
            raise ValueError(
                "Unsupported environment: "
                + environment
            )

        previous = deepcopy(
            self.settings
        )

        self.settings = self._build_environment_defaults(
            environment
        )

        validation = self.validate()

        if not validation["valid"]:
            self.settings = previous

            raise ValueError(
                "Invalid environment configuration: "
                + "; ".join(
                    validation["errors"]
                )
            )

        changed_keys = self._changed_keys(
            previous,
            self.settings,
        )

        if save:
            self._persist_change(
                reason=reason,
                changed_keys=changed_keys,
            )

        return self.settings["environment"]

    def get_environment_profile(
        self,
        environment=None,
    ):
        """
        Return a safe profile without changing the
        current configuration.
        """

        if environment is None:
            environment = self.settings.get(
                "environment",
                "mobile",
            )

        environment = str(
            environment
        ).strip().lower()

        if environment not in self.ENVIRONMENTS:
            raise ValueError(
                "Unsupported environment: "
                + environment
            )

        return self._build_environment_defaults(
            environment
        )

    # =================================================
    # LOAD
    # =================================================

    def load(self):
        """
        Load configuration from disk.

        Missing, malformed, unsupported, or invalid
        configuration never destroys the built-in
        safe defaults.
        """

        if not os.path.exists(
            self.file_path
        ):
            self.settings = self._build_environment_defaults(
                "mobile"
            )
            self.loaded_from_file = False
            return dict(
                self.settings
            )

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            if not isinstance(
                data,
                dict,
            ):
                raise ValueError(
                    "Configuration root must be an object."
                )

            version = data.get(
                "version",
                self.CONFIG_VERSION,
            )

            if (
                not isinstance(
                    version,
                    int,
                )
                or isinstance(
                    version,
                    bool,
                )
            ):
                raise ValueError(
                    "Configuration version must be an integer."
                )

            if version > self.CONFIG_VERSION:
                raise ValueError(
                    "Configuration version is newer "
                    "than this Xyfuss version."
                )

            stored_settings = data.get(
                "settings",
                data,
            )

            if not isinstance(
                stored_settings,
                dict,
            ):
                raise ValueError(
                    "Configuration settings must be an object."
                )

            environment = str(
                stored_settings.get(
                    "environment",
                    "mobile",
                )
            ).strip().lower()

            self.settings = self._build_environment_defaults(
                environment
            )

            self.settings.update(
                stored_settings
            )

            validation = self.validate()

            if not validation["valid"]:
                raise ValueError(
                    "Invalid configuration: "
                    + "; ".join(
                        validation["errors"]
                    )
                )

            self.loaded_from_file = True

            return dict(
                self.settings
            )

        except (
            OSError,
            json.JSONDecodeError,
            ValueError,
            TypeError,
        ):
            self.settings = self._build_environment_defaults(
                "mobile"
            )

            self.loaded_from_file = False

            return dict(
                self.settings
            )

    # =================================================
    # DEFAULTS
    # =================================================

    def _build_environment_defaults(
        self,
        environment,
    ):
        """
        Build a complete safe configuration for one
        supported environment.
        """

        environment = str(
            environment
        ).strip().lower()

        if environment not in self.ENVIRONMENTS:
            environment = "mobile"

        settings = deepcopy(
            self.DEFAULTS
        )

        settings["environment"] = environment

        settings.update(
            self.ENVIRONMENT_OVERRIDES.get(
                environment,
                {},
            )
        )

        return settings

    # =================================================
    # SAVE
    # =================================================

    def save(
        self,
        reason="manual_save",
    ):
        """
        Validate and atomically save configuration.

        Atomic persistence writes to a temporary file
        and replaces the target only after the temporary
        write succeeds.
        """

        validation = self.validate()

        if (
            self.settings.get(
                "require_validation_before_save",
                True,
            )
            and not validation["valid"]
        ):
            raise ValueError(
                "Invalid configuration: "
                + "; ".join(
                    validation["errors"]
                )
            )

        folder = os.path.dirname(
            self.file_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True,
            )

        payload = {
            "name": "xyfuss",
            "version": self.CONFIG_VERSION,
            "updated": datetime.now().isoformat(),
            "reason": reason,
            "settings": self.settings,
        }

        directory = (
            folder
            if folder
            else "."
        )

        descriptor, temporary_path = tempfile.mkstemp(
            dir=directory,
            prefix=".xyfuss_configuration_",
            suffix=".tmp",
        )

        try:
            with os.fdopen(
                descriptor,
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    payload,
                    file,
                    indent=4,
                )

            os.replace(
                temporary_path,
                self.file_path,
            )

            self.last_change = {
                "time": datetime.now().isoformat(),
                "reason": reason,
            }

            return True

        except Exception:
            try:
                os.remove(
                    temporary_path
                )
            except OSError:
                pass

            raise

    # =================================================
    # VALIDATION
    # =================================================

    def validate(self):
        """
        Validate the complete configuration state.
        """

        errors = []

        required_keys = set(
            self.DEFAULTS.keys()
        )

        for key in sorted(
            required_keys
        ):
            if key not in self.settings:
                errors.append(
                    f"Missing setting: {key}"
                )

        # ---------------------------------------------
        # ENVIRONMENT
        # ---------------------------------------------

        environment = self.settings.get(
            "environment"
        )

        if environment not in self.ENVIRONMENTS:
            errors.append(
                "environment must be one of: "
                + ", ".join(
                    sorted(
                        self.ENVIRONMENTS
                    )
                )
            )

        # ---------------------------------------------
        # PATHS
        # ---------------------------------------------

        for key in (
            "data_directory",
            "log_directory",
            "backup_directory",
        ):
            value = self.settings.get(
                key
            )

            if (
                not isinstance(
                    value,
                    str,
                )
                or not value.strip()
            ):
                errors.append(
                    f"{key} must be a non-empty string"
                )

        # ---------------------------------------------
        # BOOLEAN SETTINGS
        # ---------------------------------------------

        boolean_keys = {
            "debug",
            "require_backup_before_change",
            "require_validation_before_save",
            "require_verification_for_structural_change",
            "secrets_enabled",
            "broadcast_configuration_changes",
            "autonomous_learning_enabled",
            "allow_weight_adjustment",
            "allow_threshold_adjustment",
            "allow_architectural_changes",
            "pattern_adaptation_enabled",
            "allow_external_structure_analysis",
            "require_original_implementation",
            "require_pattern_verification",
            "require_guardian_approval",
            "require_integrity_check",
            "allow_automatic_rollback",
            "generational_memory_enabled",
            "searxng_enabled",
            "freelancer_enabled",
            "himalayas_enabled",
            "archive_evolution_milestones",
            "archive_architectural_decisions",
            "archive_learned_lessons",
            "retain_state_history",
            "work_execution_enabled",
            "automatic_work_execution_enabled",
        }

        for key in sorted(
            boolean_keys
        ):
            if not isinstance(
                self.settings.get(key),
                bool,
            ):
                errors.append(
                    f"{key} must be a boolean"
                )

        country = self.settings.get("himalayas_country")
        if (
            not isinstance(country, str)
            or len(country.strip()) != 2
            or not country.strip().isalpha()
        ):
            errors.append("himalayas_country must be a two-letter country code")

        # ---------------------------------------------
        # LOGGING
        # ---------------------------------------------

        log_level = self.settings.get(
            "log_level"
        )

        if (
            not isinstance(
                log_level,
                str,
            )
            or log_level.upper()
            not in self.VALID_LOG_LEVELS
        ):
            errors.append(
                "log_level must be one of: "
                + ", ".join(
                    sorted(
                        self.VALID_LOG_LEVELS
                    )
                )
            )

        max_history = self.settings.get(
            "max_history_items"
        )

        if (
            not isinstance(
                max_history,
                int,
            )
            or isinstance(
                max_history,
                bool,
            )
            or max_history < 1
        ):
            errors.append(
                "max_history_items must be "
                "a positive integer"
            )

        # ---------------------------------------------
        # CONTINUOUS RUNTIME
        # ---------------------------------------------

        continuous_runtime_enabled = self.settings.get(
            "continuous_runtime_enabled"
        )

        if not isinstance(continuous_runtime_enabled, bool):
            errors.append(
                "continuous_runtime_enabled must be a boolean"
            )

        runtime_cycle_interval = self.settings.get(
            "runtime_cycle_interval_seconds"
        )

        if (
            not isinstance(runtime_cycle_interval, int)
            or isinstance(runtime_cycle_interval, bool)
            or runtime_cycle_interval < 60
        ):
            errors.append(
                "runtime_cycle_interval_seconds must be "
                "an integer of at least 60 seconds"
            )

        # ---------------------------------------------
        # WORK EXECUTION POLICY
        # ---------------------------------------------

        maximum_automatic_work_risk = self.settings.get(
            "maximum_automatic_work_risk"
        )

        if maximum_automatic_work_risk not in {
            "low",
            "medium",
            "high",
        }:
            errors.append(
                "maximum_automatic_work_risk must be one of: "
                "low, medium, high"
            )

        # ---------------------------------------------
        # SECRETS
        # ---------------------------------------------

        secrets_backend = self.settings.get(
            "secrets_backend"
        )

        if secrets_backend not in self.VALID_SECRET_BACKENDS:
            errors.append(
                "secrets_backend must be one of: "
                + ", ".join(
                    sorted(
                        self.VALID_SECRET_BACKENDS
                    )
                )
            )

        # ---------------------------------------------
        # AUTONOMY
        # ---------------------------------------------

        maximum_change_level = self.settings.get(
            "maximum_autonomous_change_level"
        )

        if (
            not isinstance(
                maximum_change_level,
                int,
            )
            or isinstance(
                maximum_change_level,
                bool,
            )
            or not 0
            <= maximum_change_level
            <= 3
        ):
            errors.append(
                "maximum_autonomous_change_level "
                "must be an integer from 0 to 3"
            )

        autonomous_enabled = self.settings.get(
            "autonomous_learning_enabled"
        )

        autonomous_permissions = (
            self.settings.get(
                "allow_weight_adjustment"
            ),
            self.settings.get(
                "allow_threshold_adjustment"
            ),
            self.settings.get(
                "allow_architectural_changes"
            ),
        )

        if (
            not autonomous_enabled
            and any(autonomous_permissions)
        ):
            errors.append(
                "Autonomous change permissions cannot "
                "be enabled while autonomous learning "
                "is disabled."
            )

        if (
            not autonomous_enabled
            and maximum_change_level != 0
        ):
            errors.append(
                "maximum_autonomous_change_level must "
                "be 0 while autonomous learning "
                "is disabled."
            )

        # ---------------------------------------------
        # STRUCTURAL CHANGE SAFETY
        # ---------------------------------------------

        if self.settings.get(
            "allow_architectural_changes"
        ):

            required_safety = {
                "require_backup_before_change": (
                    "Architectural changes require "
                    "backup protection."
                ),
                "require_verification_for_structural_change": (
                    "Architectural changes require "
                    "verification."
                ),
                "require_guardian_approval": (
                    "Architectural changes require "
                    "Guardian approval."
                ),
                "require_integrity_check": (
                    "Architectural changes require "
                    "integrity checks."
                ),
                "allow_automatic_rollback": (
                    "Architectural changes require "
                    "automatic rollback capability."
                ),
            }

            for key, message in required_safety.items():
                if not self.settings.get(key):
                    errors.append(message)

        # ---------------------------------------------
        # PATTERN ADAPTATION SAFETY
        # ---------------------------------------------

        if self.settings.get(
            "pattern_adaptation_enabled"
        ):

            if not self.settings.get(
                "require_original_implementation"
            ):
                errors.append(
                    "Pattern adaptation requires "
                    "original implementation protection."
                )

            if not self.settings.get(
                "require_pattern_verification"
            ):
                errors.append(
                    "Pattern adaptation requires "
                    "verification."
                )

        # ---------------------------------------------
        # INTEGRITY THRESHOLDS
        # ---------------------------------------------

        for key in (
            "minimum_integrity_score",
            "minimum_stability_score",
        ):
            value = self.settings.get(
                key
            )

            if (
                not isinstance(
                    value,
                    (int, float),
                )
                or isinstance(
                    value,
                    bool,
                )
                or not 0.0
                <= float(value)
                <= 1.0
            ):
                errors.append(
                    f"{key} must be between 0.0 and 1.0"
                )

        # ---------------------------------------------
        # SEARCH PROVIDER
        # ---------------------------------------------

        searxng_base_url = self.settings.get(
            "searxng_base_url"
        )

        if (
            not isinstance(
                searxng_base_url,
                str,
            )
            or not searxng_base_url.strip()
        ):
            errors.append(
                "searxng_base_url must be a non-empty string"
            )

        for key in (
            "searxng_timeout",
            "searxng_max_results",
        ):
            value = self.settings.get(
                key
            )

            if (
                not isinstance(
                    value,
                    int,
                )
                or isinstance(
                    value,
                    bool,
                )
                or value < 1
            ):
                errors.append(
                    f"{key} must be a positive integer"
                )

        # ---------------------------------------------
        # FREELANCER WORK OPPORTUNITY PROVIDER
        # ---------------------------------------------

        freelancer_base_url = self.settings.get(
            "freelancer_base_url"
        )

        if (
            not isinstance(
                freelancer_base_url,
                str,
            )
            or not freelancer_base_url.strip()
        ):
            errors.append(
                "freelancer_base_url must be a non-empty string"
            )

        for key in (
            "freelancer_timeout",
            "freelancer_max_results",
        ):
            value = self.settings.get(key)

            if (
                not isinstance(
                    value,
                    int,
                )
                or isinstance(
                    value,
                    bool,
                )
                or value < 1
            ):
                errors.append(
                    f"{key} must be a positive integer"
                )

        freelancer_token_environment_variable = self.settings.get(
            "freelancer_token_environment_variable"
        )

        if (
            not isinstance(
                freelancer_token_environment_variable,
                str,
            )
            or not freelancer_token_environment_variable.strip()
        ):
            errors.append(
                "freelancer_token_environment_variable "
                "must be a non-empty string"
            )

        # ---------------------------------------------
        # SURVIVAL THRESHOLDS
        # ---------------------------------------------

        if (
            self.settings.get(
                "minimum_integrity_score",
                0.0,
            )
            < 0.90
        ):
            errors.append(
                "minimum_integrity_score cannot be "
                "lower than 0.90"
            )

        if (
            self.settings.get(
                "minimum_stability_score",
                0.0,
            )
            < 0.90
        ):
            errors.append(
                "minimum_stability_score cannot be "
                "lower than 0.90"
            )

        return {
            "valid": not errors,
            "errors": errors,
        }

    # =================================================
    # CHANGE DETECTION
    # =================================================

    @staticmethod
    def _changed_keys(
        previous,
        current,
    ):
        """
        Return setting names whose values changed.
        """

        keys = set(previous) | set(current)

        return sorted(
            key
            for key in keys
            if previous.get(key)
            != current.get(key)
        )

    # =================================================
    # GET
    # =================================================

    def get(
        self,
        key,
        default=None,
    ):
        """
        Read a setting without changing it.
        """

        return self.settings.get(
            str(key).strip(),
            default,
        )

    # =================================================
    # SET
    # =================================================

    def set(
        self,
        key,
        value,
        save=True,
        reason="setting_change",
    ):
        """
        Change one setting safely.

        The special 'environment' setting always uses
        set_environment() so profile behavior remains
        consistent whether the caller uses set() or
        the dedicated environment API.
        """

        key = str(
            key
        ).strip()

        if not key:
            raise ValueError(
                "Configuration key is required."
            )

        if key == "environment":
            return self.set_environment(
                value,
                save=save,
                reason=reason,
            )

        previous = deepcopy(
            self.settings
        )

        self.settings[key] = value

        validation = self.validate()

        if not validation["valid"]:
            self.settings = previous

            raise ValueError(
                "Invalid configuration: "
                + "; ".join(
                    validation["errors"]
                )
            )

        changed_keys = self._changed_keys(
            previous,
            self.settings,
        )

        if save:
            self._persist_change(
                reason=reason,
                changed_keys=changed_keys,
            )

        return self.settings[key]

    # =================================================
    # UPDATE
    # =================================================

    def update(
        self,
        values,
        save=True,
        reason="settings_update",
    ):
        """
        Safely update several settings together.
        """

        if not isinstance(
            values,
            dict,
        ):
            raise TypeError(
                "Configuration update must "
                "be a dictionary."
            )

        if "environment" in values:
            if len(values) == 1:
                return self.set_environment(
                    values["environment"],
                    save=save,
                    reason=reason,
                )

        previous = deepcopy(
            self.settings
        )

        self.settings.update(
            values
        )

        validation = self.validate()

        if not validation["valid"]:
            self.settings = previous

            raise ValueError(
                "Invalid configuration: "
                + "; ".join(
                    validation["errors"]
                )
            )

        changed_keys = self._changed_keys(
            previous,
            self.settings,
        )

        if save:
            self._persist_change(
                reason=reason,
                changed_keys=changed_keys,
            )

        return dict(
            self.settings
        )

    # =================================================
    # RESET
    # =================================================

    def reset(
        self,
        save=True,
        reason="configuration_reset",
    ):
        """
        Restore safe defaults for the current
        environment.
        """

        environment = self.settings.get(
            "environment",
            "mobile",
        )

        previous = deepcopy(
            self.settings
        )

        self.settings = self._build_environment_defaults(
            environment
        )

        changed_keys = self._changed_keys(
            previous,
            self.settings,
        )

        if save:
            self._persist_change(
                reason=reason,
                changed_keys=changed_keys,
            )

        return dict(
            self.settings
        )

    # =================================================
    # BACKUP HOOK
    # =================================================

    def set_backup_hook(
        self,
        callback,
    ):
        """
        Connect the real BackupManager later.

        The callback must accept one argument:
        the reason for the configuration change.
        """

        if (
            callback is not None
            and not callable(callback)
        ):
            raise TypeError(
                "Backup hook must be callable."
            )

        self.backup_hook = callback

    # =================================================
    # EVENT HOOK
    # =================================================

    def set_event_hook(
        self,
        callback,
    ):
        """
        Connect the real EventBus later.

        The callback receives a structured event
        dictionary.
        """

        if (
            callback is not None
            and not callable(callback)
        ):
            raise TypeError(
                "Event hook must be callable."
            )

        self.event_hook = callback

    # =================================================
    # CONFIGURATION BACKUP
    # =================================================

    def _create_configuration_backup(
        self,
        reason,
    ):
        """
        Create a configuration-only safety copy.

        This is a fallback until the real BackupManager
        is connected.

        It protects configuration history but does NOT
        replace a full project backup.
        """

        if not os.path.exists(
            self.file_path
        ):
            return None

        backup_directory = self.settings.get(
            "backup_directory",
            "backups",
        )

        backup_directory = os.path.join(
            backup_directory,
            "configuration",
        )

        os.makedirs(
            backup_directory,
            exist_ok=True,
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        filename = (
            "configuration_"
            + timestamp
            + ".json"
        )

        destination = os.path.join(
            backup_directory,
            filename,
        )

        shutil.copy2(
            self.file_path,
            destination,
        )

        return destination

    # =================================================
    # PERSIST CHANGE
    # =================================================

    def _persist_change(
        self,
        reason,
        changed_keys=None,
    ):
        """
        Controlled configuration-change pipeline.

        1. Validate
        2. Backup
        3. Save
        4. Publish event
        """

        if changed_keys is None:
            changed_keys = []

        # ---------------------------------------------
        # VALIDATE BEFORE ANY PERSISTENCE
        # ---------------------------------------------

        validation = self.validate()

        if (
            self.settings.get(
                "require_validation_before_save",
                True,
            )
            and not validation["valid"]
        ):
            raise ValueError(
                "Invalid configuration: "
                + "; ".join(
                    validation["errors"]
                )
            )

        # ---------------------------------------------
        # BACKUP BEFORE CHANGE
        # ---------------------------------------------

        if self.settings.get(
            "require_backup_before_change",
            True,
        ):

            if self.backup_hook is not None:
                self.backup_hook(
                    reason
                )
            else:
                self._create_configuration_backup(
                    reason
                )

        # ---------------------------------------------
        # SAVE
        # ---------------------------------------------

        self.save(
            reason=reason
        )

        # ---------------------------------------------
        # EVENT
        # ---------------------------------------------

        if (
            self.settings.get(
                "broadcast_configuration_changes",
                True,
            )
            and self.event_hook is not None
        ):
            self.event_hook(
                {
                    "type": "configuration_changed",
                    "reason": reason,
                    "timestamp": datetime.now().isoformat(),
                    "environment": self.settings.get(
                        "environment"
                    ),
                    "changed_keys": list(
                        changed_keys
                    ),
                }
            )

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        """
        Return structured configuration health data.
        """

        validation = self.validate()

        return {
            "file_path": self.file_path,
            "version": self.CONFIG_VERSION,
            "environment": self.settings.get(
                "environment"
            ),
            "loaded_from_file": self.loaded_from_file,
            "valid": validation["valid"],
            "errors": validation["errors"],
            "settings_count": len(
                self.settings
            ),
            "backup_hook_connected": (
                self.backup_hook is not None
            ),
            "event_hook_connected": (
                self.event_hook is not None
            ),
            "last_change": self.last_change,
        }

    # =================================================
    # SHOW
    # =================================================

    def show(self):
        """
        Display a human-readable configuration report.
        """

        print(
            "\n===== XYFUSS CONFIGURATION ====="
        )

        print(
            "File:",
            self.file_path,
        )

        print(
            "Version:",
            self.CONFIG_VERSION,
        )

        print(
            "Environment:",
            self.settings.get(
                "environment"
            ),
        )

        print(
            "Loaded from file:",
            self.loaded_from_file,
        )

        validation = self.validate()

        print(
            "Status:",
            "VALID"
            if validation["valid"]
            else "INVALID",
        )

        print(
            "Backup:",
            "CONNECTED"
            if self.backup_hook is not None
            else "SAFE LOCAL FALLBACK",
        )

        print(
            "Event Hook:",
            "CONNECTED"
            if self.event_hook is not None
            else "NOT CONNECTED",
        )

        if validation["errors"]:
            print(
                "\n===== CONFIGURATION ERRORS ====="
            )

            for error in validation["errors"]:
                print(
                    "✗",
                    error,
                )

        print(
            "\n===== SETTINGS ====="
        )

        for key in sorted(
            self.settings
        ):
            print(
                f"{key}:",
                self.settings[key],
            )
