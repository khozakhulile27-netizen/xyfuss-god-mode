import os


class ModuleDiscovery:

    def __init__(self, project_path="."):
        self.project_path = project_path

        self.scan_folders = [
            "core",
            "ai",
            "modules",
            "tasks",
            "knowledge",
            "backend",
            "frontend"
        ]


    def find_modules(self):

        modules = {}

        for folder in self.scan_folders:

            path = os.path.join(
                self.project_path,
                folder
            )

            modules[folder] = []

            if os.path.exists(path):

                for root, dirs, files in os.walk(path):

                    for file in files:

                        if file.endswith(".py"):

                            modules[folder].append(file)

        return modules


    def report(self):

        print("\n===== XYFUSS MODULE DISCOVERY =====")

        modules = self.find_modules()

        total = 0

        for folder, files in modules.items():

            print("\n" + folder.upper())

            if files:

                for file in files:
                    print("✓", file)
                    total += 1

            else:

                print("No modules found")


        print("\nTotal Python Modules:", total)

        print("\nDiscovery Complete.")
