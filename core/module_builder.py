import os
from datetime import datetime


class ModuleBuilder:

    def __init__(self, base_folder="modules"):
        self.base_folder = base_folder

        if not os.path.exists(self.base_folder):
            os.makedirs(self.base_folder)


    def create_module(self, module_name, purpose):

        module_path = os.path.join(
            self.base_folder,
            module_name
        )

        if os.path.exists(module_path):
            print("\nModule already exists.")
            return


        os.makedirs(module_path)

        os.makedirs(
            os.path.join(module_path, "tests")
        )


        with open(
            os.path.join(module_path, "module.py"),
            "w"
        ) as file:

            file.write(
f'''"""
Xyfuss Module: {module_name}

Purpose:
{purpose}

Created:
{datetime.now()}
"""


class {module_name.title().replace("_","")}:

    def status(self):

        print("{module_name} module active")
'''
            )


        with open(
            os.path.join(module_path, "README.md"),
            "w"
        ) as file:

            file.write(
f"""# {module_name}

Purpose:
{purpose}

Created by Xyfuss Module Builder.
"""
            )


        print("\nModule created successfully:")
        print(module_path)



    def list_modules(self):

        print("\n===== BUILT MODULES =====")

        modules = os.listdir(self.base_folder)

        if not modules:
            print("No modules built yet.")
            return


        for module in modules:
            print("✓", module)
