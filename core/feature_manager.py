import importlib.util
import json
import os
import re
from datetime import datetime


class FeatureManager:

    def __init__(
        self,
        command_center=None,
        event_bus=None,
        registry=None,
        blueprint_path="data/modules.json",
        plugin_folder="plugins",
    ):
        self.command_center = command_center
        self.event_bus = event_bus
        self.registry = registry

        self.blueprint_path = blueprint_path
        self.plugin_folder = plugin_folder

        os.makedirs(
            os.path.dirname(self.blueprint_path) or ".",
            exist_ok=True
        )

        os.makedirs(
            self.plugin_folder,
            exist_ok=True
        )

    # -------------------------------------------------
    # CONTEXT
    # -------------------------------------------------

    def set_context(
        self,
        command_center=None,
        event_bus=None,
        registry=None,
    ):
        if command_center is not None:
            self.command_center = command_center

        if event_bus is not None:
            self.event_bus = event_bus

        if registry is not None:
            self.registry = registry

    # -------------------------------------------------
    # NAME VALIDATION
    # -------------------------------------------------

    def normalize_name(self, name):

        name = name.strip().lower()

        name = re.sub(
            r"[^a-z0-9_]+",
            "_",
            name
        )

        name = re.sub(
            r"_+",
            "_",
            name
        ).strip("_")

        return name

    def valid_name(self, name):

        return bool(
            re.fullmatch(
                r"[a-z][a-z0-9_]*",
                name
            )
        )

    # -------------------------------------------------
    # BLUEPRINT
    # -------------------------------------------------

    def load_blueprint(self):

        if not os.path.exists(
            self.blueprint_path
        ):
            return {}

        try:

            with open(
                self.blueprint_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if isinstance(data, dict):
                return data

        except (
            OSError,
            json.JSONDecodeError
        ):
            pass

        return {}

    def save_blueprint(self, data):

        with open(
            self.blueprint_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4
            )

    # -------------------------------------------------
    # PATHS
    # -------------------------------------------------

    def plugin_path(self, name):

        return os.path.join(
            self.plugin_folder,
            f"{name}_plugin.py"
        )

    # -------------------------------------------------
    # CREATE PLUGIN
    # -------------------------------------------------

    def create_plugin_file(
        self,
        name,
        purpose
    ):

        path = self.plugin_path(name)

        if os.path.exists(path):
            return False, path

        content = f'''"""
Xyfuss plugin: {name}

Purpose:
{purpose}

Created:
{datetime.now().isoformat()}
"""


def feature_status():

    print("\\n===== {name.upper()} =====")
    print("Feature: {name}")
    print("Status: Active")
    print("Purpose: {purpose}")


def register(command_center):

    command_center.register(
        "{name} status",
        feature_status,
        "Show {name} feature status"
    )


PLUGIN_NAME = "{name}"
'''

        try:

            with open(
                path,
                "w",
                encoding="utf-8"
            ) as file:

                file.write(content)

            return True, path

        except OSError as error:

            print(
                f"Could not create plugin: {error}"
            )

            return False, path

    # -------------------------------------------------
    # VALIDATE PLUGIN
    # -------------------------------------------------

    def validate_plugin(self, path):

        if not os.path.exists(path):
            return False

        try:

            with open(
                path,
                "r",
                encoding="utf-8"
            ) as file:

                source = file.read()

            compile(
                source,
                path,
                "exec"
            )

            return True

        except (
            OSError,
            SyntaxError
        ) as error:

            print(
                f"Plugin validation failed: {error}"
            )

            return False

    # -------------------------------------------------
    # GUARDIAN VERIFICATION
    # -------------------------------------------------

    def protect_and_verify(self, path):

        if self.registry is None:
            print(
                "⚠ Service Registry unavailable."
            )
            return False

        guardian = self.registry.get(
            "guardian"
        )

        if guardian is None:
            print(
                "⚠ Guardian unavailable."
            )
            return False

        print(
            "\n6. Protecting plugin..."
        )

        protected = guardian.protect_file(
            path
        )

        if not protected:
            print(
                "✗ Guardian could not protect plugin."
            )
            return False

        print(
            "✓ Plugin protected"
        )

        print(
            "\n7. Verifying plugin integrity..."
        )

        verified = guardian.check_file(
            path
        )

        if not verified:
            print(
                "✗ Plugin integrity verification failed."
            )
            return False

        print(
            "✓ Plugin integrity verified"
        )

        return True

    # -------------------------------------------------
    # BLUEPRINT UPDATE
    # -------------------------------------------------

    def update_blueprint(
        self,
        name,
        purpose
    ):

        blueprint = self.load_blueprint()

        blueprint[name] = {
            "status": "built",
            "purpose": purpose,
            "created": datetime.now().isoformat(),
        }

        self.save_blueprint(
            blueprint
        )

    # -------------------------------------------------
    # EVENT
    # -------------------------------------------------

    def record_event(
        self,
        event_name,
        data=None
    ):

        if self.event_bus is not None:

            self.event_bus.publish(
                event_name,
                data
            )

    # -------------------------------------------------
    # AUDIT
    # -------------------------------------------------

    def record_audit(
        self,
        message,
        data=None
    ):

        if self.registry is None:
            return

        audit = self.registry.get(
            "audit_log"
        )

        if audit is not None:

            audit.record(
                message,
                "feature",
                data
            )

    # -------------------------------------------------
    # ACTIVATE PLUGIN
    # -------------------------------------------------

    def activate_plugin(self, name):

        if self.command_center is None:
            return False

        path = self.plugin_path(name)

        if not os.path.exists(path):
            return False

        module_name = (
            f"plugins.{name}_plugin"
        )

        try:

            spec = (
                importlib.util
                .spec_from_file_location(
                    module_name,
                    path
                )
            )

            if (
                spec is None
                or spec.loader is None
            ):

                return False

            module = (
                importlib.util
                .module_from_spec(spec)
            )

            spec.loader.exec_module(
                module
            )

            register = getattr(
                module,
                "register",
                None
            )

            if register is None:

                print(
                    "Plugin has no register() function."
                )

                return False

            register(
                self.command_center
            )

            return True

        except Exception as error:

            print(
                f"Plugin activation failed: "
                f"{error}"
            )

            return False

    # -------------------------------------------------
    # ROLLBACK
    # -------------------------------------------------

    def rollback_feature(
        self,
        name,
        previous_blueprint
    ):

        path = self.plugin_path(name)

        print(
            "\n===== ROLLING BACK FEATURE ====="
        )

        if os.path.exists(path):

            try:

                os.remove(path)

                print(
                    "✓ Plugin removed"
                )

            except OSError as error:

                print(
                    f"⚠ Could not remove plugin: "
                    f"{error}"
                )

        try:

            self.save_blueprint(
                previous_blueprint
            )

            print(
                "✓ Blueprint restored"
            )

        except OSError as error:

            print(
                f"⚠ Could not restore blueprint: "
                f"{error}"
            )

        self.record_event(
            "feature_rollback",
            {
                "name": name
            }
        )

    # -------------------------------------------------
    # ADD FEATURE
    # -------------------------------------------------

    def add_feature(
        self,
        name,
        purpose
    ):

        name = self.normalize_name(
            name
        )

        if not name:

            print(
                "Feature name cannot be empty."
            )

            return False

        if not self.valid_name(name):

            print(
                "Invalid feature name."
            )

            print(
                "Use letters, numbers, "
                "and underscores."
            )

            return False

        purpose = purpose.strip()

        if not purpose:

            print(
                "Feature purpose cannot be empty."
            )

            return False

        plugin_path = self.plugin_path(
            name
        )

        if os.path.exists(
            plugin_path
        ):

            print(
                f"Feature already exists: {name}"
            )

            return False

        print(
            f"\n===== ADDING FEATURE: {name} ====="
        )

        previous_blueprint = (
            self.load_blueprint()
        )

        # ---------------------------------------------
        # RESTORE POINT
        # ---------------------------------------------

        backup = None

        if self.registry is not None:

            backup = self.registry.get(
                "backup_manager"
            )

        if backup is not None:

            print(
                "\n1. Creating restore point..."
            )

            snapshot = (
                backup.create_snapshot(
                    f"before_feature_{name}"
                )
            )

            if snapshot is None:

                print(
                    "✗ Restore point failed."
                )

                print(
                    "Feature creation cancelled."
                )

                return False

            print(
                "✓ Restore point created"
            )

        else:

            print(
                "\n⚠ Backup Manager unavailable."
            )

            print(
                "Feature creation cancelled."
            )

            return False

        # ---------------------------------------------
        # CREATE
        # ---------------------------------------------

        print(
            "\n2. Creating plugin..."
        )

        created, path = (
            self.create_plugin_file(
                name,
                purpose
            )
        )

        if not created:

            print(
                "✗ Plugin creation failed."
            )

            return False

        print(
            "✓ Plugin created"
        )

        # ---------------------------------------------
        # SYNTAX VALIDATION
        # ---------------------------------------------

        print(
            "\n3. Validating plugin..."
        )

        if not self.validate_plugin(path):

            print(
                "✗ Plugin validation failed."
            )

            self.rollback_feature(
                name,
                previous_blueprint
            )

            return False

        print(
            "✓ Plugin validation passed"
        )

        # ---------------------------------------------
        # BLUEPRINT
        # ---------------------------------------------

        print(
            "\n4. Updating blueprint..."
        )

        try:

            self.update_blueprint(
                name,
                purpose
            )

            print(
                "✓ Blueprint updated"
            )

        except OSError as error:

            print(
                f"✗ Blueprint update failed: "
                f"{error}"
            )

            self.rollback_feature(
                name,
                previous_blueprint
            )

            return False

        # ---------------------------------------------
        # GUARDIAN
        # ---------------------------------------------

        if not self.protect_and_verify(path):

            self.rollback_feature(
                name,
                previous_blueprint
            )

            return False

        # ---------------------------------------------
        # ACTIVATE
        # ---------------------------------------------

        print(
            "\n8. Activating plugin..."
        )

        activated = (
            self.activate_plugin(name)
        )

        if not activated:

            print(
                "✗ Plugin activation failed."
            )

            self.rollback_feature(
                name,
                previous_blueprint
            )

            return False

        print(
            "✓ Plugin activated"
        )

        # ---------------------------------------------
        # SUCCESS
        # ---------------------------------------------

        event_data = {
            "name": name,
            "purpose": purpose,
            "plugin": path,
            "activated": True,
            "guardian_verified": True,
        }

        self.record_event(
            "feature_created",
            event_data
        )

        self.record_audit(
            f"Feature created: {name}",
            event_data
        )

        print(
            "\n===== FEATURE RESULT ====="
        )

        print(
            f"Feature: {name}"
        )

        print(
            "Status: READY"
        )

        print(
            f"Command: {name} status"
        )

        return True

    # -------------------------------------------------
    # LIST FEATURES
    # -------------------------------------------------

    def list_features(self):

        print(
            "\n===== XYFUSS FEATURES ====="
        )

        if not os.path.exists(
            self.plugin_folder
        ):

            print(
                "No features found."
            )

            return

        features = []

        for filename in sorted(
            os.listdir(
                self.plugin_folder
            )
        ):

            if filename.endswith(
                "_plugin.py"
            ):

                features.append(
                    filename[:-10]
                )

        if not features:

            print(
                "No feature plugins found."
            )

            return

        for feature in features:

            print(
                f"✓ {feature}"
            )

    # -------------------------------------------------
    # FEATURE STATUS
    # -------------------------------------------------

    def feature_status(
        self,
        name
    ):

        name = self.normalize_name(
            name
        )

        path = self.plugin_path(
            name
        )

        print(
            f"\n===== FEATURE STATUS: "
            f"{name} ====="
        )

        if not os.path.exists(path):

            print(
                "Feature not found."
            )

            return

        blueprint = (
            self.load_blueprint()
        )

        info = blueprint.get(
            name
        )

        print(
            "Plugin:",
            path
        )

        print(
            "Exists: Yes"
        )

        if info:

            print(
                "Status:",
                info.get(
                    "status",
                    "unknown"
                )
            )

            print(
                "Purpose:",
                info.get(
                    "purpose",
                    "unknown"
                )
            )

        else:

            print(
                "Blueprint: Not registered"
            )
