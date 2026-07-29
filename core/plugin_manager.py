import importlib
import os


class PluginManager:

    def __init__(self, plugin_folder="plugins"):
        self.plugin_folder = plugin_folder
        self.plugins = []

    def load_plugins(self, command_center):

        print("\nLoading plugins...\n")

        if not os.path.exists(self.plugin_folder):
            print("Plugin folder not found.")
            return

        for filename in sorted(os.listdir(self.plugin_folder)):

            if not filename.endswith(".py"):
                continue

            if filename.startswith("__"):
                continue

            module_name = filename[:-3]

            try:

                module = importlib.import_module(
                    f"{self.plugin_folder}.{module_name}"
                )

                if hasattr(module, "register"):

                    module.register(command_center)

                    self.plugins.append(module_name)

                    print(f"✓ {module_name}")

                else:

                    print(f"⚠ {module_name} has no register()")

            except Exception as error:

                print(f"✗ {module_name}: {error}")

        print(f"\nLoaded {len(self.plugins)} plugin(s).")

    def list_plugins(self):

        print("\n===== LOADED PLUGINS =====")

        if not self.plugins:
            print("No plugins loaded.")
            return

        for plugin in self.plugins:
            print("✓", plugin)
