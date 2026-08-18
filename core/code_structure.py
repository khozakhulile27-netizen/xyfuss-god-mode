"""
=========================================================
XYFUSS CODE STRUCTURE ENGINE
=========================================================

Layer 3 of the Xyfuss Developer Workspace.

Purpose
-------
Transform individual source files into a structured
representation of how their code is organized.

Pipeline
--------
Project Scanner
      ↓
File Analyzer
      ↓
Code Structure Engine
      ↓
Dependency Intelligence
      ↓
Repository Intelligence

The engine does NOT modify source code.
"""

import ast
import json
import os
from datetime import datetime


class CodeStructureEngine:

    def __init__(self):
        self.last_analysis = None

    # =================================================
    # NAME HELPERS
    # =================================================

    def get_name(self, node):

        if isinstance(node, ast.Name):
            return node.id

        if isinstance(node, ast.Attribute):
            parent = self.get_name(node.value)

            if parent:
                return parent + "." + node.attr

            return node.attr

        if isinstance(node, ast.Call):
            return self.get_name(node.func)

        return ""

    # =================================================
    # IMPORT ANALYSIS
    # =================================================

    def analyze_imports(self, tree):

        imports = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):

                for alias in node.names:

                    imports.append({
                        "type": "import",
                        "module": alias.name,
                        "alias": alias.asname,
                    })

            elif isinstance(node, ast.ImportFrom):

                names = []

                for alias in node.names:
                    names.append({
                        "name": alias.name,
                        "alias": alias.asname,
                    })

                imports.append({
                    "type": "from_import",
                    "module": node.module or "",
                    "level": node.level,
                    "names": names,
                })

        return imports

    # =================================================
    # FUNCTION ANALYSIS
    # =================================================

    def analyze_function(self, node):

        calls = []

        for child in ast.walk(node):

            if isinstance(child, ast.Call):

                name = self.get_name(
                    child.func
                )

                if name:
                    calls.append(name)

        arguments = []

        for argument in node.args.args:
            arguments.append(argument.arg)

        return {
            "name": node.name,
            "line": node.lineno,
            "end_line": getattr(
                node,
                "end_lineno",
                node.lineno
            ),
            "arguments": arguments,
            "calls": sorted(set(calls)),
        }

    # =================================================
    # CLASS ANALYSIS
    # =================================================

    def analyze_class(self, node):

        methods = []

        for child in node.body:

            if isinstance(
                child,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                )
            ):
                methods.append(
                    self.analyze_function(child)
                )

        bases = []

        for base in node.bases:

            name = self.get_name(base)

            if name:
                bases.append(name)

        return {
            "name": node.name,
            "line": node.lineno,
            "end_line": getattr(
                node,
                "end_lineno",
                node.lineno
            ),
            "bases": bases,
            "methods": methods,
        }

    # =================================================
    # VARIABLE ANALYSIS
    # =================================================

    def analyze_variables(self, tree):

        variables = []

        for node in tree.body:

            if isinstance(node, ast.Assign):

                for target in node.targets:

                    if isinstance(
                        target,
                        ast.Name
                    ):
                        variables.append({
                            "name": target.id,
                            "line": node.lineno,
                        })

            elif isinstance(node, ast.AnnAssign):

                if isinstance(
                    node.target,
                    ast.Name
                ):
                    variables.append({
                        "name": node.target.id,
                        "line": node.lineno,
                    })

        return variables

    # =================================================
    # STRUCTURE ANALYSIS
    # =================================================

    def analyze(self, file_path):

        file_path = os.path.abspath(
            file_path
        )

        if not os.path.isfile(file_path):
            raise ValueError(
                f"File does not exist: {file_path}"
            )

        if not file_path.endswith(".py"):
            raise ValueError(
                "Code Structure Engine currently "
                "supports Python files only."
            )

        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="replace"
        ) as file:

            source = file.read()

        try:
            tree = ast.parse(source)

        except SyntaxError as error:

            result = {
                "engine": "Xyfuss Code Structure Engine",
                "version": "1.0",
                "timestamp": datetime.now().isoformat(),
                "file": file_path,
                "syntax_valid": False,
                "syntax_error": {
                    "line": error.lineno,
                    "column": error.offset,
                    "message": error.msg,
                },
            }

            self.last_analysis = result

            return result

        classes = []
        functions = []

        for node in tree.body:

            if isinstance(
                node,
                ast.ClassDef
            ):
                classes.append(
                    self.analyze_class(node)
                )

            elif isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                )
            ):
                functions.append(
                    self.analyze_function(node)
                )

        result = {
            "engine": "Xyfuss Code Structure Engine",
            "version": "1.0",
            "timestamp": datetime.now().isoformat(),

            "file": file_path,

            "syntax_valid": True,

            "imports": self.analyze_imports(
                tree
            ),

            "classes": classes,

            "functions": functions,

            "variables": self.analyze_variables(
                tree
            ),

            "summary": {
                "imports": len(
                    self.analyze_imports(tree)
                ),
                "classes": len(classes),
                "functions": len(functions),
                "variables": len(
                    self.analyze_variables(tree)
                ),
                "methods": sum(
                    len(item["methods"])
                    for item in classes
                ),
            },
        }

        self.last_analysis = result

        return result

    # =================================================
    # SAVE REPORT
    # =================================================

    def save_report(
        self,
        result,
        output_path="data/code_structure.json"
    ):

        folder = os.path.dirname(
            output_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True
            )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                indent=4
            )

        return output_path

    # =================================================
    # STATUS
    # =================================================

    def status(self):

        if self.last_analysis is None:

            return {
                "analyzed": False
            }

        return {
            "analyzed": True,
            "file": self.last_analysis["file"],
            "syntax_valid": self.last_analysis[
                "syntax_valid"
            ],
            "summary": self.last_analysis[
                "summary"
            ],
        }
