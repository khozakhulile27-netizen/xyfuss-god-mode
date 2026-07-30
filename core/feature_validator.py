import importlib.util
import os


class TestCommandCenter:

    def __init__(self):
        self.commands = {}

    def register(
        self,
        command,
        action,
        description=""
    ):
        self.commands[command.lower()] = {
            "action": action,
            "description": description,
        }


class FeatureValidator:

    def __init__(self, plugin_folder="plugins"):
        self.plugin_folder = plugin_folder

    def plugin_path(self, name):

        return os.path.join(
            self.plugin_folder,
            f"{name}_plugin.py"
        )

    def validate_syntax(self, path):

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

            print(
                "✓ Syntax validation passed"
            )

            return True

        except (
            OSError,
            SyntaxError
        ) as error:

            print(
                f"✗ Syntax validation failed: "
                f"{error}"
            )

            return False

    def load_module(self, name, path):

        module_name = (
            f"plugins.{name}_validation"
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
                print(
                    "✗ Could not create module loader"
                )
                return None

            module = (
                importlib.util
                .module_from_spec(spec)
            )

            spec.loader.exec_module(
                module
            )

            print(
                "✓ Plugin import passed"
            )

            return module

        except Exception as error:

            print(
                f"✗ Plugin import failed: "
                f"{error}"
            )

            return None

    def validate_registration(
        self,
        module,
        expected_command
    ):

        register = getattr(
            module,
            "register",
            None
        )

        if register is None:

            print(
                "✗ Plugin has no register() function"
            )

            return False

        test_center = TestCommandCenter()

        try:

            register(
                test_center
            )

        except Exception as error:

            print(
                f"✗ Plugin registration failed: "
                f"{error}"
            )

            return False

        command = expected_command.lower()

        if command not in test_center.commands:

            print(
                f"✗ Expected command was not "
                f"registered: {expected_command}"
            )

            return False

        print(
            f"✓ Command registration passed: "
            f"{expected_command}"
        )

        return True

    def validate(
        self,
        name,
        expected_command=None
    ):

        path = self.plugin_path(name)

        print(
            f"\n===== VALIDATING FEATURE: "
            f"{name} ====="
        )

        if not os.path.exists(path):

            print(
                "✗ Feature plugin not found:"
            )

            print(path)

            return False

        if expected_command is None:

            expected_command = (
                f"{name} status"
            )

        print(
            "\n1. Syntax"
        )

        if not self.validate_syntax(path):
            return False

        print(
            "\n2. Import"
        )

        module = self.load_module(
            name,
            path
        )

        if module is None:
            return False

        print(
            "\n3. Registration"
        )

        if not self.validate_registration(
            module,
            expected_command
        ):
            return False

        print(
            "\n===== FEATURE VALIDATION PASSED ====="
        )

        return True
